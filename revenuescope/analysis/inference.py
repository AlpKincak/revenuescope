"""Inferential analysis for matched A/B/C batches (v0.2 analysis protocol, docs/v02/ANALYSIS.md).

Input: frozen-grader score rows (terminal attempts), the dataset root (for families and difficulty) and optionally
attribution rows (``revenuescope.diagnostics.attribution``). Output: one JSON report. No model, no network.

Units and conventions:
* the **world** is the unit of resampling: tasks of a world share records and are correlated;
* a task's value is the mean over its repetitions; model-invalid outcomes count as failures and infrastructure-missing
  cells are excluded (they are retried once under ADR-0006 D10, never selectively);
* uncertainty: percentile intervals from a world-clustered bootstrap (deterministic seed); paired comparisons use
  per-task differences on the same tasks, a world-clustered bootstrap and an exact or Monte Carlo sign-flip test over
  worlds.

    python -m revenuescope.analysis.inference --scores scores.jsonl --root datasets/v0.2 [--diagnostics d.jsonl] \\
        [--manifest raw/manifest.json]

ADR-0007 A8 (2026-12-19) corrected the derived reporting: one eligibility rule for every estimate, task-weighted
secondary estimates with world-clustered intervals, the frozen grader's evidence completeness as the primary
evidence metric, the registered calls-per-exact-success divisor, and terminal-cell reconciliation against the
batch manifest. The primary analysis (section 2) is unchanged.
"""

import argparse
import hashlib
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .reconcile import check_audit, check_denominators, reconcile

INFRASTRUCTURE = {"infrastructure_missing", "provider_error", "harness_error", "missing", "timeout_infrastructure"}
METRICS = ("exact_scope", "numerical_correct", "strict_success")


def world_of(task_id: str) -> str:
    return task_id.rsplit("_t", 1)[0]


def eligible(row: dict) -> bool:
    """The registered eligibility rule (ANALYSIS.md section 1): infrastructure-missing cells are excluded, every other
    cell counts. Every estimate in this module uses this one rule (ADR-0007 A8)."""
    return not (row.get("operational_category") in INFRASTRUCTURE or row.get("status") in INFRASTRUCTURE)


def outcome(row: dict, metric: str) -> float | None:
    if not eligible(row):
        return None
    value = row.get(metric)
    return 1.0 if value is True else 0.0 if value in (False, None) else float(value)


def task_values(rows: list[dict], model: str, condition: str, metric: str) -> dict[str, float]:
    per: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["model_id"] == model and r["condition"] == condition:
            v = outcome(r, metric)
            if v is not None:
                per[r["task_id"]].append(v)
    return {t: sum(v) / len(v) for t, v in per.items() if v}


def task_means(pairs) -> dict[str, float]:
    """Task value = the mean over its runs, from (task_id, value) pairs; pairs whose value is None are left out."""
    per: dict[str, list[float]] = defaultdict(list)
    for task, value in pairs:
        if value is not None:
            per[task].append(float(value))
    return {t: sum(v) / len(v) for t, v in per.items()}


def _by_world(values: dict[str, float]) -> dict[str, list[float]]:
    worlds: dict[str, list[float]] = defaultdict(list)
    for t, v in sorted(values.items()):
        worlds[world_of(t)].append(v)
    return worlds


def clustered_mean(values: dict[str, float], *, resamples: int = 2000, seed: int = 0, level: float = 0.95) -> dict:
    """Task-weighted mean with a world-clustered percentile bootstrap interval."""
    worlds = _by_world(values)
    if not worlds:
        return {"mean": None, "ci": None, "worlds": 0, "tasks": 0}
    keys = sorted(worlds)
    total = sum(sum(v) for v in worlds.values()) / sum(len(v) for v in worlds.values())
    rng = random.Random(seed)
    stats = []
    for _ in range(resamples):
        sample = [worlds[rng.choice(keys)] for _ in keys]
        stats.append(sum(sum(v) for v in sample) / sum(len(v) for v in sample))
    stats.sort()
    lo, hi = stats[int((1 - level) / 2 * resamples)], stats[min(resamples - 1, int((1 + level) / 2 * resamples))]
    return {"mean": round(total, 4), "ci": [round(lo, 4), round(hi, 4)], "worlds": len(keys),
            "tasks": sum(len(v) for v in worlds.values())}


