"""Collect the two managed smoke artifacts without rewriting provider responses."""

import argparse
import json
from pathlib import Path

from .attempt_store import write_immutable
from .records import RAW_VALIDATOR, _reject_constant, _unique_object
from .schedule import logical_run_id


def _decode_json(data: bytes) -> dict:
    decoded = json.loads(data, parse_constant=_reject_constant, object_pairs_hook=_unique_object)
    if not isinstance(decoded, dict):
        raise ValueError("Expected a JSON object")
    return decoded


def collect_pair(
    *, manifest: Path, b_artifacts: Path, c_artifacts: Path, destination: Path
) -> dict:
    manifest_bytes = manifest.read_bytes()
    expected = _decode_json(manifest_bytes)
    if (
        expected.get("mode") != "valkyrie-live-smoke"
        or sorted(expected.get("conditions", [])) != ["B", "C"]
        or len(expected.get("task_ids", [])) != 1 or len(expected.get("model_ids", [])) != 1
    ):
        raise ValueError("Expected a one-task, one-model Valkyrie B/C smoke manifest")
    task_id = expected["task_ids"][0]
    model_id = expected["model_ids"][0]
    batch_id = expected["batch_id"]
    raw_lines = []
    observations = []
    for condition, directory in (("B", b_artifacts), ("C", c_artifacts)):
        if _decode_json((directory / "manifest.json").read_bytes()) != expected:
            raise ValueError(f"{condition} result manifest disagrees with the pre-run manifest")
        raw_lines_in_file = (directory / "raw.jsonl").read_bytes().splitlines()
        if len(raw_lines_in_file) != 1:
            raise ValueError(f"Condition {condition} must contain exactly one raw row")
        raw = raw_lines_in_file[0]
        row = _decode_json(raw)
        RAW_VALIDATOR.validate(row)
        if (
            row["run_id"] != logical_run_id(batch_id, task_id, model_id, condition, 0)
            or (row["batch_id"], row["task_id"], row["model_id"], row["condition"])
            != (batch_id, task_id, model_id, condition)
            or row["attempt_index"] != 0 or row["repeat_index"] != 0
            or row["tool_trace"] or row["usage"]["tool_calls"] != 0
        ):
            raise ValueError(f"Condition {condition} raw identity or trace does not match the smoke plan")
        raw_lines.append(raw + b"\n")
        observations.append({
            "condition": condition, "status": row["status"],
            "finish_reason": row["usage"].get("finish_reason"), "elapsed_ms": row["usage"]["elapsed_ms"],
        })
    ready = all(
        item["status"] == "completed" and item["finish_reason"] == "stop"
        for item in observations
    )
    output = {
        "batch_id": batch_id, "task_id": task_id, "ready_for_scoring": ready,
        "responses": observations,
    }
    write_immutable(destination / "raw.jsonl", b"".join(raw_lines))
    write_immutable(destination / "manifest.json", manifest_bytes)
    write_immutable(
        destination / "receipt.json", (json.dumps(output, indent=2, sort_keys=True) + "\n").encode(),
    )
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--b-artifacts", type=Path, required=True)
    parser.add_argument("--c-artifacts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = collect_pair(
        manifest=args.manifest, b_artifacts=args.b_artifacts,
        c_artifacts=args.c_artifacts, destination=args.output,
    )
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
