"""ADR-0007 A8: compare the section 3 estimates before A8 (base commit 0339344) and after, on synthetic batches only.

The pre-A8 module is read from git at the base commit into a temporary directory, so the comparison needs a full
clone. Expected: on a balanced batch every estimate A8 did not correct is identical, and the two corrected ones
(evidence-complete rate, calls per exact success) differ as described in docs/v02/A8_REVIEW.md. On an unbalanced
batch with infrastructure failures, the pre-A8 exact-versus-total rate is run-weighted and its retrieval
denominator includes infrastructure runs.

    python docs/v02/a8_compare.py
"""

import importlib.util
import random
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "03393447831f3c58dbe08b1408b6f12289040013"
sys.path.insert(0, str(ROOT))
from revenuescope.analysis import inference as new  # noqa: E402


def load_old():
    source = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE}:revenuescope/analysis/inference.py"],
                            capture_output=True, text=True, check=True).stdout
    path = Path(tempfile.mkdtemp()) / "inference_before_a8.py"
    path.write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("inference_before_a8", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def synthetic(worlds=20, reps=3, seed=2):
    rng = random.Random(seed)
    rows = []
    for w in range(worlds):
        effect = rng.gauss(0, 0.25)
        for t in range(1, 4):
            task = f"heldout_w{w:02d}_001_t{t:02d}"
            for rep in range(reps):
                ok = rng.random() < min(1, max(0, 0.4 + effect))
                rows.append({"model_id": "m", "condition": "A", "task_id": task, "repeat_index": rep,
                             "run_id": f"{task}/{rep}", "attempt_index": 0, "status": "completed",
                             "operational_category": "model_attempt", "exact_scope": ok,
                             "numerical_correct": ok or rng.random() < 0.2, "strict_success": ok and rng.random() < 0.8,
                             "evidence_complete": rng.random() < 0.6, "expected_canonical_ids": [f"D{w}{t}"],
                             "included_canonical_ids": [f"D{w}{t}"] if ok else ["D999"]})
    return rows


def diagnostics(rows, rng):
    return [{"run_id": r["run_id"], "attempt_index": 0, "model_id": "m", "condition": "A", "task_id": r["task_id"],
             "status": r["status"], "category": "infrastructure_missing" if r["status"] == "provider_error"
             else "success" if r["strict_success"] else "retrieval",
             "retrieval": {"retrieval_calls": rng.randint(5, 50), "invalid_calls": 0, "over_budget_calls": 0,
                           "in_scope_retrieval": rng.random(), "world_fraction_retrieved": rng.random() / 5,
                           "task_relevant_complete_at_call": 3}} for r in rows]


def main() -> None:
    old = load_old()
    rng = random.Random(1)
    rows = synthetic()
    diags = diagnostics(rows, rng)
    o, n = old.exact_versus_total(rows, "m", "A"), new.exact_versus_total(rows, "m", "A", resamples=200)
    print("Balanced batch (20 worlds x 3 tasks x 3 repetitions, no infrastructure):")
    print(f"  exact / total / right-total-wrong-scope: before {[o['exact_scope_rate'], o['total_correct_rate'], o['right_total_wrong_scope_rate']]}"
          f"  after {[n['exact_scope']['mean'], n['total_correct']['mean'], n['right_total_wrong_scope']['mean']]}")
    o, n = old.contrast_consistency(rows, "m", "A"), new.contrast_consistency(rows, "m", "A", resamples=200)
    print(f"  all-three-exact / insensitive pairs: before {[o['all_three_exact_rate'], o['insensitive_pair_rate']]}"
          f"  after {[n['all_three_exact']['mean'], n['insensitive_pairs']['mean']]}")
    o, n = old.retrieval_efficiency(diags, "m"), new.retrieval_efficiency(rows, diags, "m", resamples=200)
    print(f"  mean retrieval calls: before {o['mean_retrieval_calls']}  after {n['mean_retrieval_calls']['mean']}")
    print(f"  evidence-complete rate: before {o['evidence_complete_rate']}  after {n['evidence_completeness']['rate']['mean']}")
    print(f"  calls per success: before {o['calls_per_success']} (strict divisor)  after {n['calls_per_exact_success']['mean']}"
          f" per exact, {n['calls_per_strict_success']['mean']} per strict")
    rng2 = random.Random(7)
    unbalanced = [dict(r) for r in rows if rng2.random() > 0.15]
    for r in unbalanced:
        if rng2.random() < 0.05:
            r.update(status="provider_error", operational_category="infrastructure_missing", exact_scope=None,
                     numerical_correct=None, strict_success=None, evidence_complete=None)
    diags2 = diagnostics(unbalanced, rng2)
    o, n = old.exact_versus_total(unbalanced, "m", "A"), new.exact_versus_total(unbalanced, "m", "A", resamples=200)
    primary = new.clustered_mean(new.task_values(unbalanced, "m", "A", "exact_scope"), resamples=200)["mean"]
    print("Unbalanced batch (15% of runs dropped, 5% infrastructure):")
    print(f"  exact-scope rate: before {o['exact_scope_rate']} (run-weighted)  after {n['exact_scope']['mean']}"
          f"  primary estimate {primary}")
    o, n = old.retrieval_efficiency(diags2, "m"), new.retrieval_efficiency(unbalanced, diags2, "m", resamples=200)
    print(f"  retrieval runs: before {o['runs']} (infrastructure included)  after {n['runs']} eligible,"
          f" {n['excluded_infrastructure_runs']} excluded")


if __name__ == "__main__":
    main()
