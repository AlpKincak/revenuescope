"""One infrastructure re-attempt for matched Valkyrie batches (ADR-0006, D10).

Only infrastructure failures are retried: a ``provider_error`` or ``harness_error`` row, or a cell that produced no
artifact at all (the sandbox failed before the agent wrote anything). Model outcomes (``completed``,
``invalid_output``, ``budget_exhausted``, ``timeout``) are never retried, whatever the answer; asking to retry one is an
error. Each cell gets at most one re-attempt, and every attempt is preserved.

The retry bundle copies the original cells unchanged except ``attempt_index`` (1), and must be built with the same
runner source and dataset commit as the original. The merged batch keeps the original rows and adds the re-attempts;
the grader input grades each cell's terminal attempt.

    python -m revenuescope.runner.matched_retry plan   --bundle B --batch C
    python -m revenuescope.runner.matched_retry bundle --bundle B --batch C --dataset-root . --output R
    python -m revenuescope.runner.matched_retry merge  --batch C --retry-batch RC --output M
"""

import argparse
import hashlib
import json
from pathlib import Path
from subprocess import check_output

from .agent_loop import sha256_text
from .attempt_store import write_immutable

INFRASTRUCTURE = ("provider_error", "harness_error")
MODEL_OUTCOMES = ("completed", "invalid_output", "budget_exhausted", "timeout")
MAX_ATTEMPTS = 2


def _rows(batch: Path) -> list[dict]:
    path = batch / "raw" / "raw.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def retry_plan(manifest: dict, batch: Path) -> dict:
    """Which planned cells may be re-attempted, and why every other cell may not."""
    by_run: dict[str, list[dict]] = {}
    for row in _rows(batch):
        by_run.setdefault(row["run_id"], []).append(row)
    receipt = json.loads((batch / "raw" / "receipt.json").read_text(encoding="utf-8"))
    missing = set(receipt.get("missing_cells", []))
    retry, keep = {}, {}
    for run_id in sorted(manifest["cells"]):
        attempts = sorted(by_run.get(run_id, []), key=lambda r: r["attempt_index"])
        if not attempts:
            if run_id in missing:
                retry[run_id] = {"next_attempt": 1, "reason": "no artifact (infrastructure)"}
            else:
                keep[run_id] = "not collected and not listed as missing"
            continue
        last = attempts[-1]
        if last["status"] in MODEL_OUTCOMES:
            keep[run_id] = f"model outcome {last['status']}: never retried"
        elif len(attempts) >= MAX_ATTEMPTS or last["attempt_index"] + 1 >= MAX_ATTEMPTS:
            keep[run_id] = "re-attempt already used"
        else:
            retry[run_id] = {"next_attempt": last["attempt_index"] + 1, "reason": f"infrastructure ({last['status']})"}
    return {"batch_id": manifest["batch_id"], "retry": retry, "not_retried": keep}