def world_ratio(per_world: dict[str, tuple[float, float]], *, resamples: int = 2000, seed: int = 0,
                level: float = 0.95) -> dict:
    """A ratio of sums over worlds with a world-clustered percentile bootstrap (ADR-0007 A8).

    ``per_world`` maps each contributing world to (numerator, denominator). Worlds are drawn exactly as in
    ``clustered_mean`` (same seed, same order), so a mean expressed as (sum of task values, task count) gives the same
    estimate and interval. A resample whose denominator is zero has no value: it is counted in
    ``undefined_resamples`` and the interval is taken over the others."""
    keys = sorted(per_world)
    num, den = sum(per_world[k][0] for k in keys), sum(per_world[k][1] for k in keys)
    totals = {"numerator_total": round(num, 4), "denominator_total": round(den, 4), "resamples": resamples}
    if not keys or den == 0:
        return {"mean": None, "ci": None, "worlds": len(keys), "undefined_resamples": None, "defined_resamples": 0,
                **totals, "status": "undefined: no units" if not keys else "undefined: the denominator is zero",
                "bootstrap": "not run: the point estimate is undefined", "interval_conditional": None}
    rng = random.Random(seed)
    stats, undefined = [], 0
    for _ in range(resamples):
        sample = [per_world[rng.choice(keys)] for _ in keys]
        d = sum(x[1] for x in sample)
        if d == 0:
            undefined += 1
        else:
            stats.append(sum(x[0] for x in sample) / d)
    stats.sort()
    ci = None
    if stats:
        ci = [round(stats[int((1 - level) / 2 * len(stats))], 4),
              round(stats[min(len(stats) - 1, int((1 + level) / 2 * len(stats)))], 4)]
    return {"mean": round(num / den, 4), "ci": ci, "worlds": len(keys), "undefined_resamples": undefined,
            "defined_resamples": len(stats), **totals,
            "status": "ok" if stats else "undefined interval: every resample had a zero denominator",
            "bootstrap": "run", "interval_conditional": undefined > 0,
            "interval_note": (f"conditional on the {len(stats)} of {resamples} resamples with a non-zero denominator"
                              if undefined else "unconditional: every resample had a non-zero denominator")}


def task_weighted_ratio(numerator: dict[str, float], denominator: dict[str, float], **kw) -> dict:
    """mean over tasks of the numerator / mean over tasks of the denominator, on the same tasks (task values are
    means over repetitions), with a world-clustered interval. With equal repetitions per task this equals the pooled
    ratio of run totals."""
    if set(numerator) != set(denominator):
        raise ValueError("A task-weighted ratio needs the numerator and denominator on the same tasks")
    per_world: dict[str, list[float]] = defaultdict(lambda: [0.0, 0.0])
    for t in sorted(numerator):
        per_world[world_of(t)][0] += numerator[t]
        per_world[world_of(t)][1] += denominator[t]
    result = world_ratio({w: (v[0], v[1]) for w, v in per_world.items()}, **kw)
    n = len(numerator)
    return {**result, "tasks": n,
            "numerator_task_mean": round(sum(numerator.values()) / n, 4) if n else None,
            "denominator_task_mean": round(sum(denominator.values()) / n, 4) if n else None,
            "estimand": "mean over tasks of the numerator / mean over tasks of the denominator (same eligible runs, "
                        "same tasks; task value = mean over its runs); world-clustered percentile bootstrap"}


def sign_flip_p(world_diffs: list[float], *, seed: int = 0, draws: int = 20000) -> float:
    """Two-sided sign-flip test of mean world difference = 0 (exact up to 16 worlds, else Monte Carlo)."""
    observed = abs(sum(world_diffs))
    n = len(world_diffs)
    if n == 0:
        return 1.0
    if n <= 16:
        hits = sum(abs(sum(s * d for s, d in zip(signs, world_diffs))) >= observed - 1e-12
                   for signs in itertools.product((1, -1), repeat=n))
        return hits / 2 ** n
    rng = random.Random(seed)
    hits = sum(abs(sum((1 if rng.random() < 0.5 else -1) * d for d in world_diffs)) >= observed - 1e-12
               for _ in range(draws))
    return (hits + 1) / (draws + 1)


