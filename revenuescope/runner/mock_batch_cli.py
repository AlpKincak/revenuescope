"""Run a B/C plan offline using only the selected public fixture views."""

import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from .attempt_store import AttemptStore, write_immutable
from .conditions import SubmissionPolicy, build_condition_b, build_condition_c
from .inputs import load_oracle_facts, load_public_task, load_visible_records
from .offline import run_mock_batch
from .schedule import draft_manifest, schedule_runs


def _json_bytes(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def prepare_batch_inputs(
    plan: dict, root: Path, *, policy: SubmissionPolicy = "strict-json", prompt_v2: bool = False,
    record_format: str = "json",
) -> dict:
    split = plan["split"]
    prepared = {}
    views = {}
    for task_id in plan["task_ids"]:
        match = re.fullmatch(rf"({split}_[a-z0-9]+_[0-9]{{3}})_t[0-9]{{2}}", task_id)
        if match is None:
            raise ValueError(f"Task ID does not match the {split} split: {task_id}")
        environment_id = match[1]
        environment = (   # the Atlas fixture lives in fixtures/; other dev worlds (v0.2) in data/dev/
            root / "fixtures" / "atlas" if environment_id == "dev_atlas_001" else root / "data" / split / environment_id
        )
        task = load_public_task(environment, task_id)
        if task.environment_id != environment_id:
            raise ValueError(f"Task does not match its environment: {task_id}")
        if environment_id not in views:
            views[environment_id] = {
                condition: load_visible_records(environment) if condition == "B"
                else load_oracle_facts(environment)
                for condition in plan["conditions"]
            }
        for condition, view in views[environment_id].items():
            builder = build_condition_b if condition == "B" else build_condition_c
            prepared[task_id, condition] = builder(task, view, policy=policy, prompt_v2=prompt_v2,
                                                   record_format=record_format)
    return prepared


def run_fixture_batch(plan: dict, *, root: Path, batch_id: str, seed: int) -> dict:
    if any(not model_id.startswith("mock:") for model_id in plan["model_ids"]):
        raise ValueError("Offline batch model IDs must use the mock: prefix")
    if plan["limits"]["budget_usd_cents"] != 0:
        raise ValueError("Offline batch budget_usd_cents must be zero")
    if "mock:atlas-direct" in plan["model_ids"] and plan["task_ids"] != ["dev_atlas_001_t02"]:
        raise ValueError("The atlas-direct mock requires Atlas task t02")
    prepared = prepare_batch_inputs(plan, root)

    model_inputs = [
        [task_id, condition, context.prompt]
        for (task_id, condition), context in sorted(prepared.items())
    ]
    input_hash = hashlib.sha256(_json_bytes(model_inputs)).hexdigest()
    output = Path(plan["artifact_path"])
    state_dir = output.with_suffix(output.suffix + ".attempts")
    manifest_path = state_dir / "manifest.json"
    if output.exists() and not manifest_path.is_file():
        raise FileExistsError(f"Output already exists without its batch manifest: {output}")
    created_at = datetime.now(timezone.utc).isoformat()
    if manifest_path.exists():
        created_at = json.loads(manifest_path.read_text(encoding="utf-8"))["created_at"]
    manifest = draft_manifest(
        plan, batch_id=batch_id, git_commit="unversioned-local",
        dataset_version="visible-prompt-snapshot", dataset_hash=input_hash, seed=seed,
        max_provider_retries=0, created_at=created_at,
    )
    manifest["mode"] = "offline-mock"
    write_immutable(manifest_path, _json_bytes(manifest))
    schedule = schedule_runs(plan, batch_id=batch_id, seed=seed)
    rows = run_mock_batch(
        batch_id, schedule, prepared, AttemptStore(state_dir), max_provider_retries=0,
    )
    write_immutable(output, b"".join(_json_bytes(row) for row in rows))
    return {
        "mode": "offline-mock",
        "run_count": len(rows),
        "artifact_path": str(output),
        "manifest_path": str(manifest_path),
    }
