"""Validate and preview an offline B/C run plan."""

import json
from math import isfinite
from pathlib import Path

from jsonschema import Draft202012Validator


_ID_LIST = {
    "type": "array", "minItems": 1, "uniqueItems": True,
    "items": {"type": "string", "minLength": 1, "not": {"pattern": r"\s"}},
}
_POSITIVE_INT = {"type": "integer", "minimum": 1}
_COUNT = {"type": "integer", "minimum": 0}
_CONFIG_VALIDATOR = Draft202012Validator({
    "type": "object",
    "additionalProperties": False,
    "required": ["split", "task_ids", "model_ids", "limits", "artifact_path"],
    "properties": {
        "split": {"enum": ["dev", "pilot", "heldout"]},
        "task_ids": _ID_LIST,
        "model_ids": _ID_LIST,
        "artifact_path": {"type": "string", "minLength": 1, "pattern": r"\S"},
        "execution": {
            "type": "object",
            "additionalProperties": False,
            "required": [
                "temperature", "schedule_seed", "provider_seed", "max_provider_retries",
                "condition_a_max_tool_calls", "smoke_task_id",
            ],
            "properties": {
                "temperature": {"type": "number", "minimum": 0, "maximum": 2},
                "schedule_seed": _COUNT,
                "provider_seed": {"anyOf": [_COUNT, {"type": "null"}]},
                "max_provider_retries": _COUNT,
                "condition_a_max_tool_calls": _COUNT,
                "smoke_task_id": {"type": "string", "minLength": 1},
            },
        },
        "limits": {
            "type": "object",
            "additionalProperties": False,
            "required": ["max_output_tokens", "max_tool_calls", "timeout_seconds", "budget_usd_cents"],
            "properties": {
                "max_output_tokens": _POSITIVE_INT,
                "max_tool_calls": _COUNT,
                "timeout_seconds": _POSITIVE_INT,
                "budget_usd_cents": _COUNT,
            },
        },
    },
})


def preview_plan(config_path: Path, *, split: str, condition_list: str) -> dict:
    conditions = [condition.strip() for condition in condition_list.split(",")]
    if any(condition not in ("B", "C") for condition in conditions):
        raise ValueError("--conditions must select B, C, or B,C")
    if len(set(conditions)) != len(conditions):
        raise ValueError("--conditions contains duplicates")

    config = json.loads(config_path.read_text(encoding="utf-8"))
    error = next(_CONFIG_VALIDATOR.iter_errors(config), None)
    if error is not None:
        location = ".".join(str(part) for part in error.absolute_path) or "root"
        raise ValueError(f"Invalid run config at {location} ({error.validator})")
    if split != config["split"]:
        raise ValueError("--split must match the run config")
    if any(type(limit) is not int for limit in config["limits"].values()):
        raise ValueError("Run limits must be whole JSON integers")
    execution = config.get("execution")
    if execution is not None:
        if not isfinite(execution["temperature"]):
            raise ValueError("Execution temperature must be finite")
        smoke_task_id = execution["smoke_task_id"]
        # Held-out runs may reuse a transport calibration from the pilot split.
        from_pilot = split == "heldout" and smoke_task_id.startswith("pilot_")
        if smoke_task_id not in config["task_ids"] and not from_pilot:
            raise ValueError("The smoke task must be one of the configured task IDs")
        for key in ("schedule_seed", "provider_seed", "max_provider_retries", "condition_a_max_tool_calls"):
            value = execution[key]
            if value is not None and type(value) is not int:
                raise ValueError(f"Execution setting {key} must be a whole JSON integer")

    preview = {
        "mode": "dry-run",
        "split": split,
        "conditions": conditions,
        "task_ids": config["task_ids"],
        "model_ids": config["model_ids"],
        "logical_run_count": len(config["task_ids"]) * len(config["model_ids"]) * len(conditions),
        "limits": config["limits"],
        "artifact_path": config["artifact_path"],
    }
    if execution is not None:
        preview["execution"] = execution
    return preview
