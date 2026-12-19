"""The v0.2 inferential analysis (docs/v02/ANALYSIS.md) on synthetic batches with known structure."""

import json
import random
import subprocess
import sys
from pathlib import Path

from revenuescope.analysis import inference as inf

ROOT = Path(__file__).resolve().parents[2]


def synthetic(worlds=20, reps=3, rates=None, world_sd=0.25, seed=1):
    """Two models x three conditions; per-world random effects make tasks of a world correlated."""
    rates = rates or {("m/strong", "A"): 0.8, ("m/strong", "B"): 0.7, ("m/strong", "C"): 0.9,
                      ("m/weak", "A"): 0.4, ("m/weak", "B"): 0.5, ("m/weak", "C"): 0.6}
    rng = random.Random(seed)
    rows, meta = [], {}
    for w in range(worlds):
        effect = rng.gauss(0, world_sd)
        env = f"heldout_w{w:02d}_001"
        for t in range(1, 4):
            task = f"{env}_t{t:02d}"
            meta[task] = {"family_label": f"F{w % 5 + 1}", "difficulty": (1, 3, 4)[t - 1], "world": env}
            expected = [f"D{w:02d}{t}"]
            for (model, condition), p in rates.items():
                for rep in range(reps):
                    ok = rng.random() < min(1, max(0, p + effect))
                    rows.append({"model_id": model, "condition": condition, "task_id": task, "repeat_index": rep,
                                 "status": "completed", "operational_category": "scored", "exact_scope": ok,
                                 "numerical_correct": ok or rng.random() < 0.2, "strict_success": ok,
                                 "expected_canonical_ids": expected,
                                 "included_canonical_ids": expected if ok else ["D999"]})
    return rows, meta


def test_clustered_intervals_are_deterministic_and_wider_than_naive():
    rows, meta = synthetic()
    values = inf.task_values(rows, "m/strong", "A", "exact_scope")
    a = inf.clustered_mean(values, resamples=1000, seed=3)
    assert a == inf.clustered_mean(values, resamples=1000, seed=3)
    assert a["worlds"] == 20 and a["tasks"] == 60 and a["ci"][0] < a["mean"] < a["ci"][1]
    p = a["mean"]
    naive = 1.96 * (p * (1 - p) / 60) ** 0.5
    assert (a["ci"][1] - a["ci"][0]) / 2 > 0.8 * naive


def test_paired_comparison_finds_a_real_difference_and_not_a_null_one():
    rows, _ = synthetic()
    real = inf.paired(rows, ("m/strong", "A"), ("m/weak", "A"), "exact_scope", resamples=1000)
    assert real["mean_difference"] > 0.2 and real["ci"][0] > 0 and real["p_sign_flip_worlds"] < 0.01
    rows, _ = synthetic(rates={("x", "A"): 0.6, ("y", "A"): 0.6}, seed=4)
    null = inf.paired(rows, ("x", "A"), ("y", "A"), "exact_scope", resamples=1000)
    assert null["ci"][0] < 0 < null["ci"][1] and null["p_sign_flip_worlds"] > 0.05


def test_holm_adjustment():
    assert inf.holm([0.01, 0.04, 0.03]) == [0.03, 0.06, 0.06]


def test_sign_flip_is_exact_for_few_worlds():
    assert inf.sign_flip_p([1.0, 1.0, 1.0]) == 0.25            # only the all-positive and all-negative flips
    assert inf.sign_flip_p([0.0, 0.0]) == 1.0


def test_infrastructure_missing_is_excluded_and_invalid_counts_as_failure():
    base = {"model_id": "m", "condition": "A", "task_id": "heldout_w_001_t01", "repeat_index": 0}
    rows = [{**base, "status": "completed", "operational_category": "scored", "exact_scope": True},
            {**base, "repeat_index": 1, "status": "completed", "operational_category": "invalid_output",
             "exact_scope": False},
            {**base, "repeat_index": 2, "status": "provider_error", "operational_category": "infrastructure_missing",
             "exact_scope": None}]
    assert inf.task_values(rows, "m", "A", "exact_scope") == {"heldout_w_001_t01": 0.5}


