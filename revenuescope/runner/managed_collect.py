"""Collect managed Valkyrie artifacts without rewriting provider responses."""

import argparse
import json
import re
from pathlib import Path

from .attempt_store import write_immutable
from .chat_provider import VERCEL_GATEWAY_URL
from .extraction import extract_submission, strict_json_loads
from .records import RAW_VALIDATOR
from .schedule import logical_run_id


def _decode_json(data: bytes) -> dict:
    decoded = strict_json_loads(data)
    if not isinstance(decoded, dict):
        raise ValueError("Expected a JSON object")
    return decoded


def _read_cell(expected: dict, task_id: str, condition: str, directory: Path) -> tuple[bytes, dict]:
    if _decode_json((directory / "manifest.json").read_bytes()) != expected:
        raise ValueError(f"{task_id}/{condition} result manifest disagrees with the pre-run manifest")
    lines = (directory / "raw.jsonl").read_bytes().splitlines()
    if len(lines) != 1:
        raise ValueError(f"{task_id}/{condition} must contain exactly one raw row")
    raw = lines[0]
    row = _decode_json(raw)
    RAW_VALIDATOR.validate(row)
    policy_is_adr5 = expected.get("submission_policy") == "adr-0005"
    if (
        policy_is_adr5 != ("extraction" in row)
        or (policy_is_adr5 and row["status"] == "completed" and row["extraction"] is None)
    ):
        raise ValueError(f"{task_id}/{condition} extraction metadata does not match the plan")
    if row["status"] == "completed":
        if policy_is_adr5:
            parsed, extraction = extract_submission(row["submission_raw"])
            if extraction != row["extraction"]:
                raise ValueError(f"{task_id}/{condition} accepted extraction differs from raw response")
        else:
            parsed = strict_json_loads(row["submission_raw"])
        if json.dumps(parsed, sort_keys=True) != json.dumps(row["submission_parsed"], sort_keys=True):
            raise ValueError(f"{task_id}/{condition} accepted JSON differs from raw response")
    elif row["submission_parsed"] is not None:
        raise ValueError(f"{task_id}/{condition} non-completed row cannot contain an accepted response")

    batch_id, model_id = expected["batch_id"], expected["model_ids"][0]
    world_id = task_id.rsplit("_t", 1)[0]
    if (
        row["run_id"] != logical_run_id(batch_id, task_id, model_id, condition, 0)
        or (row["batch_id"], row["task_id"], row["model_id"], row["condition"])
        != (batch_id, task_id, model_id, condition)
        or row["environment_id"] != world_id or row["pair_group_id"] != world_id
        or row["attempt_index"] != 0 or row["repeat_index"] != 0
        or row["tool_trace"] or row["usage"]["tool_calls"] != 0
    ):
        raise ValueError(f"{task_id}/{condition} raw identity or trace does not match the plan")
    observation = {
        "condition": condition, "status": row["status"],
        "finish_reason": row["usage"].get("finish_reason"), "elapsed_ms": row["usage"]["elapsed_ms"],
    }
    if policy_is_adr5:
        observation["extraction"] = row["extraction"]
    return raw + b"\n", observation


