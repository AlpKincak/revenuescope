"""Deterministic logical run IDs and offline scheduling."""

import hashlib
import json
from dataclasses import dataclass
from itertools import product
from urllib.parse import quote


def logical_run_id(batch_id: str, task_id: str, model_id: str, condition: str, repeat: int) -> str:
    return "/".join(quote(part, safe=":") for part in (
        batch_id, task_id, model_id, condition, str(repeat),
    ))


@dataclass(frozen=True)
class ScheduledRun:
    run_id: str
    task_id: str
    model_id: str
    condition: str
    repeat_index: int


def draft_manifest(
    plan: dict,
    *,
    batch_id: str,
    git_commit: str,
    dataset_version: str,
    dataset_hash: str,
    seed: int,
    max_provider_retries: int,
    created_at: str,
    repetitions: int = 1,
) -> dict:
    """Capture the validated plan and caller-supplied version identifiers."""
    if type(max_provider_retries) is not int or max_provider_retries < 0:
        raise ValueError("Retry allowance must be a nonnegative integer")
    if type(repetitions) is not int or repetitions < 1:
        raise ValueError("Repetitions must be a positive integer")
    config = json.dumps({
        "plan": plan,
        "seed": seed,
        "max_provider_retries": max_provider_retries,
        "repetitions": repetitions,
    }, sort_keys=True, allow_nan=False)
    return {
        "schema_version": "1.0.0",
        "batch_id": batch_id,
        "git_commit": git_commit,
        "dataset_version": dataset_version,
        "dataset_hash": dataset_hash,
        "config_hash": hashlib.sha256(config.encode("utf-8")).hexdigest(),
        "split": plan["split"],
        "task_ids": list(plan["task_ids"]),
        "model_ids": list(plan["model_ids"]),
        "conditions": list(plan["conditions"]),
        "planned_cells": [
            {"task_id": task, "model_id": model, "condition": condition, "repeat_index": repeat}
            for task, model, condition, repeat in product(
                plan["task_ids"], plan["model_ids"], plan["conditions"], range(repetitions)
            )
        ],
        "seed": seed,
        "limits": dict(plan["limits"]),
        "created_at": created_at,
        "max_provider_retries": max_provider_retries,
        "repetitions": repetitions,
    }


def schedule_runs(
    plan: dict, *, batch_id: str, seed: int, repetitions: int = 1
) -> list[ScheduledRun]:
    """Expand a validated plan in an input-order-independent seeded order."""
    if not batch_id or type(repetitions) is not int or repetitions < 1 or type(seed) is not int:
        raise ValueError("Scheduling requires a batch ID, integer seed, and positive repetitions")
    runs = [
        ScheduledRun(
            logical_run_id(batch_id, task_id, model_id, condition, repeat),
            task_id, model_id, condition, repeat,
        )
        for task_id, model_id, condition, repeat in product(
            plan["task_ids"], plan["model_ids"], plan["conditions"], range(repetitions)
        )
    ]

    def order_key(run: ScheduledRun) -> tuple[bytes, str]:
        payload = json.dumps([seed, run.run_id]).encode("utf-8")
        return hashlib.sha256(payload).digest(), run.run_id

    return sorted(runs, key=order_key)
