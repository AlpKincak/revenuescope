"""ADR-0007 A8 reporting corrections: evidence-completeness definitions, one eligibility rule, the registered
calls-per-exact-success divisor, world-clustered intervals for section 3, and terminal-cell reconciliation.

Expected values are worked out by hand in the comments; none is derived from the code under test."""

import json
from pathlib import Path

import pytest

from revenuescope.analysis import inference as inf
from revenuescope.analysis.reconcile import check_denominators, reconcile
from revenuescope.diagnostics.attribution import retrieval_metrics
from revenuescope.diagnostics.worlds import World
from revenuescope.runner.inputs import load_visible_records
from revenuescope.runner.schedule import logical_run_id
from revenuescope.runner.tools import ToolEnvironment

ROOT = Path(__file__).resolve().parents[2]
INFRA = ("provider_error", "harness_error")


def score(task, rep=0, *, model="m", condition="A", status="completed", exact=True, total=None, strict=None,
          evidence=True, attempt=0, batch="b"):
    """A frozen-grader-shaped score row. The grader leaves evidence_complete null without a scorable submission."""
    infra = status in INFRA
    scored = status == "completed"
    return {"batch_id": batch, "run_id": logical_run_id(batch, task, model, condition, rep), "attempt_index": attempt,
            "model_id": model, "condition": condition, "task_id": task, "repeat_index": rep, "status": status,
            "operational_category": "infrastructure_missing" if infra else "model_attempt",
            "exact_scope": None if infra else exact and scored,
            "numerical_correct": None if infra else (exact if total is None else total) and scored,
            "strict_success": None if infra else (exact if strict is None else strict) and scored,
            "evidence_complete": evidence if scored else None,
            "expected_canonical_ids": [task], "included_canonical_ids": [task] if exact else ["other"]}


def diag(row, *, calls=10, complete_at=3, category=None, in_scope=1.0, fraction=0.1):
    """An attribution-shaped row for a score row."""
    infra = row["status"] in INFRA
    category = category or ("infrastructure_missing" if infra else "success" if row["strict_success"] else
                            "protocol_or_formatting")
    retrieval = None if row["condition"] != "A" else {
        "retrieval_calls": calls, "invalid_calls": 1, "over_budget_calls": 0, "in_scope_retrieval": in_scope, "world_fraction_retrieved": fraction,
        "task_relevant_complete_at_call": complete_at, "task_relevant_coverage": 1.0 if complete_at is not None else 0.5}
    return {"run_id": row["run_id"], "attempt_index": row["attempt_index"], "model_id": row["model_id"],
            "condition": row["condition"], "task_id": row["task_id"], "status": row["status"], "category": category,
            "retrieval": retrieval}


# ---- evidence completeness ---------------------------------------------------------------------------------------

def test_attribution_emits_every_field_the_report_reads_and_no_evidence_complete():
    """The contract whose absence caused the 0% rate: the report reads only fields attribution emits."""
    world_path = ROOT / "fixtures/atlas"
    env = ToolEnvironment(load_visible_records(world_path))
    env.call("search_crm", json.dumps({"query": "Atlas"}))
    env.call("get_record", json.dumps({"app": "crm", "record_id": "crm:opp_001"}))
    world = World.load(world_path)
    metrics = retrieval_metrics({"task_id": sorted(world.keys)[0], "tool_trace": env.trace}, world)
    assert set(inf.RETRIEVAL_FIELDS) <= set(metrics)
    assert "evidence_complete" not in metrics        # the grader's field lives in score rows, never in attribution


def test_the_two_evidence_definitions_are_kept_apart():
    rows = [score("heldout_w1_001_t01", evidence=True),                    # grader complete, task-relevant complete
            score("heldout_w2_001_t01", evidence=False),                   # task-relevant complete only
            score("heldout_w3_001_t01", evidence=False),                   # neither
            score("heldout_w4_001_t01", status="budget_exhausted")]        # no scorable submission: grader null
    diags = [diag(rows[0]), diag(rows[1]), diag(rows[2], complete_at=None), diag(rows[3])]
    eff = inf.retrieval_efficiency(rows, diags, "m", resamples=200)
    assert eff["runs"] == 4
    ev = eff["evidence_completeness"]          # S1: numerator, assessable denominator, missing, conservative
    assert (ev["eligible_runs"], ev["assessable_runs"], ev["not_assessable_runs"], ev["complete_runs"]) == (4, 3, 1, 1)
    assert ev["rate"]["mean"] == round(1 / 3, 4) and ev["rate"]["tasks"] == 3
    assert ev["conservative_rate"]["mean"] == 0.25                                      # 1 of 4
    assert "frozen grader" in ev["definition"] and "assessable" in ev["eligibility"]
    tr = eff["task_relevant_completeness"]
    assert (tr["complete_runs"], tr["rate"]["mean"]) == (3, 0.75) and "supplementary" in tr["definition"]


