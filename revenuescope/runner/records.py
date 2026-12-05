"""Produce a versioned raw attempt without scoring the model response."""

import json
from datetime import datetime, timezone
from importlib.resources import files

from jsonschema import Draft202012Validator, FormatChecker

from .mock import Provider, ProviderError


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


def _reject_constant(value: str) -> None:
    raise ValueError(f"Non-JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def run_mock_attempt(provider: Provider, *, batch_id: str, case: str) -> dict:
    environment_id = "dev_atlas_001"
    task_id = "dev_atlas_001_t02"
    model_id = f"mock:{case}"
    started_at = _timestamp()
    raw = None
    parsed = None
    error = None
    try:
        raw = provider.run(
            "Select Atlas Group's direct open pipeline as of 2026-10-01."
        ).submission_raw
    except ProviderError as exc:
        status = "provider_error"
        error = str(exc)
    else:
        try:
            candidate = json.loads(
                raw, parse_constant=_reject_constant, object_pairs_hook=_unique_object
            )
            if (
                not SUBMISSION_VALIDATOR.is_valid(candidate)
                or type(candidate["total_usd_cents"]) is not int
            ):
                raise ValueError("Submission does not match the draft response schema")
        except ValueError as exc:
            status = "invalid_output"
            error = str(exc)
        else:
            parsed = candidate
            status = "completed"

    row = {
        "schema_version": "1.0.0",
        "run_id": f"{batch_id}/{task_id}/{model_id}/B/0",
        "attempt_index": 0,
        "batch_id": batch_id,
        "environment_id": environment_id,
        "task_id": task_id,
        "pair_group_id": environment_id,
        "condition": "B",
        "model_id": model_id,
        "repeat_index": 0,
        "status": status,
        "started_at": started_at,
        "finished_at": _timestamp(),
        "submission_raw": raw,
        "submission_parsed": parsed,
        "tool_trace": [],
        "usage": {
            "input_tokens": None, "output_tokens": None, "tool_calls": 0,
            "elapsed_ms": None, "cost_usd": 0,
        },
        "error": error,
    }
    RAW_VALIDATOR.validate(row)
    return row
