"""Terminal-cell reconciliation for a matched batch (ADR-0007 A8).

Every scheduled cell of the batch manifest gets exactly one explicit outcome; nothing is inferred from the results:

==================================  ===============================================================================
outcome                             meaning
==================================  ===============================================================================
model_outcome                       a terminal score row with a model status (completed, invalid_output,
                                    budget_exhausted, timeout): in every denominator (ANALYSIS.md section 1)
infrastructure_after_reattempt      the terminal row is infrastructure-missing after the single D10 re-attempt:
                                    excluded and listed
infrastructure_not_reattempted      infrastructure-missing on the first attempt with no re-attempt recorded. The
                                    registered rule excludes infrastructure cells *after* the re-attempt, so the
                                    batch is not final while any cell is in this state
unrecorded                          no terminal score row at all (no artifact). Listed; the batch is not final
==================================  ===============================================================================

A score row that is unplanned, from another batch, a second row for one cell, an attempt beyond the single
re-attempt, or a run ID that does not match the cell is an error, never a silent drop.

    python -m revenuescope.analysis.reconcile --manifest raw/manifest.json --scores scores.jsonl
"""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from revenuescope.grading.scorer import GRADER_VERSION, POLICY
from revenuescope.runner.schedule import logical_run_id
from revenuescope.runner.tool_client import TOOL_CALL_POLICY
from revenuescope.runner.tools import ACCOUNTING_POLICY_ID

FREEZE = Path(__file__).resolve().parents[2] / "datasets" / "v0.2" / "freeze.json"

INFRASTRUCTURE = {"provider_error", "harness_error"}
MODEL_STATUSES = {"completed", "invalid_output", "budget_exhausted", "timeout"}
OUTCOMES = ("model_outcome", "infrastructure_after_reattempt", "infrastructure_not_reattempted", "unrecorded")
MAX_ATTEMPT_INDEX = 1   # ADR-0006 D10: the original attempt (0) and at most one infrastructure re-attempt (1)


def reconcile(manifest: dict, scores: list[dict]) -> dict:
    if manifest.get("mode") != "matched-v1" or not manifest.get("planned_cells"):
        raise ValueError("Reconciliation needs a matched-v1 manifest with planned cells")
    batch = manifest["batch_id"]
    planned: dict[tuple, dict] = {}
    for c in manifest["planned_cells"]:
        key = (c["model_id"], c["condition"], c["task_id"], c["repeat_index"])
        if key in planned:
            raise ValueError(f"Duplicate planned cell {key}")
        planned[key] = c
    terminal: dict[tuple, dict] = {}
    for s in scores:
        key = (s["model_id"], s["condition"], s["task_id"], s["repeat_index"])
        if s.get("batch_id") != batch:
            raise ValueError(f"Score row {s.get('run_id')} belongs to batch {s.get('batch_id')}, not {batch}")
        if key not in planned:
            raise ValueError(f"Score row {s['run_id']} is not a planned cell of this batch")
        if key in terminal:
            raise ValueError(f"Two score rows for one planned cell {key}: select terminal attempts first")
        if s["run_id"] != logical_run_id(batch, s["task_id"], s["model_id"], s["condition"], s["repeat_index"]):
            raise ValueError(f"Score row {s['run_id']} does not carry its cell's logical run ID")
        if type(s["attempt_index"]) is not int or not 0 <= s["attempt_index"] <= MAX_ATTEMPT_INDEX:
            raise ValueError(f"Score row {s['run_id']} has attempt {s['attempt_index']}: one re-attempt at most (D10)")
        if s["status"] not in INFRASTRUCTURE | MODEL_STATUSES:
            raise ValueError(f"Score row {s['run_id']} has unknown status {s['status']!r}")
        category = "infrastructure_missing" if s["status"] in INFRASTRUCTURE else "model_attempt"
        if s.get("operational_category", category) != category:
            raise ValueError(f"Score row {s['run_id']}: operational category disagrees with its status")
        terminal[key] = s
    cells, by_cell = [], defaultdict(Counter)
    for key in sorted(planned):
        model, condition, task, repeat = key
        s = terminal.get(key)
        if s is None:
            outcome, status, attempt = "unrecorded", None, None
        elif s["status"] in MODEL_STATUSES:
            outcome, status, attempt = "model_outcome", s["status"], s["attempt_index"]
        else:
            outcome = "infrastructure_after_reattempt" if s["attempt_index"] == 1 else "infrastructure_not_reattempted"
            status, attempt = s["status"], s["attempt_index"]
        cells.append({"model_id": model, "condition": condition, "task_id": task, "repeat_index": repeat,
                      "run_id": logical_run_id(batch, task, model, condition, repeat), "outcome": outcome,
                      "status": status, "attempt_index": attempt})
        by_cell[f"{model}|{condition}"][outcome] += 1
    totals = Counter(c["outcome"] for c in cells)
    pending = totals["infrastructure_not_reattempted"] + totals["unrecorded"]
    return {
        "batch_id": batch, "purpose": manifest.get("purpose"),
        "excluded_from_results": manifest.get("excluded_from_results"),
        "evaluation_results": manifest.get("purpose") == "evaluation" and manifest.get("excluded_from_results") is False,
        "planned_cells": len(planned), "outcomes": {o: totals[o] for o in OUTCOMES},
        "final": pending == 0,
        "by_model_condition": {k: {o: v[o] for o in OUTCOMES} | {"planned": sum(v.values())}
                               for k, v in sorted(by_cell.items())},
        "excluded_or_pending": [c for c in cells if c["outcome"] != "model_outcome"],
    }