def test_complete_evidence_is_never_reported_as_zero():
    rows = [score(f"heldout_w{w}_001_t01", rep) for w in range(3) for rep in range(3)]
    eff = inf.retrieval_efficiency(rows, [diag(r) for r in rows], "m", resamples=200)
    assert eff["evidence_completeness"]["rate"]["mean"] == 1.0 == eff["task_relevant_completeness"]["rate"]["mean"]
    assert eff["evidence_completeness"]["rate"]["ci"] == [1.0, 1.0]


# ---- denominators ------------------------------------------------------------------------------------------------

def test_infrastructure_runs_leave_every_denominator_consistently():
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1, exact=False, evidence=False),
            score("heldout_w1_001_t01", 2, status="provider_error", attempt=1)]
    diags = [diag(r) for r in rows]
    eff = inf.retrieval_efficiency(rows, diags, "m", resamples=100)
    assert (eff["runs"], eff["excluded_infrastructure_runs"]) == (2, 1)
    assert eff["mean_retrieval_calls"]["mean"] == 10 and eff["evidence_completeness"]["rate"]["mean"] == 0.5
    assert (eff["mean_invalid_calls"]["mean"], eff["mean_over_budget_calls"]["mean"]) == (1.0, 0.0)
    rep = inf.report(rows, {}, diags, resamples=100)
    cell = rep["cells"]["m|A"]
    assert (cell["eligible_runs"], cell["excluded_infrastructure_runs"]) == (2, 1)
    assert cell["exact_scope"]["mean"] == 0.5 == cell["exact_versus_total"]["exact_scope"]["mean"]
    assert cell["failure_attribution"] == {"infrastructure_missing": 1, "protocol_or_formatting": 1, "success": 1}
    shares = cell["failure_attribution_shares"]
    assert shares["runs"] == 2 and shares["shares"]["success"]["mean"] == 0.5 and "infrastructure_missing" not in shares["shares"]


def test_a_missing_or_duplicate_attribution_row_stops_the_report():
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1)]
    with pytest.raises(ValueError, match="No attribution row"):
        inf.retrieval_efficiency(rows, [diag(rows[0])], "m", resamples=10)
    with pytest.raises(ValueError, match="Duplicate attribution row"):
        inf.retrieval_efficiency(rows, [diag(rows[0]), diag(rows[0]), diag(rows[1])], "m", resamples=10)
    with pytest.raises(ValueError, match="disagrees"):
        inf.retrieval_efficiency(rows, [diag(rows[0]), diag(rows[1], category="infrastructure_missing")], "m",
                                 resamples=10)


def test_calls_per_exact_success_uses_the_registered_divisor():
    # task 1: calls 10, 20; exact T, F; strict F, F.  task 2: calls 30, 30; exact T, T; strict T, F.
    # task means: calls 15, 30 -> 22.5; exact 0.5, 1 -> 0.75; strict 0, 0.5 -> 0.25
    # calls per exact success 22.5 / 0.75 = 30 (= 90 calls / 3 exact); per strict success 22.5 / 0.25 = 90 (= 90 / 1)
    rows = [score("heldout_w1_001_t01", 0, exact=True, strict=False), score("heldout_w1_001_t01", 1, exact=False),
            score("heldout_w2_001_t01", 0, exact=True, strict=True), score("heldout_w2_001_t01", 1, exact=True, strict=False)]
    calls = [10, 20, 30, 30]
    diags = [diag(r, calls=c) for r, c in zip(rows, calls)]
    eff = inf.retrieval_efficiency(rows, diags, "m", resamples=200)
    assert eff["calls_per_exact_success"]["mean"] == 30.0
    assert eff["calls_per_strict_success"]["mean"] == 90.0
    assert eff["calls_per_exact_success"]["tasks"] == 2


