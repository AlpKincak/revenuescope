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
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from .reconcile import check_denominators, reconcile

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
    if not keys or den == 0:
        return {"mean": None, "ci": None, "worlds": len(keys), "undefined_resamples": None}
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
    return {"mean": round(num / den, 4), "ci": ci, "worlds": len(keys), "undefined_resamples": undefined}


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
    return {**result, "tasks": len(numerator)}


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
    return {"world_repeats": complete,
            "all_three_exact": world_ratio({w: tuple(v) for w, v in exact_by_world.items()}, **kw),
            "contrast_pairs": pairs,
            "insensitive_pairs": world_ratio({w: tuple(v) for w, v in pairs_by_world.items()}, **kw)}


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
            "world_icc": icc({t: sum(v) / len(v) for t, v in per.items() if v})}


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


def planned_margin(worlds: int, tasks_per_world: int, icc_value: float, p: float = 0.5, z: float = 1.96) -> float:
    """Half-width of a 95% interval for a rate with world clustering (design effect 1 + (m - 1) ICC)."""
    n = worlds * tasks_per_world
    deff = 1 + (tasks_per_world - 1) * icc_value
    return round(z * math.sqrt(p * (1 - p) / (n / deff)), 4)


# Attribution fields the report reads; tests/analysis/test_reporting_a8.py checks that attribution emits all of them.
RETRIEVAL_FIELDS = ("retrieval_calls", "invalid_calls", "over_budget_calls", "in_scope_retrieval",
                    "world_fraction_retrieved", "task_relevant_complete_at_call")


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
        if d["category"] == "infrastructure_missing" or (condition == "A" and d["retrieval"] is None):
            raise ValueError(f"Attribution row disagrees with the score row for {r['run_id']}")
        runs.append((r, d))
    return runs, excluded


def retrieval_efficiency(rows: list[dict], diagnostics: list[dict], model: str, **kw) -> dict:
    """Condition A retrieval efficiency (ANALYSIS.md section 3, corrected by ADR-0007 A8).

    * Denominator: the model's eligible Condition A runs (infrastructure-missing excluded, as in section 1).
    * Calls: ``mean_retrieval_calls`` are the calls charged against the budget (as the runtime counts them),
      ``mean_invalid_calls`` the charged calls that were unknown tools or malformed, and ``mean_over_budget_calls``
      the calls refused after the budget was spent (neither charged nor executed).
    * Means and rates: task-weighted (a task's value is the mean over its runs) with world-clustered intervals.
    * ``evidence_complete_rate``: the frozen grader's ``evidence_complete`` (primary, D11). The grader leaves it null
      for runs without a scorable submission; those runs are counted in ``evidence_complete_undefined_runs`` and
      left out, and ``evidence_complete_rate_undefined_as_incomplete`` is the sensitivity that counts them as 0.
    * ``task_relevant_complete_rate``: attribution's task-relevant completeness (supplementary diagnostic).
    * ``calls_per_exact_success``: charged retrieval calls per exact-scope success (the registered endpoint);
      ``calls_per_strict_success`` per strict success (exact scope, correct total and valid evidence)."""
    runs, excluded = attributed_runs(rows, diagnostics, model, "A")
    out: dict = {"runs": len(runs), "excluded_infrastructure_runs": excluded}
    if not runs:
        return out

    def by_task(get) -> dict[str, float]:
        return task_means((r["task_id"], get(r, d)) for r, d in runs)

    calls = by_task(lambda r, d: d["retrieval"]["retrieval_calls"])
    undefined = sum(r["evidence_complete"] is None for r, _ in runs)
    out.update(
        mean_retrieval_calls=clustered_mean(calls, **kw),
        mean_invalid_calls=clustered_mean(by_task(lambda r, d: d["retrieval"]["invalid_calls"]), **kw),
        mean_over_budget_calls=clustered_mean(by_task(lambda r, d: d["retrieval"]["over_budget_calls"]), **kw),
        mean_in_scope_retrieval=clustered_mean(by_task(lambda r, d: d["retrieval"]["in_scope_retrieval"]), **kw),
        mean_world_fraction=clustered_mean(by_task(lambda r, d: d["retrieval"]["world_fraction_retrieved"]), **kw),
        evidence_complete_rate=clustered_mean(by_task(
            lambda r, d: None if r["evidence_complete"] is None else float(r["evidence_complete"])), **kw),
        evidence_complete_undefined_runs=undefined,
        evidence_complete_rate_undefined_as_incomplete=clustered_mean(by_task(
            lambda r, d: float(r["evidence_complete"] is True)), **kw),
        task_relevant_complete_rate=clustered_mean(by_task(
            lambda r, d: float(d["retrieval"]["task_relevant_complete_at_call"] is not None)), **kw),
        calls_per_exact_success=task_weighted_ratio(calls, by_task(lambda r, d: outcome(r, "exact_scope")), **kw),
        calls_per_strict_success=task_weighted_ratio(calls, by_task(lambda r, d: outcome(r, "strict_success")), **kw),
    )
    return out


def failure_attribution(diagnostics: list[dict], model: str, condition: str) -> dict:
    """Counts per ADR-0006 category over every attributed run, infrastructure included (unchanged)."""
    return dict(sorted(Counter(d["category"] for d in diagnostics
                               if d["model_id"] == model and d["condition"] == condition).items()))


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


def report(rows: list[dict], meta: dict, diagnostics: list[dict] | None = None, *, resamples: int = 2000,
           seed: int = 0, planning_icc: float = 0.3, manifest: dict | None = None) -> dict:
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
            cell["failure_attribution"] = failure_attribution(diagnostics, model, condition)
            cell["failure_attribution_shares"] = failure_attribution_shares(rows, diagnostics, model, condition,
                                                                            resamples=resamples, seed=seed)
        out["cells"][f"{model}|{condition}"] = cell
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
    out["paired_comparisons"] = comparisons
    if diagnostics:
        out["retrieval_efficiency"] = {m: retrieval_efficiency(rows, diagnostics, m, resamples=resamples, seed=seed)
                                       for m in models if (m, "A") in cells}
    worlds = len({world_of(t) for t in meta}) or 1
    m = round(len(meta) / worlds) or 1
    observed = [c["repetitions"]["world_icc"] for c in out["cells"].values() if c["repetitions"]["world_icc"] is not None]
    out["margins"] = {
        "assumed": {"icc": planning_icc, "worlds": worlds, "tasks_per_world": m,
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
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--diagnostics", type=Path)
    parser.add_argument("--manifest", type=Path, help="matched-v1 batch manifest: reconcile every scheduled cell (A8)")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.scores.read_text().splitlines() if line.strip()]
    diagnostics = [json.loads(line) for line in args.diagnostics.read_text().splitlines() if line.strip()] \
        if args.diagnostics else None
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else None
    result = report(rows, task_meta(args.root), diagnostics, resamples=args.resamples, seed=args.seed, manifest=manifest)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
