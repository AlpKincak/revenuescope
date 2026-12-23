"""Attempt lineage checks shared by the collector and the official evaluation verifier (ADR-0007 A9).

A raw row and its transcript are one attempt only if every field they share agrees, the transcript is of the current
contract (schema, tool-call policy, runner identity), the embedded inference profile *body* hashes to the manifest's
profile hash (not just a copied hash string), and the prompt is the manifest's rendered prompt. A failure record must
agree with the row's sanitized error code. These checks never read model outcomes.

A11 (I4): legitimate failure records are checked against the producer's own conventions, never a re-implementation:
a null completion is recorded as the empty answer (``tool_client.answer_text``), and a run's usage total is the sum of
the turns that reported usage, None only if none did (``agent_loop.usage_total``). A harness error before any request
records no content.
"""

import hashlib
import json

from .agent_loop import TRANSCRIPT_SCHEMA, canonical, sha256_text, usage_total
from .inference import InferenceProfile
from .tool_client import (
    MALFORMED_TOOL_CALL, TOOL_CALL_POLICY, answer_text, classify_malformed, tool_call_defect,
)
from .tools import trace_arguments

SHARED_FIELDS = ("run_id", "attempt_index", "batch_id", "condition", "task_id", "model_id", "status", "error")


def transcript_bytes(transcript: dict) -> bytes:
    """The canonical stored form of a transcript (ASCII escapes, so any text survives encoding)."""
    return json.dumps(transcript, sort_keys=True, ensure_ascii=True).encode("ascii") + b"\n"


def verify_attempt_pair(row: dict, transcript: dict, manifest: dict) -> list[str]:
    """Every disagreement between a raw row, its transcript and the manifest; empty when the pair is one attempt."""
    problems = []
    if transcript.get("raw_row_sha256") != sha256_text(canonical(row)):
        problems.append("transcript is not linked to its raw row")
    for name in SHARED_FIELDS:
        if transcript.get(name) != row.get(name):
            problems.append(f"transcript {name} {transcript.get(name)!r} differs from the raw row's {row.get(name)!r}")
    if transcript.get("schema") != TRANSCRIPT_SCHEMA:
        problems.append(f"transcript schema {transcript.get('schema')!r} is not {TRANSCRIPT_SCHEMA}")
    if transcript.get("tool_call_policy") != TOOL_CALL_POLICY or manifest.get("tool_call_policy") != TOOL_CALL_POLICY:
        problems.append("tool-call policy differs from the frozen policy")
    if not manifest.get("runner_source_sha256") or transcript.get("runner_source_sha256") != manifest["runner_source_sha256"]:
        problems.append("runner identity differs from the manifest's")
    expected = (manifest.get("profiles") or {}).get(row.get("model_id"), {})
    try:
        body = InferenceProfile.from_dict(transcript.get("inference_profile") or {})
        body_sha = body.sha256
    except (TypeError, ValueError, KeyError):
        body_sha = None
    if not expected.get("sha256") or transcript.get("inference_profile_sha256") != expected["sha256"] \
            or body_sha != expected["sha256"]:
        problems.append("embedded inference profile does not hash to the manifest's profile")
    key = f"{row.get('task_id')}/{row.get('condition')}"
    if transcript.get("prompt_sha256") != (manifest.get("rendered_prompt_sha256") or {}).get(key):
        problems.append("prompt differs from the manifest's rendered prompt")
    failure = transcript.get("failure")
    malformed_row = str(row.get("error") or "").startswith(MALFORMED_TOOL_CALL)
    malformed_failure = isinstance(failure, dict) and failure.get("kind") == MALFORMED_TOOL_CALL
    if malformed_row != malformed_failure:
        problems.append("failure record and raw error code disagree on a malformed tool call")
    if malformed_failure and failure.get("policy") != TOOL_CALL_POLICY:
        problems.append("malformed tool-call evidence was classified under another policy")
    if row.get("status") in ("provider_error", "harness_error") and not isinstance(failure, dict):
        problems.append("an infrastructure attempt has no failure record")
    if malformed_failure:
        problems += _failure_problems(row, failure)
    problems += content_problems(row, transcript)
    return problems


def _failure_problems(row: dict, failure: dict) -> list[str]:
    """A10: the classification and defect codes must follow from the stored evidence and the raw error code."""
    problems = []
    codes = {c.strip() for c in str(row.get("error", "")).split(":", 1)[-1].split(",") if c.strip()}
    defects = failure.get("defects") or []
    if codes != {d.get("defect") for d in defects}:
        problems.append("malformed tool-call defect codes differ between the raw row and the evidence")
    for d in defects:
        entry = d.get("entry")
        if not (isinstance(entry, dict) and entry.get("truncated") is True) and tool_call_defect(entry) != d.get("defect"):
            problems.append("a stored malformed entry does not show the recorded defect")
    if failure.get("classification") != classify_malformed(failure):
        problems.append("the failure classification does not follow from the frozen policy")
    return problems


def _dispatched_name(name: object) -> str:
    return name if isinstance(name, str) and 0 < len(name) <= 64 else "invalid_tool_name"


def content_problems(row: dict, transcript: dict) -> list[str]:
    """A10: the recorded content must be the attempt's: the prompt body behind the prompt hash, the B/C answer text,
    Condition A's assistant tool calls in trace order, and the usage totals."""
    problems = []
    messages = transcript.get("messages") or []
    if row.get("status") == "harness_error" and not messages and not transcript.get("turns"):
        return problems                    # a harness failure before any request records no content
    first = messages[0] if messages else {}
    if first.get("role") != "user" or not isinstance(first.get("content"), str) or \
            hashlib.sha256(first["content"].encode("utf-8")).hexdigest() != transcript.get("prompt_sha256"):
        problems.append("the recorded prompt is not the prompt behind the prompt hash")
    turns = transcript.get("turns") or []
    usage = row.get("usage") or {}
    for key in ("input_tokens", "output_tokens"):
        if turns and usage.get(key) != usage_total([t.get(key) for t in turns]):    # the producer's convention
            problems.append(f"the row's {key} differ from the transcript turns")
    if row.get("condition") == "A":
        calls = [(c.get("function") or {}) for m in messages if m.get("role") == "assistant"
                 for c in (m.get("tool_calls") or [])]
        trace = row.get("tool_trace") or []
        recorded = [(_dispatched_name(c.get("name")), trace_arguments(c.get("arguments", ""))) for c in calls]
        if recorded != [(e.get("tool_name"), e.get("arguments")) for e in trace]:
            problems.append("the recorded assistant tool calls differ from the tool trace")
    elif row.get("submission_raw") is not None:
        answers = [m.get("content") for m in messages if m.get("role") == "assistant"]
        if not answers or answer_text(answers[-1]) != row["submission_raw"]:       # the producer's convention
            problems.append("the recorded answer is not the raw row's submission")
    return problems


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