def check_denominators(reconciliation: dict, report: dict) -> None:
    """The report's eligible runs per model and condition must equal the reconciled model outcomes."""
    for key, counts in reconciliation["by_model_condition"].items():
        cell = report["cells"].get(key)
        eligible = cell["eligible_runs"] if cell else 0
        if eligible != counts["model_outcome"]:
            raise ValueError(f"{key}: the report uses {eligible} runs, reconciliation has {counts['model_outcome']} "
                             "model outcomes")


def check_audit(audit: dict, scores: list[dict]) -> None:
    """The grader input audit and the score rows describe the same terminal attempts, one to one."""
    graded = {(e["run_id"], e["attempt_index"]) for e in audit["rows"] if e["graded"]}
    scored = [(s["run_id"], s["attempt_index"]) for s in scores]
    if len(set(scored)) != len(scored):
        raise ValueError("Two score rows for one attempt")
    if set(scored) != graded:
        raise ValueError(f"Score rows and the grader input audit disagree: {len(set(scored) - graded)} rows were not "
                         f"graded from this input, {len(graded - set(scored))} graded attempts have no score row")
    if any(s.get("batch_id") != audit["batch_id"] for s in scores):
        raise ValueError("Score rows belong to a batch other than the audited one")


def validate_evaluation(manifest: dict, manifest_sha256: str, audit: dict, scores: list[dict],
                        reconciliation: dict, *, freeze: dict | None = None) -> None:
    """ADR-0007 A8.10 (U3): a report may be labelled evaluation results only from an authoritative evaluation
    manifest whose purpose, dataset version, protocol, policies, profiles and scheduled cells match the frozen v0.2
    evaluation, with the audited terminal attempts and a final reconciliation. Every problem is listed."""
    freeze = freeze or json.loads(FREEZE.read_text(encoding="utf-8"))
    problems = []

    def need(ok: bool, message: str) -> None:
        if not ok:
            problems.append(message)
    need(manifest.get("purpose") == "evaluation" and manifest.get("excluded_from_results") is False,
         f"batch purpose is {manifest.get('purpose')!r}, not evaluation (calibration and verification never report as "
         "evaluation)")
    need(manifest.get("split") == "heldout", f"split is {manifest.get('split')!r}, not heldout")
    need(manifest.get("dataset") == freeze["dataset"], f"dataset {manifest.get('dataset')!r} is not {freeze['dataset']}")
    need(manifest.get("dataset_hash") == freeze["confidential_dataset_hash"],
         "dataset hash differs from the frozen confidential commitment")
    need((manifest.get("dataset_protocol") or {}).get("sha256") == freeze["protocol_sha256"],
         "dataset protocol differs from the frozen protocol")
    need(manifest.get("tool_call_policy") == TOOL_CALL_POLICY,
         f"tool-call policy {manifest.get('tool_call_policy')!r} is not the frozen {TOOL_CALL_POLICY}")
    need(manifest.get("accounting_policy") == ACCOUNTING_POLICY_ID, "tool accounting policy differs")
    profiles = manifest.get("profiles") or {}
    need(bool(profiles) and set(profiles) == set(manifest.get("model_ids") or [])
         and all(isinstance(v, dict) and v.get("sha256") for v in profiles.values()),
         "profiles do not match the scheduled models one to one (ADR-0006 D17)")
    cells = manifest.get("planned_cells") or []
    need(all(str(c.get("task_id", "")).startswith("heldout_") for c in cells),
         "scheduled cells include non-evaluation tasks")
    need(audit.get("source_manifest_sha256") == manifest_sha256, "the grader input was prepared from another manifest")
    need(audit.get("batch_id") == manifest.get("batch_id") and audit.get("excluded_from_results") is False,
         "the grader input audit belongs to another batch or purpose")
    need(all(s.get("batch_id") == manifest.get("batch_id") for s in scores), "score rows from another batch")
    need(all(str(s.get("task_id", "")).startswith("heldout_") for s in scores),
         "score rows include non-evaluation tasks (calibration contamination)")
    need(all(s.get("model_id") in profiles for s in scores), "score rows for a model without a profile")
    need(all(s.get("grader_version") == GRADER_VERSION and s.get("policy_id") == POLICY["id"] for s in scores),
         "score rows were not produced by the frozen grader and policy")
    need(reconciliation.get("final") is True,
         f"the batch is incomplete: {reconciliation['outcomes']['infrastructure_not_reattempted']} infrastructure "
         f"cells await their re-attempt and {reconciliation['outcomes']['unrecorded']} cells are unrecorded")
    if problems:
        raise ValueError("Not evaluation results: " + "; ".join(problems))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    scores = [json.loads(line) for line in args.scores.read_text(encoding="utf-8").splitlines() if line.strip()]
    text = json.dumps(reconcile(manifest, scores), indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