def build_retry_bundle(bundle: Path, batch: Path, destination: Path, *, root: Path) -> dict:
    """A bundle holding only the eligible cells, byte-identical to the originals except their attempt index."""
    from .matched_bundle import cell_timeout, runner_source_sha256, write_agent, write_dataset_files, write_task

    manifest = json.loads((bundle / "manifest.json").read_text(encoding="utf-8"))
    if json.loads((batch / "raw" / "manifest.json").read_text(encoding="utf-8")) != manifest:
        raise ValueError("The collected batch belongs to a different bundle")
    if manifest.get("retry_of"):
        raise ValueError("A retry bundle cannot be retried again: each cell has one re-attempt")
    if runner_source_sha256() != manifest["runner_source_sha256"]:
        raise ValueError("Re-attempts must run the same runner source as the original batch")
    if check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != manifest["dataset_commit"]:
        raise ValueError("Re-attempts must use the original dataset commit")
    plan = retry_plan(manifest, batch)
    if not plan["retry"]:
        raise ValueError("No cell is eligible for an infrastructure re-attempt")
    if destination.exists():
        raise ValueError("The retry bundle destination must not exist yet")
    retry_manifest = {k: v for k, v in manifest.items() if k != "cells"}
    retry_manifest.update(
        cells={}, retry_of={"manifest_sha256": _sha_file(bundle / "manifest.json"),
                            "batch_raw_sha256": _sha_file(batch / "raw" / "raw.jsonl")},
        retry_plan=plan,
    )
    write_agent(destination, manifest["agent_name"], manifest["model_secret_name"])
    datasets = set()
    for run_id, info in plan["retry"].items():
        original = manifest["cells"][run_id]
        source = bundle / "datasets" / original["dataset"] / original["cell"] / "environment" / "cell.json"
        cell = json.loads(source.read_text(encoding="utf-8"))
        if sha256_text(json.dumps(cell, sort_keys=True)) != original["cell_sha256"]:
            raise ValueError(f"{run_id}: the original cell file does not match the manifest")
        cell["attempt_index"] = info["next_attempt"]
        name = f"{original['cell']}-a{info['next_attempt']}"
        retry_manifest["cells"][run_id] = {"dataset": original["dataset"], "cell": name,
                                           "attempt_index": info["next_attempt"],
                                           "cell_sha256": sha256_text(json.dumps(cell, sort_keys=True))}
        write_task(destination / "datasets" / original["dataset"] / name, name, cell, cell_timeout(cell))
        datasets.add(original["dataset"])
    for dataset in sorted(datasets):
        write_dataset_files(destination / "datasets" / dataset)
    (destination / "manifest.json").write_text(json.dumps(retry_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return retry_manifest


def merge_retry(batch: Path, retry_batch: Path, destination: Path) -> dict:
    """Combine an original batch with its collected re-attempts. Every attempt is kept."""
    manifest_bytes = (batch / "raw" / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    retry_manifest = json.loads((retry_batch / "raw" / "manifest.json").read_text(encoding="utf-8"))
    if retry_manifest.get("retry_of") != {"manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
                                          "batch_raw_sha256": _sha_file(batch / "raw" / "raw.jsonl")}:
        raise ValueError("The re-attempts were not built from this batch")
    eligible = retry_plan(manifest, batch)["retry"]
    original_rows, retry_rows = _rows(batch), _rows(retry_batch)
    for row in retry_rows:
        info = eligible.get(row["run_id"])
        if info is None:
            raise ValueError(f"{row['run_id']}: not an infrastructure failure; model outcomes are never re-attempted")
        if row["attempt_index"] != info["next_attempt"]:
            raise ValueError(f"{row['run_id']}: unexpected attempt index {row['attempt_index']}")

    def transcripts(path: Path) -> dict:
        lines = (path / "raw" / "transcripts.jsonl").read_text(encoding="utf-8").splitlines()
        return {(t["run_id"], t["attempt_index"]): line for line in lines if line.strip() for t in [json.loads(line)]}

    all_transcripts = {**transcripts(batch), **transcripts(retry_batch)}
    rows = sorted(original_rows + retry_rows, key=lambda r: (r["run_id"], r["attempt_index"]))
    raw = destination / "raw"
    write_immutable(raw / "raw.jsonl", "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows).encode("utf-8"))
    write_immutable(raw / "transcripts.jsonl",
                    "".join(all_transcripts[r["run_id"], r["attempt_index"]] + "\n" for r in rows).encode("utf-8"))
    write_immutable(raw / "manifest.json", manifest_bytes)
    write_immutable(raw / "retry-manifest.json", (retry_batch / "raw" / "manifest.json").read_bytes())
    terminal = {}
    for row in rows:
        terminal[row["run_id"]] = row
    original_status = {r["run_id"]: r["status"] for r in original_rows}
    receipt = {
        "batch_id": manifest["batch_id"], "mode": "matched-v1", "planned_cells": len(manifest["cells"]),
        "collected_cells": len(terminal), "missing_cells": sorted(set(manifest["cells"]) - set(terminal)),
        "batch_complete": set(terminal) == set(manifest["cells"]),
        "retried": {run_id: {"original": original_status.get(run_id, "missing"),
                             "re_attempt": terminal[run_id]["status"] if run_id in terminal else "missing"}
                    for run_id in sorted(eligible) if any(r["run_id"] == run_id for r in retry_rows)},
        "not_retried_infrastructure": sorted(r for r in eligible if not any(x["run_id"] == r for x in retry_rows)),
        "statuses": {s: sum(1 for r in terminal.values() if r["status"] == s)
                     for s in sorted({r["status"] for r in terminal.values()})},
        "sha256": {name: _sha_file(raw / name) for name in ("raw.jsonl", "transcripts.jsonl", "manifest.json",
                                                             "retry-manifest.json")},
    }
    write_immutable(raw / "receipt.json", (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("plan", "bundle", "merge"))
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--retry-batch", type=Path)
    parser.add_argument("--dataset-root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "plan":
        manifest = json.loads((args.bundle / "manifest.json").read_text(encoding="utf-8"))
        print(json.dumps(retry_plan(manifest, args.batch), indent=2, sort_keys=True))
    elif args.command == "bundle":
        result = build_retry_bundle(args.bundle, args.batch, args.output, root=args.dataset_root)
        print(f"Prepared {len(result['cells'])} re-attempt cells at {args.output}. Nothing was uploaded.")
    else:
        print(json.dumps(merge_retry(args.batch, args.retry_batch, args.output), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
