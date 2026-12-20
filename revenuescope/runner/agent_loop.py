"""The harness-owned Condition A agent loop (ADR-0006).

Every call to ``run_condition_a`` starts from nothing: a new ``ToolEnvironment``, a new message history and the
caller's freshly created client. It returns a raw row in the 18-field run contract, which the frozen grader reads
unchanged, plus a transcript that records everything else: messages, per-turn usage, accounting, profile and hashes.

Statuses follow the grader's missingness policy:

* ``completed``: a submission was accepted;
* ``invalid_output``: no accepted submission (three schema rejections, two turns without a tool call, or truncation
  without a tool call);
* ``budget_exhausted``: the turn limit, a cumulative token cap or (v0.2) the context window was reached first;
* ``timeout``: the run's wall-clock limit was exceeded;
* ``provider_error``: the provider failed or a request timed out (infrastructure, excluded from results). Since
  ADR-0007 A8.7 this includes a response with a structurally malformed tool call (missing, null, empty, non-string or
  rule-breaking function name): its provenance is ambiguous, so the attempt ends as an ambiguous infrastructure failure
  with the fixed error code ``malformed_tool_call`` and the minimum evidence in the transcript's ``failure``.

A spending-guard refusal (A7.3) is not an attempt: nothing was sent for that request. It propagates to the batch
runner, which records an interruption and leaves the cell outstanding (A8.9); no raw row is written.

A retrieval budget that runs out does not end the run: the agent can still submit (D7).

Context window (v0.2; ADR-0007, A3): when the profile declares ``context_window_tokens``, the loop estimates the next
request's input from the provider's count for the previous request, scaled by how much the conversation has grown, and
ends the run as ``budget_exhausted`` before sending a request whose input plus ``max_output_tokens`` would not fit. A
request the provider rejects for length would otherwise be a ``provider_error`` (infrastructure), which would hide a
deterministic limit as missing data.
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from time import perf_counter

from .conditions import PreparedCondition
from .encoding import render_tool_content
from .inference import InferenceProfile
from .mock import ProviderError, ProviderTimeout
from .package import runner_identity
from .spend import SpendLimitReached
from .records import RAW_VALIDATOR
from .schedule import logical_run_id
from .search import STRICT_AND_V1, SearchPolicy
from .tool_client import TOOL_CALL_POLICY, AssistantTurn, ChatClient, SingleTurnProvider, failure_record, sanitized_error
from .tools import (
    RETRIEVAL_BUDGET, SUBMISSION_ATTEMPTS, ToolEnvironment, tool_specs, tool_specs_sha256,
)

TRANSCRIPT_SCHEMA = "revenuescope-transcript-3"   # 2 (A8): tool_call_policy, failure; 3 (A9): runner_source_sha256
REMINDER = "Call submit_answer with your final JSON object."


@dataclass(frozen=True)
class LoopLimits:
    max_retrieval_calls: int = RETRIEVAL_BUDGET
    max_submissions: int = SUBMISSION_ATTEMPTS
    max_turns: int = RETRIEVAL_BUDGET + 10
    cumulative_token_cap: int = 400_000                 # input + output tokens summed over the run (ADR-0006)
    run_timeout_seconds: int = 900
    cumulative_input_token_cap: int | None = None       # input tokens summed over the run (v0.2; ADR-0007, A3)
    context_window_tokens: int | None = None            # per request, input + output (v0.2; ADR-0007, A3)
    max_output_tokens: int | None = None                # per request, used with the context window

    @classmethod
    def for_profile(cls, profile: InferenceProfile, *, max_retrieval_calls: int = RETRIEVAL_BUDGET) -> "LoopLimits":
        return cls(
            max_retrieval_calls=max_retrieval_calls, max_submissions=SUBMISSION_ATTEMPTS,
            max_turns=max_retrieval_calls + 10, cumulative_token_cap=profile.cumulative_token_cap,
            run_timeout_seconds=profile.run_timeout_seconds,
            cumulative_input_token_cap=profile.cumulative_input_token_cap,
            context_window_tokens=profile.context_window_tokens,
            max_output_tokens=profile.max_output_tokens if profile.context_window_tokens is not None else None,
        )


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False)


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def usage_total(values: list[int | None]) -> int | None:
    """A run's usage total (A11, I4: the one convention producer and verifier share): the sum of the turns that reported
    usage, or None only if no turn reported it. A turn without usage never turns a known total into None."""
    known = [value for value in values if value is not None]
    return sum(known) if known else None


_sum = usage_total


def run_condition_a(
    prepared: PreparedCondition,
    visible_records,
    client: ChatClient,
    *,
    batch_id: str,
    model_id: str,
    profile: InferenceProfile | None = None,
    limits: LoopLimits = LoopLimits(),
    policy: SearchPolicy = STRICT_AND_V1,
    repeat_index: int = 0,
    attempt_index: int = 0,
    clock: Callable[[], float] = perf_counter,
    protocol=None,
) -> tuple[dict, dict]:
    """Run one Condition A attempt. Returns (raw_row, transcript).

    ``protocol`` (a ``protocols.DatasetProtocol``) selects the dataset version's search policy, tool definitions and
    card; without it the v0.1.1 protocol applies, exactly as before.
    """
    if protocol is not None:
        policy = protocol.policy
        if (limits.max_retrieval_calls, limits.max_submissions) != (protocol.max_retrieval_calls, protocol.max_submissions):
            raise ValueError("Loop limits disagree with the dataset protocol")
    if prepared.condition != "A":
        raise ValueError("run_condition_a needs a prepared Condition A prompt")
    env = ToolEnvironment(
        visible_records, policy=policy, max_retrieval_calls=limits.max_retrieval_calls,
        max_submissions=limits.max_submissions, record_format=protocol.record_format if protocol is not None else "json",
    )
    specs = protocol.tool_specs() if protocol is not None else tool_specs(limits.max_retrieval_calls)
    messages: list[dict] = [{"role": "user", "content": prepared.prompt}]
    turns: list[dict] = []
    started_at, started = _now(), clock()
    reminders = 0
    status, error, last_finish, failure = None, None, None, None
    request_chars: list[int] = []
    specs_chars = len(canonical(specs))

    while status is None:
        if len(turns) >= limits.max_turns:
            status, error = "budget_exhausted", f"Turn limit of {limits.max_turns} reached before an accepted submission"
            break
        if clock() - started >= limits.run_timeout_seconds:
            status, error = "timeout", f"Run wall-clock limit of {limits.run_timeout_seconds} s reached"
            break
        chars = specs_chars + len(canonical(messages))
        if limits.context_window_tokens is not None and turns and turns[-1]["input_tokens"]:
            last_input, last_chars = turns[-1]["input_tokens"], request_chars[-1]
            estimate = last_input + -(-(chars - last_chars) * last_input // last_chars)
            if estimate + (limits.max_output_tokens or 0) > limits.context_window_tokens:
                status = "budget_exhausted"
                error = (f"Context window of {limits.context_window_tokens} tokens reached: the next request would "
                         f"need about {estimate} input tokens plus {limits.max_output_tokens} output tokens")
                break
        request_chars.append(chars)
        try:
            turn: AssistantTurn = client.complete([dict(m) for m in messages], specs)
        except SpendLimitReached:
            raise                                   # an interruption, not an attempt outcome (A8.9)
        except ProviderError as exc:                # includes timeouts and malformed tool calls (A8.7)
            status, error = "provider_error", sanitized_error(exc)
            failure = failure_record(exc, turn=len(turns))
            break
        last_finish = turn.finish_reason
        first_call = len(env.trace)
        messages.append(dict(turn.message) if turn.message else {"role": "assistant", "content": turn.content})
        for call in turn.tool_calls:
            result = env.call(call.name, call.arguments)
            messages.append({"role": "tool", "tool_call_id": call.call_id,
                             "content": render_tool_content(result, env.record_format)})
        turns.append({
            "index": len(turns), "input_tokens": turn.input_tokens, "output_tokens": turn.output_tokens,
            "elapsed_ms": turn.elapsed_ms, "cost_usd": turn.cost_usd, "finish_reason": turn.finish_reason,
            "reasoning": turn.reasoning, "tool_call_ids": [c.call_id for c in turn.tool_calls],
            "trace_indexes": list(range(first_call, len(env.trace))),
            "cached_input_tokens": turn.cached_input_tokens, "reasoning_tokens": turn.reasoning_tokens,
            "response_id": turn.response_id, "served_by": turn.served_by,
        })
        if env.accepted:
            status = "completed"
            break
        if env.submissions_exhausted:
            status, error = "invalid_output", "No accepted submission after the maximum submission attempts"
            break
        input_tokens = _sum([t["input_tokens"] for t in turns]) or 0
        if limits.cumulative_input_token_cap is not None and input_tokens > limits.cumulative_input_token_cap:
            status = "budget_exhausted"
            error = f"Cumulative input-token cap of {limits.cumulative_input_token_cap} exceeded"
            break
        tokens = input_tokens + (_sum([t["output_tokens"] for t in turns]) or 0)
        if tokens > limits.cumulative_token_cap:
            status, error = "budget_exhausted", f"Cumulative token cap of {limits.cumulative_token_cap} exceeded"
            break
        if not turn.tool_calls:
            if turn.finish_reason == "length":
                status, error = "invalid_output", "Provider stopped at the output token limit"
                break
            if reminders == 0:
                reminders += 1
                messages.append({"role": "user", "content": REMINDER})
                continue
            status, error = "invalid_output", "no_submission: two turns without a tool call"

    submission = env.submission if status == "completed" else None
    row = {
        "schema_version": "1.0.0",
        "run_id": logical_run_id(batch_id, prepared.task.task_id, model_id, "A", repeat_index),
        "attempt_index": attempt_index, "batch_id": batch_id,
        "environment_id": prepared.task.environment_id, "task_id": prepared.task.task_id,
        "pair_group_id": prepared.task.pair_group_id, "condition": "A", "model_id": model_id,
        "repeat_index": repeat_index, "status": status, "started_at": started_at, "finished_at": _now(),
        "submission_raw": canonical(submission) if submission is not None else None,
        "submission_parsed": submission,
        "tool_trace": env.trace,
        "usage": {
            "input_tokens": _sum([t["input_tokens"] for t in turns]),
            "output_tokens": _sum([t["output_tokens"] for t in turns]),
            "tool_calls": len(env.trace),
            "elapsed_ms": round((clock() - started) * 1000),
            "cost_usd": _sum([t["cost_usd"] for t in turns]) if all(t["cost_usd"] is not None for t in turns) and turns else None,
            "finish_reason": last_finish,
        },
        "error": error,
    }
    RAW_VALIDATOR.validate(row)
    transcript = {
        "schema": TRANSCRIPT_SCHEMA,
        "run_id": row["run_id"], "attempt_index": attempt_index, "batch_id": batch_id, "condition": "A",
        "task_id": row["task_id"], "model_id": model_id, "status": status, "error": error,
        "provider": profile.provider if profile else None,
        "inference_profile": profile.to_dict() if profile else None,
        "inference_profile_sha256": profile.sha256 if profile else None,
        "search_policy": policy.config(), "search_policy_sha256": policy.sha256,
        "tool_specs_sha256": (protocol.tool_specs_sha256() if protocol is not None
                              else tool_specs_sha256(limits.max_retrieval_calls)),
        "dataset_protocol": protocol.config() if protocol is not None else None,
        "prompt_sha256": sha256_text(prepared.prompt),
        "limits": asdict(limits),
        "accounting": {**env.accounting(), "reminders": reminders, "turns": len(turns)},
        "usage_complete": all(t["input_tokens"] is not None and t["output_tokens"] is not None for t in turns),
        "tool_call_policy": TOOL_CALL_POLICY, "runner_source_sha256": runner_identity(),
        "failure": failure,
        "turns": turns,
        "messages": messages,
        "raw_row_sha256": sha256_text(canonical(row)),
    }
    return row, transcript


def single_turn_transcript(row: dict, provider: SingleTurnProvider, profile: InferenceProfile,
                           prepared: PreparedCondition) -> dict:
    turn = provider.turn
    messages = list(provider.messages) + ([turn.message] if turn is not None and turn.message else [])
    return {
        "schema": TRANSCRIPT_SCHEMA, "run_id": row["run_id"], "attempt_index": row["attempt_index"],
        "batch_id": row["batch_id"], "condition": row["condition"], "task_id": row["task_id"],
        "model_id": row["model_id"], "status": row["status"], "error": row["error"], "provider": profile.provider,
        "inference_profile": profile.to_dict(), "inference_profile_sha256": profile.sha256,
        "prompt_sha256": sha256_text(prepared.prompt),
        "tool_call_policy": TOOL_CALL_POLICY, "runner_source_sha256": runner_identity(), "failure": provider.failure,
        "turns": [] if turn is None else [{
            "index": 0, "input_tokens": turn.input_tokens, "output_tokens": turn.output_tokens,
            "elapsed_ms": turn.elapsed_ms, "cost_usd": turn.cost_usd, "finish_reason": turn.finish_reason,
            "reasoning": turn.reasoning, "tool_call_ids": [c.call_id for c in turn.tool_calls], "trace_indexes": [],
            "cached_input_tokens": turn.cached_input_tokens, "reasoning_tokens": turn.reasoning_tokens,
            "response_id": turn.response_id, "served_by": turn.served_by,
        }],
        "messages": messages, "raw_row_sha256": sha256_text(canonical(row)),
    }