def test_icc_margins_and_breakdowns():
    rows, meta = synthetic(world_sd=0.3)
    values = inf.task_values(rows, "m/strong", "A", "exact_scope")
    assert 0.1 < inf.icc(values) < 0.9
    assert inf.icc({"heldout_a_001_t01": 1.0, "heldout_a_001_t02": 0.0,
                    "heldout_b_001_t01": 1.0, "heldout_b_001_t02": 0.0}) < 0
    assert inf.planned_margin(20, 3, 0.3) == 0.1600 and inf.planned_margin(20, 3, 0.0) < 0.13
    by_family = inf.breakdown(rows, meta, "m/strong", "A", "exact_scope", "family_label", resamples=200)
    assert sorted(by_family) == ["F1", "F2", "F3", "F4", "F5"] and all(v["worlds"] == 4 for v in by_family.values())


def test_exact_versus_total_contrast_and_repetitions():
    rows, meta = synthetic()
    evt = inf.exact_versus_total(rows, "m/weak", "A", resamples=200)   # A8: task-weighted, with clustered intervals
    assert evt["total_correct"]["mean"] >= evt["exact_scope"]["mean"] and evt["right_total_wrong_scope"]["mean"] > 0
    cc = inf.contrast_consistency(rows, "m/weak", "A", resamples=200)
    assert cc["world_repeats"] == 60 and cc["contrast_pairs"] > 0 and cc["insensitive_pairs"]["mean"] > 0
    rv = inf.repetition_variability(rows, "m/weak", "A")
    assert rv["tasks_with_repeats"] == 60 and rv["tasks_with_disagreeing_repeats"] > 0


def test_full_report_and_cli_on_a_stored_legacy_batch(tmp_path):
    rows, meta = synthetic(worlds=6)
    report = inf.report(rows, meta, resamples=200)
    assert len(report["cells"]) == 6 and len(report["paired_comparisons"]) == 6 + 3
    assert all("p_holm" in c and c["p_holm"] >= c["p_sign_flip_worlds"] for c in report["paired_comparisons"])
    assert report["margins"]["assumed"]["half_width_at_p_0_5"] == inf.planned_margin(6, 3, 0.3)
    scores = ROOT / "results/helix-adr0005-calibration-approved/scores.jsonl"
    out = tmp_path / "report.json"
    done = subprocess.run([sys.executable, "-m", "revenuescope.analysis.inference", "--scores", str(scores), "--root",
                           str(ROOT), "--output", str(out), "--resamples", "200"], capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    legacy = json.loads(out.read_text())
    assert legacy["cells"] and all(c["exact_scope"]["worlds"] >= 1 for c in legacy["cells"].values())


def test_the_20_worlds_are_the_independent_units_not_tasks_or_repetitions():
    """Repetitions are averaged within a task; tasks are resampled with their world; tests use world means."""
    rows, _ = synthetic(world_sd=0.4)
    values = inf.task_values(rows, "m/strong", "A", "exact_scope")
    base = inf.clustered_mean(values, resamples=1000, seed=5)
    # ten times as many repetitions of the same outcomes: the same task means, the same interval
    more = inf.task_values([dict(r, repeat_index=r["repeat_index"] + 3 * k) for r in rows for k in range(10)],
                           "m/strong", "A", "exact_scope")
    assert inf.clustered_mean(more, resamples=1000, seed=5) == base
    # treating each task as its own world (ignoring clustering) would give a narrower interval
    flat = {f"heldout_x{i:02d}_001_t01": v for i, (_, v) in enumerate(sorted(values.items()))}
    naive = inf.clustered_mean(flat, resamples=1000, seed=5)
    assert naive["worlds"] == 60 and base["worlds"] == 20
    assert (naive["ci"][1] - naive["ci"][0]) < (base["ci"][1] - base["ci"][0])
    pair = inf.paired(rows, ("m/strong", "A"), ("m/weak", "A"), "exact_scope", resamples=500)
    assert pair["worlds"] == 20                     # the sign-flip test runs over 20 world-mean differences
