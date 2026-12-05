"""Execute an approved B/C pilot, starting with the one-task smoke batch."""

import hashlib
import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .attempt_store import AttemptStore, write_immutable
from .chat_provider import ChatCompletionsProvider
from .conditions import ADR_0003_DATE_INSTRUCTION, prompt_template_hash
from .mock_batch_cli import _json_bytes, prepare_batch_inputs
from .records import run_condition_attempt
from .schedule import draft_manifest, schedule_runs


def _check_approved_cost(plan: dict, request_ceiling_cents: int) -> None:
    if type(request_ceiling_cents) is not int or request_ceiling_cents < 1:
        raise ValueError("An approved positive per-request ceiling in cents is required")
    # Reserve one deliberate scope repeat per cell and one replacement B/C
    # smoke pair. Optional infrastructure reruns are limited by remaining budget.
    reservation_count = 2 * plan["logical_run_count"] + 2
    if reservation_count * request_ceiling_cents > plan["limits"]["budget_usd_cents"]:
        raise ValueError("The pilot and reserved repeats exceed its cap at the approved request ceiling")


def _confirm_scored_smoke(path: Path, rows: list[dict]) -> None:
    scores = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    identity_fields = ("run_id", "attempt_index", "task_id", "model_id", "condition")
    expected = {tuple(row[field] for field in identity_fields) for row in rows}
    observed = {
        tuple(score.get(field) for field in identity_fields) for score in scores
        if score.get("status") == "completed" and score.get("schema_valid") is True
        and type(score.get("exact_scope")) is bool and type(score.get("numerical_correct")) is bool
    }
    if (
        len(rows) != 2
        or any(row.get("status") != "completed" or row["usage"].get("finish_reason") != "stop" for row in rows)
        or len(scores) != 2 or observed != expected
    ):
        raise ValueError("Continuation requires two untruncated, compatible grader scores for this smoke batch")