def test_ratios_are_task_weighted_and_equal_the_pooled_ratio_under_balance():
    # imbalanced: task 1 one run (calls 10, exact), task 2 three runs (calls 50 each, one exact)
    # task-weighted: mean calls (10 + 50) / 2 = 30; mean exact (1 + 1/3) / 2 = 2/3 -> 45.0 (pooled would be 160 / 2 = 80)
    rows = [score("heldout_w1_001_t01", 0)] + [score("heldout_w2_001_t01", r, exact=(r == 0)) for r in range(3)]
    diags = [diag(rows[0], calls=10)] + [diag(r, calls=50) for r in rows[1:]]
    assert inf.retrieval_efficiency(rows, diags, "m", resamples=100)["calls_per_exact_success"]["mean"] == 45.0
    balanced = inf.task_weighted_ratio({"heldout_a_001_t01": 15.0, "heldout_b_001_t01": 30.0},
                                       {"heldout_a_001_t01": 0.5, "heldout_b_001_t01": 1.0}, resamples=100)
    assert balanced["mean"] == round((15 + 30) / (0.5 + 1.0), 4)


def test_world_ratio_draws_the_same_worlds_as_clustered_mean():
    values = {f"heldout_w{w:02d}_001_t{t:02d}": ((w * 7 + t * 3) % 10) / 10 for w in range(12) for t in range(1, 4)}
    per_world = {}
    for task, v in sorted(values.items()):
        n, d = per_world.get(inf.world_of(task), (0.0, 0))
        per_world[inf.world_of(task)] = (n + v, d + 1)
    a = inf.clustered_mean(values, resamples=500, seed=9)
    b = inf.world_ratio(per_world, resamples=500, seed=9)
    assert (a["mean"], a["ci"], a["worlds"]) == (b["mean"], b["ci"], b["worlds"]) and b["undefined_resamples"] == 0


def test_undefined_bootstrap_resamples_are_counted_not_hidden():
    result = inf.world_ratio({"a": (5.0, 0.0), "b": (5.0, 1.0)}, resamples=400, seed=1)
    assert result["mean"] == 10.0 and 0 < result["undefined_resamples"] < 400     # draws of only "a" have no value
    assert inf.world_ratio({"a": (5.0, 0.0)}, resamples=10)["mean"] is None


# ---- section 3 intervals -----------------------------------------------------------------------------------------

def test_exact_versus_total_is_task_weighted_like_the_primary_estimate():
    # task 1: two exact runs; task 2: one wrong run with the right total. run-weighted exact 2/3, task-weighted 0.5
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1),
            score("heldout_w2_001_t01", 0, exact=False, total=True)]
    evt = inf.exact_versus_total(rows, "m", "A", resamples=100)
    assert evt["runs"] == 3 and evt["exact_scope"]["mean"] == 0.5 and evt["total_correct"]["mean"] == 1.0
    assert evt["right_total_wrong_scope"]["mean"] == 0.5
    assert evt["exact_scope"] == inf.clustered_mean(inf.task_values(rows, "m", "A", "exact_scope"), resamples=100)


def test_contrast_consistency_keeps_the_registered_pooled_shares_and_adds_intervals():
    from tests.analysis.test_inference import synthetic
    rows, _ = synthetic(worlds=10, seed=3)
    cc = inf.contrast_consistency(rows, "m/weak", "A", resamples=300)
    # the registered pooled shares, recomputed independently
    groups = {}
    for r in rows:
        if r["model_id"] == "m/weak" and r["condition"] == "A":
            groups.setdefault((inf.world_of(r["task_id"]), r["repeat_index"]), []).append(r)
    complete = [g for g in groups.values() if len(g) == 3]
    exact = sum(all(r["exact_scope"] for r in g) for g in complete) / len(complete)
    assert cc["world_repeats"] == len(complete) and cc["all_three_exact"]["mean"] == round(exact, 4)
    assert cc["all_three_exact"]["worlds"] == 10
    lo, hi = cc["insensitive_pairs"]["ci"]
    assert lo <= cc["insensitive_pairs"]["mean"] <= hi


