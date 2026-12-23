"""Interval coverage of the section 3 estimators on synthetic batches (no model output, no data files).

Revised for ADR-0007 A9 after the independent review of A8:
* population values are exact or numerical, not Monte Carlo draws: the exact-scope rate is 0.5 by symmetry, the
  calls mean accounts for the floor at one call, and the all-three share is integrated numerically;
* the registered 2,000 resamples are used;
* a rare-success stress scenario is added (world success 0.005 or 0.095; 12 calls on success, 35 on failure);
* every coverage figure carries its Monte Carlo standard error and a 95% Wilson interval.

Intervals are compared at the 4-decimal precision the report prints; that rounding is far below the Monte Carlo
error. Coverage is evidence about these synthetic processes only: 20 IID worlds, three exchangeable tasks, three
conditionally independent repetitions, no family strata, persistent task effects, paired conditions or informative
missingness. It does not calibrate held-out coverage. See docs/v02/STATISTICAL_REVIEW_SUPPLEMENT.md.

    python docs/v02/a8_coverage.py            # several minutes
"""

import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from revenuescope.analysis import inference as inf  # noqa: E402

WORLDS, TASKS, REPS = 20, 3, 3


def phi(x):
    return math.exp(-x * x / 2) / math.sqrt(2 * math.pi)


def cdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


class Balanced:
    name = "balanced (world success 0.5 +/- N(0, 0.2), clipped)"
    p, world_sd, calls_mean, calls_world_sd, calls_run_sd = 0.5, 0.2, 20.0, 4.0, 5.0

    def world(self, rng):
        return min(1, max(0, self.p + rng.gauss(0, self.world_sd))), rng.gauss(0, self.calls_world_sd)

    def run(self, rng, world):
        q, effect = world
        ok = rng.random() < q
        return ok, max(1.0, rng.gauss(self.calls_mean + effect, self.calls_run_sd))

    def truth(self):
        sd = math.sqrt(self.calls_world_sd ** 2 + self.calls_run_sd ** 2)
        z = (1 - self.calls_mean) / sd
        calls = self.calls_mean + (1 - self.calls_mean) * cdf(z) + sd * phi(z)        # E[max(1, X)]
        lo, hi, n = -8.0, 8.0, 8000                                                     # E[clip(q)^3], Simpson's rule
        h = (hi - lo) / n
        total = 0.0
        for i in range(n + 1):
            x = lo + i * h
            q = min(1.0, max(0.0, self.p + self.world_sd * x))
            total += (1 if i in (0, n) else 4 if i % 2 else 2) * q ** 3 * phi(x)
        return {"exact-scope rate": self.p, "calls per exact success": calls / self.p,
                "all-three-exact share": total * h / 3}


class RareSuccess:
    name = "rare success (world success 0.005 or 0.095; 12 calls on success, 35 on failure)"

    def world(self, rng):
        return (0.005 if rng.random() < 0.5 else 0.095), None

    def run(self, rng, world):
        ok = rng.random() < world[0]
        return ok, 12.0 if ok else 35.0

    def truth(self):
        p = (0.005 + 0.095) / 2
        return {"exact-scope rate": p, "calls per exact success": (12 * p + 35 * (1 - p)) / p,
                "all-three-exact share": (0.005 ** 3 + 0.095 ** 3) / 2}


def batch(rng, scenario):
    rows, diags = [], []
    for w in range(WORLDS):
        world = scenario.world(rng)
        for t in range(1, TASKS + 1):
            task = f"heldout_w{w:02d}_001_t{t:02d}"
            for rep in range(REPS):
                ok, calls = scenario.run(rng, world)
                run = f"{task}/{rep}"
                rows.append({"run_id": run, "attempt_index": 0, "model_id": "m", "condition": "A", "task_id": task,
                             "repeat_index": rep, "status": "completed", "operational_category": "model_attempt",
                             "exact_scope": ok, "numerical_correct": ok, "strict_success": ok, "evidence_complete": ok,
                             "expected_canonical_ids": [task], "included_canonical_ids": [task] if ok else ["x"]})
                diags.append({"run_id": run, "attempt_index": 0, "model_id": "m", "condition": "A", "task_id": task,
                              "status": "completed", "category": "success" if ok else "retrieval",
                              "retrieval": {"retrieval_calls": calls, "invalid_calls": 0, "over_budget_calls": 0,
                                            "in_scope_retrieval": 1.0, "world_fraction_retrieved": 0.1,
                                            "task_relevant_complete_at_call": 1}})
    return rows, diags


def wilson(hits, n, z=1.96):
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centre - half, centre + half


def study(scenario, sims, resamples, seed):
    truth = scenario.truth()
    rng = random.Random(seed)
    hits = dict.fromkeys(truth, 0)
    defined = dict.fromkeys(truth, 0)
    degenerate = 0
    for _ in range(sims):
        rows, diags = batch(rng, scenario)
        eff = inf.retrieval_efficiency(rows, diags, "m", resamples=resamples)
        cc = inf.contrast_consistency(rows, "m", "A", resamples=resamples)
        estimates = {"exact-scope rate": inf.clustered_mean(inf.task_values(rows, "m", "A", "exact_scope"),
                                                            resamples=resamples),
                     "calls per exact success": eff["calls_per_exact_success"],
                     "all-three-exact share": cc["all_three_exact"]}
        degenerate += cc["all_three_exact"]["ci"] == [0.0, 0.0]
        for name, est in estimates.items():
            if est["ci"] is not None:
                defined[name] += 1
                hits[name] += est["ci"][0] <= round(truth[name], 4) <= est["ci"][1]
    print(f"\n{scenario.name}: {sims} batches, {resamples} resamples")
    print("| Estimator | Population value | Batches with an interval | Coverage (nominal 0.95) | MC SE | 95% Wilson |")
    print("|---|---:|---:|---:|---:|---|")
    for name in truth:
        n = defined[name]
        p = hits[name] / n if n else float("nan")
        lo, hi = wilson(hits[name], n) if n else (float("nan"), float("nan"))
        print(f"| {name} | {truth[name]:.6f} | {n} | {p:.3f} | {math.sqrt(p * (1 - p) / n):.4f} | {lo:.3f}-{hi:.3f} |")
    print(f"all-three intervals that are exactly [0, 0]: {degenerate} of {sims}")


def main(sims: int = 1000, rare_sims: int = 600, resamples: int = 2000) -> None:
    study(Balanced(), sims, resamples, seed=11)
    study(RareSuccess(), rare_sims, resamples, seed=12)


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:]))
