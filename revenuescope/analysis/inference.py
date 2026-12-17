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

    python -m revenuescope.analysis.inference --scores scores.jsonl --root datasets/v0.2 [--diagnostics d.jsonl]
"""

import argparse
import itertools
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

INFRASTRUCTURE = {"infrastructure_missing", "provider_error", "harness_error", "missing", "timeout_infrastructure"}
METRICS = ("exact_scope", "numerical_correct", "strict_success")


def world_of(task_id: str) -> str:
    return task_id.rsplit("_t", 1)[0]


def outcome(row: dict, metric: str) -> float | None:
    if row.get("operational_category") in INFRASTRUCTURE or row.get("status") in INFRASTRUCTURE:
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


def exact_versus_total(rows: list[dict], model: str, condition: str) -> dict:
    valid = [r for r in rows if r["model_id"] == model and r["condition"] == condition
             and outcome(r, "exact_scope") is not None]
    n = len(valid)
    exact = sum(outcome(r, "exact_scope") for r in valid)
    total = sum(outcome(r, "numerical_correct") for r in valid)
    right_total_wrong_scope = sum(1 for r in valid if outcome(r, "numerical_correct") and not outcome(r, "exact_scope"))
    return {"runs": n, "exact_scope_rate": round(exact / n, 4) if n else None,
            "total_correct_rate": round(total / n, 4) if n else None,
            "right_total_wrong_scope_rate": round(right_total_wrong_scope / n, 4) if n else None}


def contrast_consistency(rows: list[dict], model: str, condition: str) -> dict:
    """Per world and repetition: all three objectives exact; and insensitivity (identical predicted sets for objectives
    whose correct sets differ)."""
    groups: dict[tuple, dict] = defaultdict(dict)
    for r in rows:
        if r["model_id"] == model and r["condition"] == condition and outcome(r, "exact_scope") is not None:
            groups[(world_of(r["task_id"]), r["repeat_index"])][r["task_id"]] = r
    complete = [g for g in groups.values() if len(g) == 3]
    all_exact = sum(all(outcome(r, "exact_scope") for r in g.values()) for g in complete)
    pairs = insensitive = 0
    for g in complete:
        for x, y in itertools.combinations(sorted(g), 2):
            gx, gy = g[x].get("expected_canonical_ids"), g[y].get("expected_canonical_ids")
            px, py = g[x].get("included_canonical_ids"), g[y].get("included_canonical_ids")
            if gx is None or gy is None or sorted(gx) == sorted(gy) or px is None or py is None:
                continue
            pairs += 1
            insensitive += sorted(px) == sorted(py)
    return {"world_repeats": len(complete), "all_three_exact_rate": round(all_exact / len(complete), 4) if complete else None,
            "contrast_pairs": pairs, "insensitive_pair_rate": round(insensitive / pairs, 4) if pairs else None}


def repetition_variability(rows: list[dict], model: str, condition: str, metric: str = "exact_scope") -> dict:
    per: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["model_id"] == model and r["condition"] == condition:
            v = outcome(r, metric)
            if v is not None:
                per[r["task_id"]].append(v)
    multi = {t: v for t, v in per.items() if len(v) > 1}
    disagree = sum(1 for v in multi.values() if len(set(v)) > 1)
    within = [sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1) for v in multi.values()]
    return {"tasks_with_repeats": len(multi), "tasks_with_disagreeing_repeats": disagree,
            "mean_within_task_variance": round(sum(within) / len(within), 4) if within else None,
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


def retrieval_efficiency(diagnostics: list[dict], model: str) -> dict:
    a = [d for d in diagnostics if d["model_id"] == model and d["condition"] == "A" and d.get("retrieval")]
    if not a:
        return {"runs": 0}

    def avg(key):
        values = [d["retrieval"][key] for d in a if d["retrieval"].get(key) is not None]
        return round(sum(values) / len(values), 4) if values else None
    successes = sum(1 for d in a if d.get("category") == "success")
    calls = sum(d["retrieval"].get("retrieval_calls") or 0 for d in a)
    return {"runs": len(a), "mean_retrieval_calls": avg("retrieval_calls"),
            "mean_in_scope_retrieval": avg("in_scope_retrieval"), "mean_world_fraction": avg("world_fraction_retrieved"),
            "evidence_complete_rate": round(sum(1 for d in a if d["retrieval"].get("evidence_complete")) / len(a), 4),
            "calls_per_success": round(calls / successes, 2) if successes else None}


def failure_attribution(diagnostics: list[dict], model: str, condition: str) -> dict:
    return dict(sorted(Counter(d["category"] for d in diagnostics
                               if d["model_id"] == model and d["condition"] == condition).items()))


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
           seed: int = 0, planning_icc: float = 0.3) -> dict:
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
        cell["exact_versus_total"] = exact_versus_total(rows, model, condition)
        cell["contrast_consistency"] = contrast_consistency(rows, model, condition)
        cell["repetitions"] = repetition_variability(rows, model, condition)
        if diagnostics:
            cell["failure_attribution"] = failure_attribution(diagnostics, model, condition)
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
        out["retrieval_efficiency"] = {m: retrieval_efficiency(diagnostics, m) for m in models}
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
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--diagnostics", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--resamples", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in args.scores.read_text().splitlines() if line.strip()]
    diagnostics = [json.loads(line) for line in args.diagnostics.read_text().splitlines() if line.strip()] \
        if args.diagnostics else None
    result = report(rows, task_meta(args.root), diagnostics, resamples=args.resamples, seed=args.seed)
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