def paired(rows: list[dict], a: tuple[str, str], b: tuple[str, str], metric: str, *, resamples: int = 2000,
           seed: int = 0) -> dict:
    """a minus b on the tasks both have (same tasks, same repetitions protocol)."""
    va, vb = task_values(rows, *a, metric), task_values(rows, *b, metric)
    common = sorted(set(va) & set(vb))
    diffs = {t: va[t] - vb[t] for t in common}
    summary = clustered_mean(diffs, resamples=resamples, seed=seed)
    worlds = _by_world(diffs)
    world_means = [sum(v) / len(v) for _, v in sorted(worlds.items())]
    return {"a": list(a), "b": list(b), "metric": metric, "mean_difference": summary["mean"], "ci": summary["ci"],
            "p_sign_flip_worlds": round(sign_flip_p(world_means, seed=seed), 4), "worlds": summary["worlds"],
            "tasks": summary["tasks"], "a_better_tasks": sum(d > 0 for d in diffs.values()),
            "b_better_tasks": sum(d < 0 for d in diffs.values())}


def holm(pvalues: list[float]) -> list[float]:
    """Holm step-down adjusted p-values (family-wise error control within one family of comparisons)."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted, running = [0.0] * len(pvalues), 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (len(pvalues) - rank) * pvalues[i]))
        adjusted[i] = round(running, 4)
    return adjusted


def breakdown(rows: list[dict], meta: dict, model: str, condition: str, metric: str, by: str, **kw) -> dict:
    values = task_values(rows, model, condition, metric)
    strata: dict[str, dict[str, float]] = defaultdict(dict)
    for t, v in values.items():
        strata[str(meta.get(t, {}).get(by, "unknown"))][t] = v
    return {s: clustered_mean(vals, **kw) for s, vals in sorted(strata.items())}


def exact_versus_total(rows: list[dict], model: str, condition: str, **kw) -> dict:
    """Exact records against the monetary total: task-weighted rates with world-clustered intervals (ANALYSIS.md
    section 3; A8 aligned the weighting with sections 1-2, so the exact-scope rate here is the primary estimate)."""
    valid = [r for r in rows if r["model_id"] == model and r["condition"] == condition and eligible(r)]
    trap = task_means((r["task_id"], float(bool(outcome(r, "numerical_correct")) and not outcome(r, "exact_scope")))
                      for r in valid)
    return {"runs": len(valid),
            "exact_scope": clustered_mean(task_values(rows, model, condition, "exact_scope"), **kw),
            "total_correct": clustered_mean(task_values(rows, model, condition, "numerical_correct"), **kw),
            "right_total_wrong_scope": clustered_mean(trap, **kw)}


def contrast_consistency(rows: list[dict], model: str, condition: str, **kw) -> dict:
    """Per world and repetition: all three objectives exact; and insensitivity (identical predicted sets for objectives
    whose correct sets differ). The point estimates are the registered pooled shares over complete world-repetitions
    and over eligible objective pairs; A8 adds world-clustered intervals by resampling worlds."""
    groups: dict[tuple, dict] = defaultdict(dict)
    for r in rows:
        if r["model_id"] == model and r["condition"] == condition and outcome(r, "exact_scope") is not None:
            groups[(world_of(r["task_id"]), r["repeat_index"])][r["task_id"]] = r
    exact_by_world: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    pairs_by_world: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for (world, _), g in sorted(groups.items()):
        if len(g) != 3:
            continue
        exact_by_world[world][0] += all(outcome(r, "exact_scope") for r in g.values())
        exact_by_world[world][1] += 1
        world_pairs = pairs_by_world[world]     # a complete world-repetition makes its world a contributing unit
        for x, y in itertools.combinations(sorted(g), 2):
            gx, gy = g[x].get("expected_canonical_ids"), g[y].get("expected_canonical_ids")
            px, py = g[x].get("included_canonical_ids"), g[y].get("included_canonical_ids")
            if gx is None or gy is None or sorted(gx) == sorted(gy) or px is None or py is None:
                continue
            world_pairs[1] += 1
            world_pairs[0] += sorted(px) == sorted(py)
    complete = sum(v[1] for v in exact_by_world.values())
    pairs = sum(v[1] for v in pairs_by_world.values())
    clustering = "worlds resampled with replacement; the pooled ratio of sums recomputed (percentile interval)"
    return {"world_repeats": complete,
            "all_three_exact": {
                **world_ratio({w: tuple(v) for w, v in exact_by_world.items()}, **kw),
                "estimand": "pooled share of complete world-repetitions (all three objectives of a world in one "
                            "repetition, all eligible) in which all three are exact",
                "denominator": "complete world-repetitions", "clustering": clustering},
            "contrast_pairs": pairs,
            "insensitive_pairs": {
                **world_ratio({w: tuple(v) for w, v in pairs_by_world.items()}, **kw),
                "estimand": "pooled share of objective pairs whose correct sets differ, within complete "
                            "world-repetitions, for which the two predicted sets are identical",
                "denominator": "eligible objective pairs (correct sets differ, both predictions present)",
                "clustering": clustering}}


def repetition_variability(rows: list[dict], model: str, condition: str, metric: str = "exact_scope", **kw) -> dict:
    per: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["model_id"] == model and r["condition"] == condition:
            v = outcome(r, metric)
            if v is not None:
                per[r["task_id"]].append(v)
    multi = {t: v for t, v in per.items() if len(v) > 1}
    disagree = {t: float(len(set(v)) > 1) for t, v in multi.items()}
    within = {t: sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1) for t, v in multi.items()}
    return {"tasks_with_repeats": len(multi), "tasks_with_disagreeing_repeats": int(sum(disagree.values())),
            "mean_within_task_variance": round(sum(within.values()) / len(within), 4) if within else None,
            "disagreeing_repeats_share": clustered_mean(disagree, **kw),
            "within_task_variance": clustered_mean(within, **kw),
            "world_icc": icc({t: sum(v) / len(v) for t, v in per.items() if v}),
            "world_icc_detail": icc_detail({t: sum(v) / len(v) for t, v in per.items() if v})}


def icc(values: dict[str, float]) -> float | None:
    """One-way ANOVA intraclass correlation of task values within worlds (unequal group sizes)."""
    worlds = [v for v in _by_world(values).values() if v]
    k, n = len(worlds), sum(len(v) for v in worlds)
    if k < 2 or n <= k:
        return None
    grand = sum(sum(v) for v in worlds) / n
    ssb = sum(len(v) * (sum(v) / len(v) - grand) ** 2 for v in worlds)
    ssw = sum(sum((x - sum(v) / len(v)) ** 2 for x in v) for v in worlds)
    msb, msw = ssb / (k - 1), ssw / (n - k)
    n0 = (n - sum(len(v) ** 2 for v in worlds) / n) / (k - 1)
    denominator = msb + (n0 - 1) * msw
    return round((msb - msw) / denominator, 4) if denominator > 0 else None


ICC_ESTIMATOR = ("one-way random-effects ANOVA ICC(1) of task values (repetition means) within worlds, unequal "
                 "world sizes (n0 adjustment); descriptive, no interval (A8 S4); can be negative")


def icc_detail(values: dict[str, float]) -> dict:
    """The ICC with its estimator and the reason when it is undefined (descriptive only)."""
    worlds = [v for v in _by_world(values).values() if v]
    k, n = len(worlds), sum(len(v) for v in worlds)
    value = icc(values)
    if k < 2:
        status = "undefined: fewer than two worlds"
    elif n <= k:
        status = "undefined: no world has more than one task"
    elif value is None:
        status = "undefined: degenerate variance (non-positive denominator, e.g. all task values equal)"
    else:
        status = "ok"
    return {"value": value, "estimator": ICC_ESTIMATOR, "worlds": k, "tasks": n, "status": status}


def planned_margin(worlds: int, tasks_per_world: int, icc_value: float, p: float = 0.5, z: float = 1.96) -> float:
    """Half-width of a 95% interval for a rate with world clustering (design effect 1 + (m - 1) ICC)."""
    n = worlds * tasks_per_world
    deff = 1 + (tasks_per_world - 1) * icc_value
    return round(z * math.sqrt(p * (1 - p) / (n / deff)), 4)


# Attribution fields the report reads; tests/analysis/test_reporting_a8.py checks that attribution emits all of them.
RETRIEVAL_FIELDS = ("retrieval_calls", "invalid_calls", "over_budget_calls", "in_scope_retrieval",
                    "world_fraction_retrieved", "task_relevant_complete_at_call")
REQUIRED_RETRIEVAL = RETRIEVAL_FIELDS[:5]      # never null for an eligible A run (task_relevant_complete may be null)


def attributed_runs(rows: list[dict], diagnostics: list[dict], model: str, condition: str) -> tuple[list, int]:
    """The eligible score rows of one model and condition, each joined to its attribution row by run and attempt.

    Eligibility comes from the score rows (the registered rule), never from the diagnostics. Every eligible run
    must have exactly one attribution row, so a missing or duplicated diagnostic stops the report instead of
    silently shrinking a denominator. Returns the joined runs and the number of infrastructure exclusions."""
    index: dict[tuple, dict] = {}
    for d in diagnostics:
        if d["model_id"] == model and d["condition"] == condition:
            key = (d["run_id"], d["attempt_index"])
            if key in index:
                raise ValueError(f"Duplicate attribution row for {key}")
            index[key] = d
    runs, excluded = [], 0
    for r in rows:
        if r["model_id"] != model or r["condition"] != condition:
            continue
        if not eligible(r):
            excluded += 1
            continue
        d = index.get((r["run_id"], r["attempt_index"]))
        if d is None:
            raise ValueError(f"No attribution row for eligible run {r['run_id']} (attempt {r['attempt_index']})")
        if d["category"] == "infrastructure_missing" or (condition == "A" and d["retrieval"] is None) or any(
                d.get(k) != r.get(k) for k in ("task_id", "model_id", "condition", "status")):
            raise ValueError(f"Attribution row disagrees with the score row for {r['run_id']}")
        if condition == "A":
            missing = [k for k in REQUIRED_RETRIEVAL if type(d["retrieval"].get(k)) not in (int, float)]
            if missing:          # M1: a missing accounting value would give numerator and denominator other runs
                raise ValueError(f"Attribution row for {r['run_id']} lacks required accounting values {missing}")
        runs.append((r, d))
    unmatched = set(index) - {(r["run_id"], r["attempt_index"]) for r, _ in runs} - {
        (r["run_id"], r["attempt_index"]) for r in rows if r["model_id"] == model and r["condition"] == condition}
    if unmatched:
        raise ValueError(f"{len(unmatched)} attribution rows match no score row of {model}|{condition}")
    return runs, excluded


def retrieval_efficiency(rows: list[dict], diagnostics: list[dict], model: str, **kw) -> dict:
    """Condition A retrieval efficiency (ANALYSIS.md section 3, corrected by ADR-0007 A8).

    * Denominator: the model's eligible Condition A runs (infrastructure-missing excluded, as in section 1).
    * Calls: ``mean_retrieval_calls`` are the calls charged against the budget (as the runtime counts them),
      ``mean_invalid_calls`` the charged calls that were unknown tools or malformed, and ``mean_over_budget_calls``
      the calls refused after the budget was spent (neither charged nor executed).
    * Means and rates: task-weighted (a task's value is the mean over its runs) with world-clustered intervals.
    * ``evidence_completeness``: the frozen grader's ``evidence_complete`` (primary, D11): numerator, assessable
      denominator, not-assessable count, the rate over assessable runs and the conservative rate that counts
      not-assessable runs as incomplete (A8 S1).
    * ``task_relevant_completeness``: attribution's task-relevant completeness (supplementary diagnostic).
    * ``calls_per_exact_success``: charged retrieval calls per exact-scope success (the registered endpoint);
      ``calls_per_strict_success`` per strict success (exact scope, correct total and valid evidence)."""
    runs, excluded = attributed_runs(rows, diagnostics, model, "A")
    out: dict = {"runs": len(runs), "excluded_infrastructure_runs": excluded}
    if not runs:
        return out

    def by_task(get) -> dict[str, float]:
        return task_means((r["task_id"], get(r, d)) for r, d in runs)

    calls = by_task(lambda r, d: d["retrieval"]["retrieval_calls"])
    assessable = sum(r["evidence_complete"] is not None for r, _ in runs)
    out["evidence_completeness"] = {
        "definition": "the frozen grader's evidence_complete: an annotated sufficient evidence set was retrieved "
                      "(primary, D11 and A8.1)",
        "eligibility": "eligible Condition A runs (infrastructure-missing excluded); assessable = the grader "
                       "defines the field (a scorable submission); not assessable runs are counted, not dropped",
        "eligible_runs": len(runs), "assessable_runs": assessable, "not_assessable_runs": len(runs) - assessable,
        "complete_runs": sum(r["evidence_complete"] is True for r, _ in runs),
        "rate": clustered_mean(by_task(
            lambda r, d: None if r["evidence_complete"] is None else float(r["evidence_complete"])), **kw),
        "conservative_rate": clustered_mean(by_task(lambda r, d: float(r["evidence_complete"] is True)), **kw),
        "conservative_rule": "not assessable runs counted as incomplete",
    }
    out["task_relevant_completeness"] = {
        "definition": "attribution's task-relevant completeness: a sufficient set without its look-alike records was "
                      "retrieved (supplementary diagnostic, never the evidence-complete rate)",
        "eligible_runs": len(runs),
        "complete_runs": sum(d["retrieval"]["task_relevant_complete_at_call"] is not None for _, d in runs),
        "rate": clustered_mean(by_task(
            lambda r, d: float(d["retrieval"]["task_relevant_complete_at_call"] is not None)), **kw),
    }
    out.update(
        mean_retrieval_calls=clustered_mean(calls, **kw),
        mean_invalid_calls=clustered_mean(by_task(lambda r, d: d["retrieval"]["invalid_calls"]), **kw),
        mean_over_budget_calls=clustered_mean(by_task(lambda r, d: d["retrieval"]["over_budget_calls"]), **kw),
        mean_in_scope_retrieval=clustered_mean(by_task(lambda r, d: d["retrieval"]["in_scope_retrieval"]), **kw),
        mean_world_fraction=clustered_mean(by_task(lambda r, d: d["retrieval"]["world_fraction_retrieved"]), **kw),
        calls_per_exact_success=task_weighted_ratio(calls, by_task(lambda r, d: outcome(r, "exact_scope")), **kw),
        calls_per_strict_success=task_weighted_ratio(calls, by_task(lambda r, d: outcome(r, "strict_success")), **kw),
    )
    return out


def failure_attribution(diagnostics: list[dict], model: str, condition: str, rows: list[dict] | None = None) -> dict:
    """Counts per ADR-0006 category, infrastructure included. With ``rows``, only diagnostics joined to a score row
    of this input are counted (M1)."""
    keys = None if rows is None else {(r["run_id"], r["attempt_index"]) for r in rows
                                      if r["model_id"] == model and r["condition"] == condition}
    return dict(sorted(Counter(d["category"] for d in diagnostics
                               if d["model_id"] == model and d["condition"] == condition
                               and (keys is None or (d["run_id"], d["attempt_index"]) in keys)).items()))


def failure_attribution_shares(rows: list[dict], diagnostics: list[dict], model: str, condition: str, **kw) -> dict:
    """Task-weighted share of eligible runs in each observed category, with world-clustered intervals (A8)."""
    runs, excluded = attributed_runs(rows, diagnostics, model, condition)
    categories = sorted({d["category"] for _, d in runs})
    return {"runs": len(runs), "excluded_infrastructure_runs": excluded,
            "shares": {c: clustered_mean(task_means((r["task_id"], float(d["category"] == c)) for r, d in runs), **kw)
                       for c in categories}}


def task_meta(root: Path) -> dict:
    """task_id -> family (public), family_label (v0.2), difficulty, world."""
    root = Path(root)
    labels = {}
    if (root / "index.json").is_file():
        labels = {e["environment_id"]: e["family_label"] for e in json.loads((root / "index.json").read_text())["environments"]}
    meta = {}
    for split in ("dev", "pilot", "heldout"):
        base = root / "data" / split
        for env in sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
            for path in sorted((env / "visible" / "tasks").glob("*.json")):
                t = json.loads(path.read_text())
                meta[t["task_id"]] = {"family": t["family"], "family_label": labels.get(env.name, t["family"]),
                                      "difficulty": t["difficulty"], "world": env.name}
    return meta


def paired_comparisons(rows: list[dict], *, resamples: int = 2000, seed: int = 0) -> list[dict]:
    """The registered comparison families (section 2) with Holm adjustment within each family."""
    cells = sorted({(r["model_id"], r["condition"]) for r in rows})
    models = sorted({m for m, _ in cells})
    comparisons = []
    for model in models:
        family = [paired(rows, (model, a), (model, b), "exact_scope", resamples=resamples, seed=seed)
                  for a, b in (("A", "B"), ("A", "C"), ("B", "C")) if (model, a) in cells and (model, b) in cells]
        comparisons += [{**c, "family": f"conditions within {model}"} for c in family]
    for condition in sorted({c for _, c in cells}):
        present = [m for m in models if (m, condition) in cells]
        family = [paired(rows, (x, condition), (y, condition), "exact_scope", resamples=resamples, seed=seed)
                  for x, y in itertools.combinations(present, 2)]
        comparisons += [{**c, "family": f"models within {condition}"} for c in family]
    for name in sorted({c["family"] for c in comparisons}):
        members = [c for c in comparisons if c["family"] == name]
        for c, adjusted in zip(members, holm([c["p_sign_flip_worlds"] for c in members])):
            c["p_holm"] = adjusted
    return comparisons


AMBIGUOUS_AS_FAILURE = "ambiguous_first_attempt_as_model_failure"


def ambiguous_tool_calls(rows: list[dict], audit: dict, primary: dict, *, resamples: int = 2000, seed: int = 0,
                         alpha: float = 0.05) -> dict:
    """ADR-0007 A8.7 (P4): count ambiguous malformed-tool-call attempts, and re-estimate the primary analysis with
    every cell whose *first* attempt was ambiguous counted as a terminal model failure, whatever its re-attempt
    produced. The primary analysis keeps them as infrastructure (one re-attempt, then excluded)."""
    first = set(audit.get("ambiguous_first_attempts", []))
    by_run = {r["run_id"]: r for r in rows}
    missing = sorted(first - set(by_run))
    if missing:
        raise ValueError(f"{len(missing)} cells with an ambiguous first attempt have no terminal score row")
    counts: dict[str, Counter] = defaultdict(Counter)
    routes = audit.get("routes") or {}
    for run_id in first:
        r = by_run[run_id]
        terminal = ("no re-attempt yet" if r["attempt_index"] == 0 else
                    "re-attempt infrastructure" if not eligible(r) else
                    "re-attempt model outcome, exact" if r.get("exact_scope") is True else
                    "re-attempt model outcome, not exact")
        route = routes.get(run_id)
        counts[f"{r['model_id']}|{r['condition']}" + (f"|{route}" if route else "")][terminal] += 1
    out = {"policy": "docs/v02/A8_REVIEW.md section 3 (A8.7)",
           "ambiguous_first_attempts": len(first),
           "ambiguous_reattempts": len(audit.get("ambiguous_reattempts", [])),
           "note": "the sensitivity concerns ambiguous first attempts only; an ambiguous re-attempt after a confirmed "
                   "infrastructure first attempt stays excluded in both analyses",
           "by_model_condition": {k: dict(sorted(v.items())) for k, v in sorted(counts.items())}}
    if not first:
        out["sensitivity"] = "identical to the primary analysis: no ambiguous first attempt"
        return out
    flipped = [{**r, "status": AMBIGUOUS_AS_FAILURE, "operational_category": "model_attempt", "exact_scope": False,
                "numerical_correct": False, "strict_success": False} if r["run_id"] in first else r for r in rows]
    cells = sorted({(r["model_id"], r["condition"]) for r in flipped})
    out["sensitivity"] = {
        "rule": "cells whose first attempt was ambiguous count as model failures (exact scope, total and strict "
                "all false); their re-attempt outcomes are disregarded",
        "cells": {f"{m}|{c}": {metric: clustered_mean(task_values(flipped, m, c, metric), resamples=resamples, seed=seed)
                               for metric in METRICS} for m, c in cells},
        "paired_comparisons": paired_comparisons(flipped, resamples=resamples, seed=seed),
    }

    def verdict(c):
        return (c["p_holm"] < alpha, (c["mean_difference"] or 0) > 0, (c["mean_difference"] or 0) < 0)
    base = {(tuple(c["a"]), tuple(c["b"])): c for c in primary["paired_comparisons"]}
    out["sensitivity"]["conclusions_changed"] = [
        {"a": c["a"], "b": c["b"], "primary": {k: base[(tuple(c["a"]), tuple(c["b"]))][k] for k in
                                                ("mean_difference", "p_holm")},
         "sensitivity": {k: c[k] for k in ("mean_difference", "p_holm")}}
        for c in out["sensitivity"]["paired_comparisons"]
        if (tuple(c["a"]), tuple(c["b"])) in base and verdict(c) != verdict(base[(tuple(c["a"]), tuple(c["b"]))])]
    return out


def report(rows: list[dict], meta: dict, diagnostics: list[dict] | None = None, *, resamples: int = 2000,
           seed: int = 0, planning_icc: float = 0.3, manifest: dict | None = None, input_audit: dict | None = None,
           ambiguity: dict | None = None) -> dict:
    """The full report. It is never labelled evaluation results here: only ``official.official_report``, after
    verifying the approved plan, the artifact lineage and re-executing the frozen grader, sets that label (A9).
    ``ambiguity`` is the verified ambiguity record from the official path; ``input_audit`` an unverified one."""
    cells = sorted({(r["model_id"], r["condition"]) for r in rows})
    models = sorted({m for m, _ in cells})
    out: dict = {"protocol": "docs/v02/ANALYSIS.md", "resamples": resamples, "seed": seed, "cells": {}}
    for model, condition in cells:
        cell = {}
        for metric in METRICS:
            cell[metric] = clustered_mean(task_values(rows, model, condition, metric), resamples=resamples, seed=seed)
        cell["by_family"] = breakdown(rows, meta, model, condition, "exact_scope", "family_label",
                                      resamples=resamples, seed=seed)
        cell["by_difficulty"] = breakdown(rows, meta, model, condition, "exact_scope", "difficulty",
                                          resamples=resamples, seed=seed)
        cell["eligible_runs"] = sum(1 for r in rows if r["model_id"] == model and r["condition"] == condition
                                    and eligible(r))
        cell["excluded_infrastructure_runs"] = sum(1 for r in rows if r["model_id"] == model
                                                   and r["condition"] == condition and not eligible(r))
        cell["exact_versus_total"] = exact_versus_total(rows, model, condition, resamples=resamples, seed=seed)
        cell["contrast_consistency"] = contrast_consistency(rows, model, condition, resamples=resamples, seed=seed)
        cell["repetitions"] = repetition_variability(rows, model, condition, resamples=resamples, seed=seed)
        if diagnostics:
            cell["failure_attribution"] = failure_attribution(diagnostics, model, condition, rows)
            cell["failure_attribution_shares"] = failure_attribution_shares(rows, diagnostics, model, condition,
                                                                            resamples=resamples, seed=seed)
        out["cells"][f"{model}|{condition}"] = cell
    out["paired_comparisons"] = paired_comparisons(rows, resamples=resamples, seed=seed)
    if diagnostics:
        out["retrieval_efficiency"] = {m: retrieval_efficiency(rows, diagnostics, m, resamples=resamples, seed=seed)
                                       for m in models if (m, "A") in cells}
    # planning basis: the worlds and tasks in the analysed rows, not every split under the dataset root (A8; R0)
    tasks = {r["task_id"] for r in rows}
    worlds = len({world_of(t) for t in tasks}) or 1
    m = round(len(tasks) / worlds) or 1
    observed = [c["repetitions"]["world_icc"] for c in out["cells"].values() if c["repetitions"]["world_icc"] is not None]
    out["margins"] = {
        "assumed": {"icc": planning_icc, "worlds": worlds, "tasks_per_world": m, "basis": "tasks in the score rows",
                    "half_width_at_p_0_5": planned_margin(worlds, m, planning_icc)},
        "observed": {"icc_by_cell": {k: c["repetitions"]["world_icc"] for k, c in out["cells"].items()},
                     "median_icc": sorted(observed)[len(observed) // 2] if observed else None},
    }
    if observed:
        out["margins"]["observed"]["half_width_at_p_0_5"] = planned_margin(worlds, m, max(0.0, out["margins"]["observed"]["median_icc"]))
    if manifest is not None:
        out["reconciliation"] = reconcile(manifest, rows)
        check_denominators(out["reconciliation"], out)
    else:
        out["reconciliation"] = {"status": "not reconciled: no matched manifest supplied (--manifest)"}
    if ambiguity is not None:
        out["ambiguous_tool_calls"] = ambiguous_tool_calls(rows, ambiguity, out, resamples=resamples, seed=seed)
    elif input_audit is not None:
        check_audit(input_audit, rows)
        out["ambiguous_tool_calls"] = {**ambiguous_tool_calls(rows, input_audit, out, resamples=resamples, seed=seed),
                                       "source": "unverified grader input audit"}
    else:
        out["ambiguous_tool_calls"] = {"status": "not assessed: no ambiguity record supplied"}
    if not diagnostics:
        out["retrieval_efficiency"] = {"status": "not computed: no diagnostics supplied"}
    out["label"] = "not evaluation results (official verification not run: python -m revenuescope.analysis.official)"
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--diagnostics", type=Path)
    parser.add_argument("--manifest", type=Path, help="matched-v1 batch manifest: reconcile every scheduled cell (A8)")
    parser.add_argument("--input-audit", type=Path, help="the grader input audit (input-audit.json): attempt "
                        "provenance for the ambiguous-tool-call sensitivity analysis (A8.7)")

    parser.add_argument("--output", type=Path)
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.scores.read_text().splitlines() if line.strip()]
    diagnostics = [json.loads(line) for line in args.diagnostics.read_text().splitlines() if line.strip()] \
        if args.diagnostics else None
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else None
    audit = json.loads(args.input_audit.read_text(encoding="utf-8")) if args.input_audit else None
    try:
        result = report(rows, task_meta(args.root), diagnostics, resamples=args.resamples, seed=args.seed,
                        manifest=manifest, input_audit=audit)
    except ValueError as exc:
        parser.exit(2, f"Report refused: {exc}\n")
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
