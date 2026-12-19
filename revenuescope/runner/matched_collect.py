"""Collect a matched A/B/C batch downloaded from Valkyrie, verifying every cell (ADR-0006).

Each downloaded cell (``<download>/<cell>/scope/``) must contain one raw row, its transcript and the cell hash. A cell
is accepted only if:
- its identity matches the manifest;
- the row satisfies the run contract;
- the transcript's ``raw_row_sha256`` links to the row;
- the profile and prompt hashes match the manifest;
- (Condition A) every tool call replays byte for byte against the pinned dataset.

Accepted cells are written as ``raw/raw.jsonl``, ``raw/transcripts.jsonl``, ``raw/manifest.json`` and
``raw/receipt.json``. Missing cells are listed, never hidden.
"""

import argparse
import hashlib
import json
from pathlib import Path

from .agent_loop import canonical, sha256_text
from .attempt_store import write_immutable
from .extraction import strict_json_loads
from .lineage import transcript_bytes, verify_attempt_pair
from .inputs import load_visible_records
from .records import RAW_VALIDATOR
from .protocols import protocol_from_config
from .replay import replay_trace


def _world(root: Path, environment_id: str) -> Path:
    if environment_id == "dev_atlas_001":
        return root / "fixtures" / "atlas"
    return root / "data" / environment_id.split("_", 1)[0] / environment_id


def _verify_cell(run_id: str, expected: dict, manifest: dict, scope: Path, root: Path, worlds: dict) -> tuple[bytes, bytes]:
    lines = (scope / "raw.jsonl").read_bytes().splitlines()
    if len(lines) != 1:
        raise ValueError(f"{run_id}: expected exactly one raw row")
    row = strict_json_loads(lines[0])
    RAW_VALIDATOR.validate(row)
    if row["run_id"] != run_id or row["batch_id"] != manifest["batch_id"] or row["attempt_index"] != expected.get("attempt_index", 0):
        raise ValueError(f"{run_id}: row identity does not match the manifest")
    transcript = strict_json_loads((scope / "transcript.json").read_bytes())
    if transcript.get("raw_row_sha256") != sha256_text(canonical(row)) or transcript.get("run_id") != run_id:
        raise ValueError(f"{run_id}: transcript is not linked to its raw row")
    if transcript.get("inference_profile_sha256") != manifest["profiles"][row["model_id"]]["sha256"]:
        raise ValueError(f"{run_id}: ran with a profile other than the manifest's")
    problems = verify_attempt_pair(row, transcript, manifest)       # A9: schema, policy, runner, profile body, fields
    if problems:
        raise ValueError(f"{run_id}: transcript and raw row are not one attempt: {problems[:3]}")
    if (scope / "cell-sha256.txt").read_text(encoding="utf-8").strip() != expected["cell_sha256"]:
        raise ValueError(f"{run_id}: executed a cell other than the bundled one")
    if row["condition"] == "A":
        env = row["environment_id"]
        if env not in worlds:
            worlds[env] = load_visible_records(_world(root, env))
        protocol = protocol_from_config(manifest.get("dataset_protocol"))
        mismatches = replay_trace(row, worlds[env], policy=protocol.policy,
                                  max_retrieval_calls=manifest["limits"]["max_retrieval_calls"],
                                  max_submissions=manifest["limits"]["max_submissions"],
                                  record_format=protocol.record_format)
        if mismatches:
            raise ValueError(f"{run_id}: tool trace does not replay: {mismatches[:3]}")
    elif "extraction" not in row:
        raise ValueError(f"{run_id}: B/C rows must record their ADR-0005 extraction")
    return lines[0] + b"\n", transcript_bytes(transcript)


def collect_matched(*, manifest: Path, downloaded: Path, root: Path, destination: Path, require_complete: bool = False) -> dict:
    manifest_bytes = manifest.read_bytes()
    expected = json.loads(manifest_bytes)
    if expected.get("mode") != "matched-v1" or not expected.get("cells"):
        raise ValueError("Expected a matched-v1 bundle manifest")
    known = {c["cell"] for c in expected["cells"].values()}
    present = {p.parent.parent.name for p in downloaded.glob("*/scope/raw.jsonl")}
    if present - known:
        raise ValueError(f"Downloaded cells outside this manifest: {sorted(present - known)[:3]}")
    rows, transcripts, missing, statuses, worlds = [], [], [], {}, {}
    incomplete = []
    for run_id in sorted(expected["cells"]):
        cell = expected["cells"][run_id]
        scope = downloaded / cell["cell"] / "scope"
        if not (scope / "raw.jsonl").is_file():
            missing.append(run_id)
            continue
        absent = [n for n in ("transcript.json", "cell-sha256.txt") if not (scope / n).is_file()]
        if absent:          # a partial artifact is a lost artifact (infrastructure), listed, never a crash (A9)
            missing.append(run_id)
            incomplete.append({"run_id": run_id, "absent": absent})
            continue
        row, transcript = _verify_cell(run_id, cell, expected, scope, root, worlds)
        rows.append(row)
        transcripts.append(transcript)
        status = json.loads(row)["status"]
        statuses[status] = statuses.get(status, 0) + 1
    if not rows:
        raise ValueError("No verified cells are available")
    if missing and require_complete:
        raise ValueError(f"The batch is incomplete: {len(missing)} cells missing")
    raw = destination / "raw"
    write_immutable(raw / "raw.jsonl", b"".join(rows))
    write_immutable(raw / "transcripts.jsonl", b"".join(transcripts))
    write_immutable(raw / "manifest.json", manifest_bytes)
    receipt = {
        "batch_id": expected["batch_id"], "mode": "matched-v1", "planned_cells": len(expected["cells"]),
        "collected_cells": len(rows), "missing_cells": missing, "incomplete_cells": incomplete,
        "batch_complete": not missing,
        "statuses": dict(sorted(statuses.items())),
        "sha256": {name: hashlib.sha256((raw / name).read_bytes()).hexdigest()
                   for name in ("raw.jsonl", "transcripts.jsonl", "manifest.json")},
    }
    write_immutable(raw / "receipt.json", (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--download", type=Path, required=True)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    receipt = collect_matched(manifest=args.manifest, downloaded=args.download, root=args.dataset_root,
                              destination=args.output, require_complete=args.require_complete)
    print(json.dumps(receipt, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