def test_repetition_variability_gains_intervals_and_keeps_its_counts():
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1, exact=False),
            score("heldout_w2_001_t01", 0), score("heldout_w2_001_t01", 1)]
    rv = inf.repetition_variability(rows, "m", "A", resamples=100)
    assert (rv["tasks_with_repeats"], rv["tasks_with_disagreeing_repeats"]) == (2, 1)
    assert rv["disagreeing_repeats_share"]["mean"] == 0.5
    assert rv["mean_within_task_variance"] == 0.25 == rv["within_task_variance"]["mean"]   # (0.5 + 0) / 2


# ---- reconciliation ----------------------------------------------------------------------------------------------

def manifest(cells, purpose="evaluation", batch="b"):
    return {"mode": "matched-v1", "batch_id": batch, "purpose": purpose, "excluded_from_results": purpose != "evaluation",
            "planned_cells": [{"task_id": t, "model_id": "m", "condition": "A", "repeat_index": r} for t, r in cells]}


def test_every_scheduled_cell_gets_one_explicit_outcome():
    plan = manifest([("heldout_w1_001_t01", r) for r in range(4)])
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1, status="provider_error", attempt=1),
            score("heldout_w1_001_t01", 2, status="harness_error")]
    rec = reconcile(plan, rows)
    assert rec["outcomes"] == {"model_outcome": 1, "infrastructure_after_reattempt": 1,
                               "infrastructure_not_reattempted": 1, "unrecorded": 1}
    assert rec["final"] is False and rec["evaluation_results"] is True
    assert {c["outcome"] for c in rec["excluded_or_pending"]} == {"infrastructure_after_reattempt",
                                                                  "infrastructure_not_reattempted", "unrecorded"}
    done = reconcile(plan, [score("heldout_w1_001_t01", r, status="invalid_output" if r else "completed",
                                  exact=False) for r in range(4)])
    assert done["final"] and done["outcomes"]["model_outcome"] == 4
    assert reconcile(manifest([("heldout_w1_001_t01", 0)], purpose="calibration"),
                     [score("heldout_w1_001_t01")])["evaluation_results"] is False


@pytest.mark.parametrize("bad, message", [
    ([score("heldout_w1_001_t01"), score("heldout_w1_001_t01", status="provider_error")], "Two score rows"),
    ([score("heldout_w9_001_t01")], "not a planned cell"),
    ([score("heldout_w1_001_t01", batch="other")], "belongs to batch"),
    ([score("heldout_w1_001_t01", attempt=2)], "one re-attempt at most"),
    ([{**score("heldout_w1_001_t01"), "run_id": "forged"}], "logical run ID"),
    ([{**score("heldout_w1_001_t01"), "operational_category": "infrastructure_missing"}], "disagrees"),
])
def test_reconciliation_refuses_inconsistent_score_rows(bad, message):
    with pytest.raises(ValueError, match=message):
        reconcile(manifest([("heldout_w1_001_t01", 0)]), bad)


def test_report_denominators_agree_with_reconciliation():
    plan = manifest([("heldout_w1_001_t01", r) for r in range(3)])
    rows = [score("heldout_w1_001_t01", 0), score("heldout_w1_001_t01", 1, exact=False),
            score("heldout_w1_001_t01", 2, status="provider_error", attempt=1)]
    rep = inf.report(rows, {}, [diag(r) for r in rows], resamples=50, manifest=plan)
    assert rep["reconciliation"]["by_model_condition"]["m|A"]["model_outcome"] == rep["cells"]["m|A"]["eligible_runs"] == 2
    forged = json.loads(json.dumps(rep))
    forged["cells"]["m|A"]["eligible_runs"] = 3
    with pytest.raises(ValueError, match="reconciliation has 2"):
        check_denominators(rep["reconciliation"], forged)
    assert "not reconciled" in inf.report(rows, {}, resamples=10)["reconciliation"]["status"]


# ---- S2-S4 transparency (A8 review decisions) --------------------------------------------------------------------

def test_zero_success_ratios_are_undefined_never_zero():
    rows = [score(f"heldout_w{w}_001_t01", exact=False, evidence=False) for w in range(3)]
    eff = inf.retrieval_efficiency(rows, [diag(r) for r in rows], "m", resamples=100)
    for key in ("calls_per_exact_success", "calls_per_strict_success"):
        r = eff[key]
        assert r["mean"] is None and r["ci"] is None and r["status"] == "undefined: the denominator is zero"
        assert (r["numerator_task_mean"], r["denominator_task_mean"], r["defined_resamples"]) == (10.0, 0.0, 0)
        assert "mean over tasks" in r["estimand"]