def _publish(destination: Path, manifest: bytes, lines: list[bytes], receipt: dict) -> None:
    write_immutable(destination / "raw.jsonl", b"".join(lines))
    write_immutable(destination / "manifest.json", manifest)
    write_immutable(
        destination / "receipt.json", (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode(),
    )


def collect_pair(
    *, manifest: Path, b_artifacts: Path, c_artifacts: Path, destination: Path
) -> dict:
    manifest_bytes = manifest.read_bytes()
    expected = _decode_json(manifest_bytes)
    if (
        expected.get("mode") not in ("valkyrie-live-smoke", "valkyrie-adr0005-calibration")
        or sorted(expected.get("conditions", [])) != ["B", "C"]
        or len(expected.get("task_ids", [])) != 1 or len(expected.get("model_ids", [])) != 1
    ):
        raise ValueError("Expected a one-task, one-model Valkyrie B/C smoke manifest")
    task_id = expected["task_ids"][0]
    batch_id = expected["batch_id"]
    raw_lines = []
    observations = []
    for condition, directory in (("B", b_artifacts), ("C", c_artifacts)):
        raw, observation = _read_cell(expected, task_id, condition, directory)
        raw_lines.append(raw)
        observations.append(observation)
    ready = all(
        item["status"] == "completed" and item["finish_reason"] == "stop"
        for item in observations
    )
    output = {
        "batch_id": batch_id, "task_id": task_id, "ready_for_scoring": ready,
        "responses": observations,
    }
    _publish(destination, manifest_bytes, raw_lines, output)
    return output


def collect_pilot(
    *, manifest: Path, downloaded: Path, destination: Path, require_complete: bool = False
) -> dict:
    return collect_reportable(
        manifest=manifest, downloaded=downloaded, destination=destination,
        require_complete=require_complete, split="pilot",
    )


def collect_reportable(
    *, manifest: Path, downloaded: Path, destination: Path, require_complete: bool, split: str
) -> dict:
    """Collect verified pilot or held-out cells, optionally as a partial snapshot."""
    task_count = {"pilot": 9, "heldout": 24}[split]
    manifest_bytes = manifest.read_bytes()
    expected = _decode_json(manifest_bytes)
    task_ids = expected.get("task_ids", [])
    gateway_b = (
        split == "heldout" and expected.get("gateway_route") == "openai"
        and expected.get("provider_endpoint") == VERCEL_GATEWAY_URL + "/chat/completions"
    )
    conditions = ("B",) if gateway_b else ("B", "C")
    if (
        expected.get("mode") != f"valkyrie-adr0005-{split}"
        or expected.get("excluded_from_results") is not False
        or expected.get("submission_policy") != "adr-0005"
        or sorted(expected.get("conditions", [])) != list(conditions)
        or not isinstance(task_ids, list) or len(task_ids) != task_count
        or any(
            not isinstance(task_id, str) or not re.fullmatch(rf"{split}_[a-z0-9]+_[0-9]{{3}}_t[0-9]{{2}}", task_id)
            for task_id in task_ids
        )
        or len(set(task_ids)) != task_count or len(expected.get("model_ids", [])) != 1
    ):
        raise ValueError(f"Expected the reportable {task_count}-task ADR-0005 {split} manifest")

    rows = []
    missing = []
    observations = []
    expected_folders = set()
    for task_id in sorted(task_ids):
        for condition in conditions:
            slug = f"{task_id.replace('_', '-')}-{condition.lower()}"
            expected_folders.add(slug)
            directory = downloaded / slug / "scope"
            if not (directory / "raw.jsonl").is_file() or not (directory / "manifest.json").is_file():
                missing.append({"task_id": task_id, "condition": condition})
                continue
            raw, observation = _read_cell(expected, task_id, condition, directory)
            rows.append(raw)
            observations.append({"task_id": task_id, **observation})
    observed_folders = {path.parent.parent.name for path in downloaded.glob("*/scope/raw.jsonl")}
    if observed_folders - expected_folders:
        raise ValueError(f"Downloaded artifacts include cells outside this {split} manifest")
    if not rows:
        raise ValueError(f"No verified {split} rows are available")
    if missing and require_complete:
        raise ValueError(f"{split.capitalize()} artifacts are incomplete: {len(missing)} cells missing")
    receipt = {
        "batch_id": expected["batch_id"],
        "expected_rows": len(conditions) * task_count,
        "collected_rows": len(rows),
        "batch_complete": not missing,
        "missing_cells": missing,
        "responses": observations,
    }
    _publish(destination, manifest_bytes, rows, receipt)
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--b-artifacts", type=Path)
    parser.add_argument("--c-artifacts", type=Path)
    reportable = parser.add_mutually_exclusive_group()
    reportable.add_argument("--pilot-download", type=Path)
    reportable.add_argument("--heldout-download", type=Path)
    parser.add_argument("--require-complete", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    downloaded = args.pilot_download or args.heldout_download
    if downloaded is not None:
        if args.b_artifacts or args.c_artifacts:
            parser.error("Use a batch download or a B/C smoke pair")
        receipt = collect_reportable(
            manifest=args.manifest, downloaded=downloaded,
            destination=args.output, require_complete=args.require_complete,
            split="heldout" if args.heldout_download else "pilot",
        )
    else:
        if args.b_artifacts is None or args.c_artifacts is None or args.require_complete:
            parser.error("Use --pilot-download, --heldout-download, or both smoke artifact directories")
        receipt = collect_pair(
            manifest=args.manifest, b_artifacts=args.b_artifacts,
            c_artifacts=args.c_artifacts, destination=args.output,
        )
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
