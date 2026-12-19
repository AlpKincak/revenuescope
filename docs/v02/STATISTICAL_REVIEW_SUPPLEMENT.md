# Statistical review supplement (ADR-0007 A9-P2) — recommendations for independent statistical approval

**Status:** proposal. No estimator, test, interval or convention has been changed. The registered primary analysis
(ANALYSIS.md sections 1–2) and the A8 section 3 estimators stay in force. This document collects the open questions
raised by the independent A8 review (M2, M3, L1). For each, it recommends prospectively specified reporting rules and
sensitivity analyses, to be approved, amended or rejected by an independent statistical reviewer and Alp **before**
held-out execution. Approved rules would be recorded as an amendment and implemented with regression tests.

## 1. Task-weighted effects versus equally weighted world tests

**What is registered:**
- A paired comparison reports the task-weighted mean difference with a world-clustered percentile bootstrap.
- The sign-flip test uses equally weighted world means: exact enumeration up to 16 worlds, otherwise 20,000 draws with
  the plus-one correction.
- Holm adjusts within each family.

**The issue:**
- With complete matched coverage (every world contributes its three tasks to both sides), the two weightings
  coincide.
- Under exclusions or partial coverage they can disagree. The review's example: three +1 task differences in one world
  and −1 in each of two other worlds give a displayed difference of +0.20, while the equally weighted world effect is
  −1/3.
- The exact sign-flip null also needs sign symmetry (exchangeability of the condition labels within a world) under
  the null, not only a zero mean.

**Recommended rules:**
- **R1.** Keep the registered estimate and test as primary. Next to every comparison, also report:
  - the equally weighted world mean difference;
  - the worlds and tasks that contribute to both sides;
  - the tasks missing on either side.
- **R2.** Flag a comparison whose two weightings differ in sign, or whose supports differ by more than one task per
  world. Interpret it only alongside the missingness sensitivity (R4).
- **R3.** State the exchangeability assumption with every test. Compute Holm on unrounded p-values, rounding only for
  display. The current code rounds raw p-values before adjusting, a display-level difference that needs approval
  because it can change reported adjusted values in the fourth decimal.

## 2. Missingness and unequal matched coverage

**Present rules:**
- Infrastructure cells are excluded after the single re-attempt.
- A batch with a pending re-attempt, interruption or unrecorded cell cannot be official (A9).
- Ambiguous malformed first attempts have a failure sensitivity (A8.7).
- Pair differences use tasks with a value on both sides after averaging repetitions separately, so partial exclusions
  can leave unequal repetition counts.

**Recommended rules:**
- **R4. Missingness bounds.** For every model and condition with excluded cells, report the exact-scope rate and every
  paired difference twice: with excluded cells counted as failures and as successes. Report the share of cells
  excluded.
- **R5. Coverage threshold.** If more than 5% of a model and condition's planned cells are excluded after re-attempts,
  or the excluded cells concentrate in one family (more than half of them), label the model's results "incomplete
  coverage". Report them, but do not interpret them as headline comparisons.
- **R6. Repetition balance.** Report the repetition counts behind each task value whenever they differ across tasks
  or sides.

## 3. No-overlap comparisons

**Present behaviour:** a comparison with no common task returns a null effect and p = 1. The ambiguity sensitivity can
read a change from null to a direction as a change of conclusion.

**Recommended rules:**
- **R7.** Label such comparisons `undetermined`. Keep them in their Holm family with p = 1, which is conservative and
  keeps family sizes fixed.
- **R8.** Report a change into or out of `undetermined` separately from changes of conclusion.

## 4. Small-cluster intervals

**What we know:**
- The world-clustered percentile bootstrap with 20 worlds covers close to nominal for the exact-scope rate in the
  balanced simulation.
- It under-covers for calls per exact success and the all-three share (section 6).
- It collapses for sparse outcomes.
- One simulation is not enough to replace the registered method, and the reviewer recommends against a wholesale
  change.

**Recommended rules:**
- **R9.** Keep the registered percentile interval as primary, with an explicit limitation in every report: possible
  under-coverage of a few points for ratio and pooled-share estimators with 20 worlds.