def test_undefined_resamples_and_totals_are_reported_with_the_ratio():
    # one success, in world 0 of 4: some resamples draw no success and have no value
    rows = [score(f"heldout_w{w}_001_t01", exact=(w == 0)) for w in range(4)]
    r = inf.retrieval_efficiency(rows, [diag(x) for x in rows], "m", resamples=300)["calls_per_exact_success"]
    assert r["mean"] == 40.0 and r["status"] == "ok"                       # 4 x 10 calls / 1 success
    assert r["undefined_resamples"] > 0 and r["undefined_resamples"] + r["defined_resamples"] == r["resamples"] == 300
    assert (r["numerator_total"], r["denominator_total"]) == (40.0, 1.0)


def test_pooled_consistency_shares_carry_their_estimand_denominator_and_clustering():
    from tests.analysis.test_inference import synthetic
    rows, _ = synthetic(worlds=6, seed=5)
    cc = inf.contrast_consistency(rows, "m/strong", "A", resamples=100)
    for key, unit in (("all_three_exact", "complete world-repetitions"), ("insensitive_pairs", "eligible objective pairs")):
        block = cc[key]
        assert block["denominator"].startswith(unit) and "pooled" in block["estimand"] and "worlds" in block["clustering"]
    assert cc["all_three_exact"]["denominator_total"] == cc["world_repeats"] == 18
    assert cc["insensitive_pairs"]["denominator_total"] == cc["contrast_pairs"]


def test_icc_is_descriptive_with_its_estimator_and_degenerate_cases():
    ok = inf.icc_detail({"heldout_a_001_t01": 1.0, "heldout_a_001_t02": 0.8, "heldout_b_001_t01": 0.0,
                         "heldout_b_001_t02": 0.2})
    assert ok["status"] == "ok" and ok["value"] > 0.5 and "ICC(1)" in ok["estimator"] and "ci" not in ok
    assert inf.icc_detail({"heldout_a_001_t01": 1.0, "heldout_a_001_t02": 0.0})["status"].startswith(
        "undefined: fewer than two worlds")
    assert inf.icc_detail({"heldout_a_001_t01": 1.0, "heldout_b_001_t01": 0.0})["status"].startswith(
        "undefined: no world has more than one task")
    flat = inf.icc_detail({f"heldout_{w}_001_t0{t}": 0.5 for w in "ab" for t in (1, 2)})
    assert flat["value"] is None and flat["status"].startswith("undefined: degenerate variance")
    negative = inf.icc_detail({"heldout_a_001_t01": 1.0, "heldout_a_001_t02": 0.0,
                               "heldout_b_001_t01": 1.0, "heldout_b_001_t02": 0.0})
    assert negative["status"] == "ok" and negative["value"] < 0                 # reported as computed


# ---- ambiguous malformed tool calls: the A8.7 sensitivity analysis ------------------------------------------------

def audit_for(rows_by_attempt, ambiguous_first=(), ambiguous_retry=(), batch="b", manifest_sha="0" * 64):
    """A grader-input audit for the given attempts; the highest attempt of each run is graded."""
    terminal = {}
    for r in rows_by_attempt:
        terminal[r["run_id"]] = max(terminal.get(r["run_id"], -1), r["attempt_index"])
    return {"batch_id": batch, "source_manifest_sha256": manifest_sha, "excluded_from_results": False,
            "rows": [{"run_id": r["run_id"], "attempt_index": r["attempt_index"], "status": r["status"],
                      "graded": terminal[r["run_id"]] == r["attempt_index"]} for r in rows_by_attempt],
            "ambiguous_first_attempts": sorted(ambiguous_first), "ambiguous_reattempts": sorted(ambiguous_retry)}