def run_live_smoke(
    plan: dict,
    *,
    root: Path,
    batch_id: str,
    dataset_commit: str,
    request_ceiling_cents: int,
    base_url: str,
    api_key: str,
    smoke_scores: Path | None = None,
) -> dict:
    execution = plan.get("execution")
    if (
        plan["split"] != "pilot" or set(plan["conditions"]) != {"B", "C"}
        or len(plan["model_ids"]) != 1 or not execution
        or plan["model_ids"][0].startswith("mock:")
        or execution["provider_seed"] is not None or execution["temperature"] != 0
        or execution["max_provider_retries"] != 0 or plan["limits"]["max_tool_calls"] != 0
    ):
        raise ValueError("Live smoke requires a one-model B/C pilot at temperature zero with no retries")
    _check_approved_cost(plan, request_ceiling_cents)
    if not re.fullmatch(r"[0-9a-f]{40}", dataset_commit):
        raise ValueError("Use the exact 40-character pinned dataset commit")

    probe = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        check=False, capture_output=True, text=True,
    )
    if probe.returncode or probe.stdout.strip() != dataset_commit:
        raise ValueError("Dataset checkout does not match the approved commit")
    runner_root = Path(__file__).resolve().parents[2]
    runner_version = subprocess.run(
        ["git", "-C", str(runner_root), "rev-parse", "HEAD"],
        check=False, capture_output=True, text=True,
    )
    runner_status = subprocess.run(
        ["git", "-C", str(runner_root), "status", "--porcelain", "--",
         "revenuescope/runner", "configs", "pyproject.toml", "uv.lock"],
        check=False, capture_output=True, text=True,
    )
    if runner_version.returncode or runner_status.returncode or runner_status.stdout:
        raise ValueError("Live smoke requires a committed runner and configuration")

    smoke_task = execution["smoke_task_id"]
    selected_plan = {**plan, "task_ids": [smoke_task]} if smoke_scores is None else plan
    prepared = prepare_batch_inputs(selected_plan, root)
    manifest_file = root / "data" / "manifest.json"
    dataset = json.loads(manifest_file.read_text(encoding="utf-8"))
    # Confirm each selected export still matches the pinned tree.
    exports = sorted({
        f"data/pilot/{item.task.environment_id}/{area}" for item in prepared.values()
        for area in ("visible", "oracle")
    })
    changed = subprocess.run(
        ["git", "-C", str(root), "diff", "--quiet", dataset_commit, "--",
         *exports, "data/manifest.json"],
        check=False, capture_output=True,
    )
    untracked = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--others", "--",
         *exports],
        check=False, capture_output=True,
    )
    if changed.returncode or untracked.returncode or untracked.stdout:
        raise ValueError("Model-visible files differ from the pinned export")

    pilot_output = Path(plan["artifact_path"])
    smoke_output = pilot_output.with_suffix(".smoke.jsonl")
    output = smoke_output if smoke_scores is None else pilot_output
    state = smoke_output.with_suffix(smoke_output.suffix + ".attempts")
    manifest_path = state / "manifest.json"
    if output.exists() and not manifest_path.is_file():
        raise FileExistsError(f"Output already exists without its batch manifest: {output}")
    if smoke_scores is not None:
        if not smoke_output.is_file() or not manifest_path.is_file():
            raise ValueError("Run the smoke batch before continuing the pilot")
        smoke_rows = [json.loads(line) for line in smoke_output.read_text(encoding="utf-8").splitlines()]
        _confirm_scored_smoke(smoke_scores, smoke_rows)
    created_at = datetime.now(timezone.utc).isoformat()
    if manifest_path.is_file():
        created_at = json.loads(manifest_path.read_text(encoding="utf-8"))["created_at"]
    provider = ChatCompletionsProvider(
        base_url=base_url, api_key=api_key, model_id=plan["model_ids"][0],
        max_output_tokens=plan["limits"]["max_output_tokens"],
        timeout_seconds=plan["limits"]["timeout_seconds"],
    )
    provenance = {
        "provider_endpoint": base_url.rstrip("/") + "/chat/completions",
        "prompt_template_sha256": {
            condition: prompt_template_hash(condition) for condition in plan["conditions"]
        },
        "adr_0003_date_instruction": ADR_0003_DATE_INSTRUCTION,
    }
    manifest = draft_manifest(
        {**plan, **provenance, "mode": "live-pilot",
         "approved_request_ceiling_cents": request_ceiling_cents},
        batch_id=batch_id, git_commit=runner_version.stdout.strip(),
        dataset_version=dataset["dataset_version"], dataset_hash=dataset["dataset_hash"],
        seed=execution["schedule_seed"], max_provider_retries=0, created_at=created_at,
    )
    manifest["mode"] = "live-pilot"
    manifest.update(provenance)
    manifest["execution"] = dict(execution)
    manifest["dataset_commit"] = dataset_commit
    manifest["approved_request_ceiling_cents"] = request_ceiling_cents
    manifest["reserved_smoke_usd_cents"] = 2 * request_ceiling_cents
    manifest["reserved_pilot_usd_cents"] = plan["logical_run_count"] * request_ceiling_cents
    manifest["reserved_scope_repeats_usd_cents"] = plan["logical_run_count"] * request_ceiling_cents
    manifest["reserved_replacement_smoke_usd_cents"] = 2 * request_ceiling_cents
    write_immutable(manifest_path, _json_bytes(manifest))
    store = AttemptStore(state)
    if smoke_scores is not None:
        if any(store.attempts(row["run_id"]) != [row] for row in smoke_rows):
            raise ValueError("Smoke output no longer matches the immutable attempt history")
    rows = []
    schedule = schedule_runs(selected_plan, batch_id=batch_id, seed=execution["schedule_seed"])
    for run in schedule:
        history = store.attempts(run.run_id)
        if history:
            rows.extend(history)
            continue
        claim = state / ("request-" + hashlib.sha256(run.run_id.encode("utf-8")).hexdigest())
        try:
            with claim.open("xb") as stream:
                stream.write(_json_bytes({"run_id": run.run_id, "attempt_index": 0}))
                stream.flush()
                os.fsync(stream.fileno())
        except FileExistsError:
            raise ValueError(
                "A request was reserved without a terminal artifact; reconcile it before resuming"
            ) from None

        row = run_condition_attempt(
            provider, prepared[run.task_id, run.condition], batch_id=batch_id, model_id=run.model_id,
        )
        store.write(row)
        rows.append(row)
    write_immutable(output, b"".join(_json_bytes(row) for row in rows))
    summary = {
        "mode": "live-smoke" if smoke_scores is None else "live-pilot",
        "run_count": len(rows), "artifact_path": str(output),
        "manifest_path": str(manifest_path),
    }
    if smoke_scores is None:
        summary["responses"] = [
            {"condition": row["condition"], "status": row["status"],
             "finish_reason": row["usage"]["finish_reason"], "elapsed_ms": row["usage"]["elapsed_ms"]}
            for row in rows
        ]
        summary["preflight"] = {
            "ready_for_scoring": all(
                row["status"] == "completed" and row["usage"]["finish_reason"] == "stop"
                for row in rows
            ),
            "suggested_max_output_tokens": max(plan["limits"]["max_output_tokens"], 8192)
            if any(row["usage"]["finish_reason"] == "length" for row in rows)
            else plan["limits"]["max_output_tokens"],
            "suggested_timeout_seconds": max(plan["limits"]["timeout_seconds"], 120)
            if any(row["error"] == "Provider request timed out" for row in rows)
            else plan["limits"]["timeout_seconds"],
        }
    return summary