- **R10.** Add one pre-specified sensitivity interval for the exact-scope rate and every paired difference: a
  cluster-level t interval on the world means with 19 degrees of freedom (equally weighted worlds, matching the
  test's weighting). Report both intervals and flag any disagreement on whether zero is included.
- **R11.** Do not use BCa or bootstrap-t without a further simulation under family strata, persistent task effects,
  paired conditions and informative missingness (section 6, limitations).

## 5. Sparse and degenerate outcomes

**Present behaviour:**
- A ratio with no success is undefined, reported as such.
- Bootstrap resamples without a denominator are counted, and the interval is labelled conditional (A9).
- A rate at 0 or 1, or an all-three share with no complete success, gives a percentile interval of [0, 0] or [1, 1].

**Recommended rules:**
- **R12. Degenerate intervals.** If every world has the same value (all 0 or all 1), report the point estimate and
  label the interval "degenerate". Add a Clopper–Pearson interval on the number of worlds with any success, treating
  worlds as the units, as a descriptive bound.
- **R13. Minimum information.** Do not interpret a section 3 interval supported by fewer than 5 worlds, or whose
  bootstrap had more than 10% undefined resamples. Report it with that label.
- **R14. Rare successes.** For the all-three share, also report the number of worlds with at least one complete
  all-three success. When it is zero, report "no complete success observed", never an interval of [0, 0] as
  evidence of zero.

## 6. Simulation evidence and its limits

Run `python docs/v02/a8_coverage.py` for the candidate implementation's figures. The independent reviewer's figures
come from a separate implementation, with independent seeds and exact or numerical targets.

| Scenario and estimator | Candidate (1,000 or 600 batches, 2,000 resamples) | Independent reviewer (same sizes, 2,000 resamples) |
|---|---|---|
| Balanced, exact-scope rate (target 0.5) | 0.947 (MC SE 0.007; Wilson 0.931–0.959) | 0.944 (0.007; 0.928–0.957) |
| Balanced, calls per exact success (target 40.005) | 0.943 (0.007; 0.927–0.956) | 0.932 (0.008; 0.915–0.946) |
| Balanced, all-three-exact share (target 0.1837) | 0.915 (0.009; 0.896–0.931) | 0.910 (0.009; 0.891–0.926) |
| Rare success, exact-scope rate (target 0.05) | 0.920 (0.011; 0.896–0.939) | 0.928 (0.011; 0.905–0.946) |
| Rare success, calls per exact success (target 677) | 0.922 (0.011; 0.897–0.940), 599 batches with an interval | 0.928 (0.011; 0.905–0.946) |
| Rare success, all-three-exact share (target 0.00043) | 0.030 (0.007; 0.019–0.047); 582 of 600 intervals exactly [0, 0] | 0.023 (0.006; 0.014–0.039); 586 of 600 |

**Interpretation:**
- For the balanced process, the exact-rate coverage is compatible with nominal 0.95 in both studies.
- Calls per exact success is borderline: compatible in one study, not in the other.
- The all-three share under-covers in both studies.
- Under rare success all three estimators under-cover.
- In the rare-success case, the all-three interval is almost always [0, 0]. The reviewer computed a probability of
  0.9746 that a batch has no complete success.

**Limitations:**
- Both studies use 20 IID worlds, three exchangeable tasks, three conditionally independent repetitions, and every
  cell present.
- There are no family strata, persistent task effects, paired conditions, near-ceiling rates or model-dependent
  missingness.
- Calls are independent of success in the balanced case.
- Held-out coverage is unknown. These results justify the limitation and the sensitivities above, not a change to the
  primary method.

## 7. Planning conventions (descriptive, for the record)

The observed planning margin is reporting-only context:
- it uses a rounded common cluster size;
- it takes the upper median of per-cell ICCs when their number is even;
- it clamps a negative ICC at zero;
- it counts the worlds represented in the score rows, including rows that are only infrastructure.

The clustered intervals, not the planning margin, are the uncertainty estimates.

## 8. Decisions requested from the statistical reviewer and Alp

1. Approve, amend or reject R1–R14.
2. Decide whether the Holm rounding correction (R3) is an implementation correction or needs a recorded deviation.
3. Decide whether a broader simulation (strata, task effects, paired conditions, informative missingness) is required
   before held-out execution.