def test_ambiguous_first_attempts_count_as_failures_in_the_sensitivity_whatever_the_retry():
    x0 = score("heldout_w1_001_t01", status="provider_error")                       # ambiguous, retry succeeds
    x1 = score("heldout_w1_001_t01", attempt=1)
    y0 = score("heldout_w2_001_t01", status="provider_error")                       # ambiguous, retry fails too
    y1 = score("heldout_w2_001_t01", status="provider_error", attempt=1)
    z0 = score("heldout_w3_001_t01", status="harness_error")                        # confirmed infrastructure
    z1 = score("heldout_w3_001_t01", attempt=1)
    w0 = score("heldout_w4_001_t01", exact=False)
    terminal = [x1, y1, z1, w0]
    audit = audit_for([x0, x1, y0, y1, z0, z1, w0], ambiguous_first=[x0["run_id"], y0["run_id"]])
    rep = inf.report(terminal, {}, resamples=100, input_audit=audit)
    assert rep["cells"]["m|A"]["exact_scope"]["mean"] == round(2 / 3, 4)            # primary: y excluded, x and z exact
    amb = rep["ambiguous_tool_calls"]
    assert amb["ambiguous_first_attempts"] == 2 and amb["ambiguous_reattempts"] == 0
    assert amb["by_model_condition"]["m|A"] == {"re-attempt infrastructure": 1, "re-attempt model outcome": 1}
    sens = amb["sensitivity"]["cells"]["m|A"]
    assert sens["exact_scope"]["mean"] == 0.25 and sens["exact_scope"]["tasks"] == 4    # x, y failures; z exact; w wrong


def test_no_ambiguous_case_leaves_the_sensitivity_identical_and_a_missing_terminal_row_stops_it():
    rows = [score("heldout_w1_001_t01")]
    rep = inf.report(rows, {}, resamples=20, input_audit=audit_for(rows))
    assert rep["ambiguous_tool_calls"]["sensitivity"].startswith("identical")
    with pytest.raises(ValueError, match="no terminal score row"):
        inf.ambiguous_tool_calls(rows, {**audit_for(rows), "ambiguous_first_attempts": ["gone"]}, rep, resamples=10)
    assert "not assessed" in inf.report(rows, {}, resamples=10)["ambiguous_tool_calls"]["status"]


def test_a_conclusion_that_depends_on_ambiguous_cases_is_flagged():
    # 16 worlds: A exact everywhere, but every A cell's first attempt was ambiguous; B wrong everywhere.
    rows, attempts, ambiguous = [], [], []
    for w in range(16):
        task = f"heldout_w{w:02d}_001_t01"
        first, retry = score(task, status="provider_error"), score(task, attempt=1)
        b = score(task, condition="B", exact=False)
        rows += [retry, b]
        attempts += [first, retry, b]
        ambiguous.append(first["run_id"])
    rep = inf.report(rows, {}, resamples=200, input_audit=audit_for(attempts, ambiguous_first=ambiguous))
    primary = rep["paired_comparisons"][0]
    assert primary["mean_difference"] == 1.0 and primary["p_holm"] < 0.05
    changed = rep["ambiguous_tool_calls"]["sensitivity"]["conclusions_changed"]
    assert len(changed) == 1 and changed[0]["sensitivity"]["mean_difference"] == 0.0


def test_the_audit_must_match_the_score_rows():
    rows = [score("heldout_w1_001_t01"), score("heldout_w2_001_t01")]
    with pytest.raises(ValueError, match="disagree"):
        inf.report(rows, {}, resamples=10, input_audit=audit_for(rows[:1]))


# ---- evaluation labelling (A8.10, U3) ----------------------------------------------------------------------------

FREEZE = json.loads((ROOT / "datasets/v0.2/freeze.json").read_text())


def evaluation_manifest(cells, **changes):
    from revenuescope.runner.tool_client import TOOL_CALL_POLICY
    from revenuescope.runner.tools import ACCOUNTING_POLICY_ID
    data = {**manifest(cells), "split": "heldout", "dataset": "v0.2", "dataset_hash": FREEZE["confidential_dataset_hash"],
            "dataset_protocol": {"sha256": FREEZE["protocol_sha256"]}, "tool_call_policy": TOOL_CALL_POLICY,
            "accounting_policy": ACCOUNTING_POLICY_ID, "profiles": {"m": {"sha256": "f" * 64}}, "model_ids": ["m"]}
    return {**data, **changes}


def graded(row):
    from revenuescope.grading.scorer import GRADER_VERSION, POLICY
    return {**row, "grader_version": GRADER_VERSION, "policy_id": POLICY["id"]}


def evaluate(plan, rows, attempts=None, sha="a" * 64, **kw):
    audit = audit_for(attempts or rows, manifest_sha=sha, **kw)
    return inf.report(rows, {}, resamples=20, manifest=plan, input_audit=audit, evaluation=True, manifest_sha256=sha)


