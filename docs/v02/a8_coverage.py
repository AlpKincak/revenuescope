"""ADR-0007 A8: interval coverage of the section 3 estimators on synthetic batches (no model output, no data files).

Each synthetic batch has 20 worlds x 3 tasks x 3 repetitions. A world draws a random effect on the exact-scope
probability and on the number of retrieval calls, so tasks of a world are correlated, as in the real design. The
script reports how often the 95% world-clustered percentile interval contains the population value for:
* the exact-scope rate (the section 2 estimator, as a reference);
* calls per exact success (A8.3/A8.4: ratio of task-weighted means);
* the all-three-objectives-exact share (A8.4: the registered pooled share with a world bootstrap).

    python docs/v02/a8_coverage.py            # a few seconds
"""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from revenuescope.analysis import inference as inf  # noqa: E402

WORLDS, TASKS, REPS, P, CALLS, WORLD_SD, CALLS_SD = 20, 3, 3, 0.5, 20.0, 0.2, 4.0


def batch(rng: random.Random) -> tuple[list[dict], list[dict]]:
    rows, diags = [], []
    for w in range(WORLDS):
        effect, calls_effect = rng.gauss(0, WORLD_SD), rng.gauss(0, CALLS_SD)
        for t in range(1, TASKS + 1):
            task = f"heldout_w{w:02d}_001_t{t:02d}"
            for rep in range(REPS):
                ok = rng.random() < min(1, max(0, P + effect))
                run = f"{task}/{rep}"
                rows.append({"run_id": run, "attempt_index": 0, "model_id": "m", "condition": "A", "task_id": task,
                             "repeat_index": rep, "status": "completed", "operational_category": "model_attempt",
                             "exact_scope": ok, "numerical_correct": ok, "strict_success": ok, "evidence_complete": ok,
                             "expected_canonical_ids": [task], "included_canonical_ids": [task] if ok else ["x"]})
                diags.append({"run_id": run, "attempt_index": 0, "model_id": "m", "condition": "A", "task_id": task,
                              "status": "completed", "category": "success" if ok else "retrieval",
                              "retrieval": {"retrieval_calls": max(1.0, rng.gauss(CALLS + calls_effect, 5)),
                                            "invalid_calls": 0, "over_budget_calls": 0, "in_scope_retrieval": 1.0,
                                            "world_fraction_retrieved": 0.1, "task_relevant_complete_at_call": 1}})
    return rows, diags


def population(draws: int = 200_000, seed: int = 99) -> dict:
    rng = random.Random(seed)
    ps, cs, a3 = [], [], []
    for _ in range(draws):
        q = min(1, max(0, P + rng.gauss(0, WORLD_SD)))
        ps.append(q)
        cs.append(CALLS + rng.gauss(0, CALLS_SD))
        a3.append(q ** 3)
    p = sum(ps) / draws
    return {"exact-scope rate": p, "calls per exact success": (sum(cs) / draws) / p,
            "all-three-exact share": sum(a3) / draws}


def main(sims: int = 300, resamples: int = 400, seed: int = 11) -> None:
    truth = population()
    rng = random.Random(seed)
    hits = dict.fromkeys(truth, 0)
    for _ in range(sims):
        rows, diags = batch(rng)
        estimates = {
            "exact-scope rate": inf.clustered_mean(inf.task_values(rows, "m", "A", "exact_scope"), resamples=resamples),
            "calls per exact success": inf.retrieval_efficiency(rows, diags, "m", resamples=resamples)["calls_per_exact_success"],
            "all-three-exact share": inf.contrast_consistency(rows, "m", "A", resamples=resamples)["all_three_exact"],
        }
        for name, estimate in estimates.items():
            hits[name] += estimate["ci"][0] <= truth[name] <= estimate["ci"][1]
    print(f"{sims} synthetic batches ({WORLDS} worlds x {TASKS} tasks x {REPS} repetitions), {resamples} resamples each")
    print("| Estimator | Population value | Nominal | Empirical coverage |")
    print("|---|---:|---:|---:|")
    for name in truth:
        print(f"| {name} | {truth[name]:.4f} | 0.95 | {hits[name] / sims:.3f} |")


if __name__ == "__main__":
    main()
