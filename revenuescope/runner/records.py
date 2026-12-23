"""Produce a versioned raw attempt without scoring the model response."""

import json
from collections.abc import Callable
from datetime import datetime, timezone
from importlib.resources import files
from time import perf_counter

from jsonschema import Draft202012Validator, FormatChecker

from .conditions import PreparedCondition, PublicTask
from .extraction import extract_submission, strict_json_loads
from .mock import Provider, ProviderError, ProviderTimeout, ToolBudgetExhausted
from .schedule import logical_run_id
from .spend import SpendLimitReached
from .tool_client import sanitized_error


SCHEMA = json.loads(files(__package__).joinpath("raw-run.schema.json").read_text("utf-8"))
RAW_VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())
SUBMISSION_VALIDATOR = Draft202012Validator(
    {
        "$schema": SCHEMA["$schema"],
        "$defs": SCHEMA["$defs"],
        "$ref": "#/$defs/submission",
    },
    format_checker=FormatChecker(),
)


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def valid_submission(value: object) -> bool:
    return (
        isinstance(value, dict)
        and SUBMISSION_VALIDATOR.is_valid(value)
        and type(value["total_usd_cents"]) is int
    )


def run_mock_attempt(provider: Provider, *, batch_id: str, case: str) -> dict:
    task = PublicTask(
        environment_id="dev_atlas_001",
        task_id="dev_atlas_001_t02",
        pair_group_id="dev_atlas_001",
        objective="Select Atlas Group's direct open pipeline as of 2026-10-01.",
    )
    return run_condition_attempt(
        provider, PreparedCondition("B", task, task.objective),
        batch_id=batch_id, model_id=f"mock:{case}",
    )


def run_condition_attempt(
    provider: Provider,
    prepared: PreparedCondition,
    *,
    batch_id: str,
    model_id: str,
    attempt_index: int = 0,
    repeat_index: int = 0,
    trace_snapshot: Callable[[], list[dict]] | None = None,
) -> dict:
    if (prepared.condition == "A") != (trace_snapshot is not None):
        raise ValueError("A requires a tool trace source; B and C do not use tools")
    if prepared.submission_policy not in ("strict-json", "adr-0005"):
        raise ValueError("Unknown submission policy")
    task = prepared.task
    started_at = _timestamp()
    started = perf_counter()
    raw = None
    parsed = None
    extraction = None
    response = None
    error = None
    try:
        response = provider.run(prepared.prompt)
        raw = response.submission_raw
    except ProviderTimeout as exc:
        # Luc's current grader treats the legacy timeout status as a model failure.
        status = "provider_error"
        error = sanitized_error(exc)
    except ToolBudgetExhausted as exc:
        status = "budget_exhausted"
        error = str(exc)
    except SpendLimitReached:
        raise                        # a spending-guard refusal is an interruption, not an attempt (ADR-0007 A8.9)
    except ProviderError as exc:     # includes malformed tool calls: ambiguous infrastructure (ADR-0007 A8.7)
        status = "provider_error"
        error = sanitized_error(exc)     # a fixed code, never provider or adapter free text (A9)
    else:
        if response.finish_reason == "length":
            status = "invalid_output"
            error = "Provider stopped at the output token limit"
        else:
            try:
                if prepared.submission_policy == "adr-0005":
                    candidate, extraction = extract_submission(raw)
                else:
                    candidate = strict_json_loads(raw)
                if not valid_submission(candidate):
                    raise ValueError("Submission does not match the draft response schema")
            except ValueError as exc:
                status = "invalid_output"
                error = str(exc)
            else:
                parsed = candidate
                status = "completed"

    trace = trace_snapshot() if trace_snapshot is not None else []
    row = {
        "schema_version": "1.0.0",
        "run_id": logical_run_id(batch_id, task.task_id, model_id, prepared.condition, repeat_index),
        "attempt_index": attempt_index,
        "batch_id": batch_id,
        "environment_id": task.environment_id,
        "task_id": task.task_id,
        "pair_group_id": task.pair_group_id,
        "condition": prepared.condition,
        "model_id": model_id,
        "repeat_index": repeat_index,
        "status": status,
        "started_at": started_at,
        "finished_at": _timestamp(),
        "submission_raw": raw,
        "submission_parsed": parsed,
        "tool_trace": trace,
        "usage": {
            "input_tokens": response.input_tokens if response else None,
            "output_tokens": response.output_tokens if response else None,
            "tool_calls": len(trace),
            "elapsed_ms": response.elapsed_ms if response else round((perf_counter() - started) * 1000),
            "cost_usd": response.cost_usd if response else None,
            "finish_reason": response.finish_reason if response else None,
        },
        "error": error,
    }
    if prepared.submission_policy == "adr-0005":
        row["extraction"] = extraction
    RAW_VALIDATOR.validate(row)
    return row