def test_a_complete_authoritative_evaluation_batch_is_labelled_evaluation_results():
    plan = evaluation_manifest([("heldout_w1_001_t01", 0), ("heldout_w2_001_t01", 0)])
    rows = [graded(score("heldout_w1_001_t01")), graded(score("heldout_w2_001_t01", exact=False))]
    assert evaluate(plan, rows)["label"] == "v0.2 evaluation results"
    assert inf.report(rows, {}, resamples=10)["label"].startswith("not evaluation results")


def test_an_incomplete_grid_or_an_outstanding_reattempt_is_not_evaluation_results():
    plan = evaluation_manifest([("heldout_w1_001_t01", 0), ("heldout_w2_001_t01", 0)])
    with pytest.raises(ValueError, match="incomplete: 0 infrastructure cells await their re-attempt and 1 cells"):
        evaluate(plan, [graded(score("heldout_w1_001_t01"))])          # a spending interruption left one cell
    pending = [graded(score("heldout_w1_001_t01")), graded(score("heldout_w2_001_t01", status="provider_error"))]
    with pytest.raises(ValueError, match="1 infrastructure cells await their re-attempt"):
        evaluate(plan, pending)
    retried = [graded(score("heldout_w1_001_t01")),
               graded(score("heldout_w2_001_t01", status="provider_error", attempt=1))]
    first = graded(score("heldout_w2_001_t01", status="provider_error"))
    assert evaluate(plan, retried, attempts=[retried[0], first, retried[1]])["label"] == "v0.2 evaluation results"


@pytest.mark.parametrize("changes, message", [
    ({"purpose": "calibration", "excluded_from_results": True, "split": "pilot"}, "not evaluation"),
    ({"dataset_hash": "0" * 64}, "dataset hash"),
    ({"dataset_protocol": {"sha256": "0" * 64}}, "dataset protocol"),
    ({"tool_call_policy": None}, "tool-call policy"),                           # a pre-A8 manifest
    ({"profiles": {}}, "profiles"),
])
def test_incompatible_manifests_are_refused(changes, message):
    plan = evaluation_manifest([("heldout_w1_001_t01", 0)], **changes)
    with pytest.raises(ValueError, match=message):
        evaluate(plan, [graded(score("heldout_w1_001_t01"))])


def test_calibration_contamination_and_incompatible_artifacts_are_refused():
    plan = evaluation_manifest([("heldout_w1_001_t01", 0), ("pilot_w9_001_t01", 0)])
    rows = [graded(score("heldout_w1_001_t01")), graded(score("pilot_w9_001_t01"))]
    with pytest.raises(ValueError, match="non-evaluation tasks.*calibration contamination"):
        evaluate(plan, rows)
    clean = evaluation_manifest([("heldout_w1_001_t01", 0)])
    with pytest.raises(ValueError, match="frozen grader"):
        evaluate(clean, [{**graded(score("heldout_w1_001_t01")), "grader_version": "other"}])
    row = graded(score("heldout_w1_001_t01"))
    with pytest.raises(ValueError, match="prepared from another manifest"):
        inf.report([row], {}, resamples=10, manifest=clean, input_audit=audit_for([row], manifest_sha="b" * 64),
                   evaluation=True, manifest_sha256="a" * 64)
    with pytest.raises(ValueError, match="need the batch manifest and the grader input audit"):
        inf.report([row], {}, resamples=10, manifest=clean, evaluation=True, manifest_sha256="a" * 64)
    with pytest.raises(ValueError, match="not a planned cell"):
        evaluate(clean, [row, graded(score("heldout_w7_001_t01"))])     # an unknown cell


def test_planning_margins_count_the_analysed_worlds_not_every_split_under_the_root():
    """R0: task metadata spans every split of a mixed root; the planning margin must use the analysed worlds."""
    rows = [score(f"heldout_w{w}_001_t0{t}") for w in range(4) for t in (1, 2, 3)]
    meta = {f"{split}_x{w}_001_t0{t}": {} for split in ("dev", "pilot") for w in range(5) for t in (1, 2, 3)}
    margins = inf.report(rows, meta, resamples=10)["margins"]["assumed"]
    assert (margins["worlds"], margins["tasks_per_world"]) == (4, 3)
    assert margins["half_width_at_p_0_5"] == inf.planned_margin(4, 3, 0.3)
