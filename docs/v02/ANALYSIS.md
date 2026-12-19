# v0.2 analysis protocol (pre-registered before any v0.2 model output)

Implemented by `revenuescope/analysis/inference.py`. The command
`python -m revenuescope.analysis.inference --scores <scores.jsonl> --root <dataset root> --diagnostics <attribution.jsonl>`
reproduces every number from the stored frozen-grader scores.

## 1. Data and units

| Item | Rule |
|---|---|
| Results set | the v0.2 **evaluation** split: 60 tasks in 20 worlds, conditions A, B and C, 3 repetitions, one inference profile per model (ADR-0006 D17) |
| Calibration | the 12 calibration tasks run with purpose `calibration` and never enter results |
| Cluster | the **world**: its three tasks share records and are correlated. The 20 evaluation worlds are the independent units: neither the 60 tasks nor the 180 runs per model and condition are treated as independent observations |
| Task value | mean over its repetitions |
| Outcomes | **primary:** exact scope (`exact_scope`); **secondary:** total correct (`numerical_correct`) and strict success |
| Model-invalid | counts as a failure |
| Infrastructure-missing | excluded after the single D10 re-attempt, and listed |

No other exclusion is allowed: no selective retry, no dropped repetitions, no removal of inconvenient outcomes.

## 2. Estimates and uncertainty

- **Rate per model and condition:** the task-weighted mean, with a 95% percentile interval from a world-clustered
  bootstrap (2,000 resamples of worlds with replacement, seed 0).
- **Paired comparisons** on the same tasks (per-task difference of repetition means):
  - **conditions within a model:** A−B, A−C, B−C;
  - **models within a condition:** every pair.

  Each comparison reports:
  - the mean difference, with a world-clustered bootstrap interval;
  - a two-sided sign-flip test over world mean differences (exact up to 16 worlds, else 20,000 draws);
  - counts of tasks favouring each side.
- **Multiplicity:** Holm adjustment within each family. A family is the condition contrasts of one model, or the model
  contrasts within one condition. Unadjusted and adjusted p-values are both reported.

## 3. Secondary analyses (descriptive, with clustered intervals, no tests)

| Analysis | Definition |
|---|---|
| Family and difficulty | exact-scope rate per family F1–F5 (4 worlds each) and per difficulty 1–4. Per-family intervals rest on 4 worlds and are wide; they are not tested. |
| Exact records against the monetary total | exact-scope rate, total-correct rate, and the **right total, wrong scope** rate. The datasets build in equal-dollar traps, so total-only grading would over-credit. |
| Consistency across contrasting objectives | per world and repetition: all three objectives exact. **Insensitivity:** the share of objective pairs with different correct sets for which the model submitted identical sets. |
| Retrieval efficiency (A) | mean retrieval calls, in-scope retrieval, share of the world retrieved, evidence-complete rate, calls per exact success (ADR-0006 attribution) |
| Failure attribution | ADR-0006 categories per model and condition |
| Variability across repetitions | tasks whose repetitions disagree, mean within-task variance, world ICC |

## 4. Assumptions and observations

| Item | Assumed for planning | Observed (reported after runs) |
|---|---|---|
| World ICC of exact scope | 0.3 | ICC per model and condition (one-way ANOVA on task values) |
| 95% half-width of a rate at p = 0.5 | ±16 points (20 worlds × 3 tasks, design effect 1.6) | recomputed with the observed ICC |
| Paired differences | tighter than single rates when models agree on tasks; not assumed | bootstrap intervals as observed |
| Infrastructure re-attempts | about 3% of cells | listed per batch |

Calibration runs are used **only** to check the pipeline and to re-estimate the ICC and margins before evaluation.
They are never used to tune the dataset, search behavior or tool budget against model performance (ADR-0007).

## 5. Reporting

- Every model, condition and metric is reported, including null and unfavourable results.
- Tables state the number of worlds, tasks and runs behind each estimate.
- AI-authored hand answers and the absence or status of human practitioner review are stated with every headline
  result (docs/v02/REVIEW.md).
- Results on development or calibration worlds are never presented as evaluation results.

## 6. Finalisation checks and additions (ADR-0007, A1–A6)

- **Units verified by test.** `tests/analysis/test_inference.py::test_the_20_worlds_are_the_independent_units_not_tasks_or_repetitions`
  checks four things:
  - ten times as many repetitions of the same outcomes leave every interval unchanged (repetitions are averaged
    within a task first);
  - treating each task as its own world would give a narrower interval, so the clustering is in effect;
  - the bootstrap resamples 20 worlds;
  - paired tests run over 20 world-mean differences.
- **Execution limits are model outcomes** ([BUDGETS.md](BUDGETS.md)):
  - `budget_exhausted`, `timeout` and `invalid_output` count as failures, including a Condition A run ended by the
    context guard or the cumulative input cap;
  - only `provider_error` and `harness_error` are infrastructure;
  - a provider rejecting a B or C prompt for length disqualifies that profile for that condition before evaluation.
    It is never handled by excluding cells.
- **Provenance note with every result.** The confidential worlds were authored with Claude. Every v0.2 headline table
  carries the provenance note in `datasets/v0.2/freeze.json`, and results for Anthropic models are flagged as possibly
  affected by contamination. No adjustment is attempted; the design cannot separate contamination from capability.
- **Record format.** All conditions use `tables-v1`. Results are never compared across record formats (v0.1.1 `json`
  against v0.2 `tables-v1`) as if the format were held fixed.

## 7. Reporting corrections and clarifications (ADR-0007 A8, 2026-12-19)

Made after the Codex R0 audit and before any v0.2 model output. Sections 1-6 above are the registered plan and stay
as written. This section records:
- how the implementation meets the plan;
- which corrections A8 made;
- which reporting rules Alp approved.

The primary analysis of section 2 is unchanged. The review package is [A8_REVIEW.md](A8_REVIEW.md).

**Eligibility, everywhere.** Every estimate uses the section 1 rule:
- infrastructure-missing cells (`provider_error`, `harness_error`) are excluded, and every other cell counts;
- eligibility is read from the frozen grader's score rows;
- diagnostics are joined to those rows by run and attempt, and an eligible run without exactly one attribution row
  stops the report.

**Section 3 as implemented.** Unless stated, a value is a task-weighted mean (a task's value is the mean over its
eligible runs) with the section 2 world-clustered percentile bootstrap (2,000 resamples, seed 0).

| Section 3 analysis | Estimate as reported | Correction or rule |
|---|---|---|
| Family and difficulty | exact-scope rate per stratum | unchanged |
| Exact records against the monetary total | exact-scope, total-correct and right-total-wrong-scope rates | were run-weighted point values; now task-weighted with intervals, so the exact-scope rate equals the primary estimate. Identical under balanced coverage. |
| Consistency across contrasting objectives | **all three exact:** pooled share of complete world-repetitions (all three objectives of a world in one repetition, all eligible) in which all three are exact. **Insensitivity:** pooled share of objective pairs whose correct sets differ, within complete world-repetitions, answered with identical sets. | the registered pooled estimands, each reported with numerator, denominator and its clustering (worlds resampled; the pooled ratio of sums recomputed) |
| Retrieval efficiency (A) | charged retrieval calls, invalid calls (charged, not executed), over-budget calls, in-scope retrieval, share of the world retrieved | denominator excludes infrastructure runs; intervals added |
| Evidence-complete rate (A) | the frozen grader's `evidence_complete` | **correction:** the report read a field attribution never emits and printed 0%. Reported with: eligible runs; assessable runs (the grader defines the field: a scorable submission); not-assessable runs, counted and never dropped; complete runs; the rate over assessable runs; and the conservative rate counting not-assessable runs as incomplete |
| Task-relevant completeness (A) | attribution's task-relevant completeness | supplementary diagnostic, reported separately and never as the evidence-complete rate |
| Calls per exact success (A) | mean charged calls over the mean exact-scope rate, on the same eligible runs and tasks | **correction:** the divisor was strict successes. Calls per strict success is reported separately. An undefined ratio (no success) is reported as undefined, never 0, with the number of bootstrap replicates that had no value |
| Failure attribution | counts per ADR-0006 category, as before; each category's task-weighted share of eligible runs | shares and their intervals added |
| Variability across repetitions | tasks with disagreeing repetitions, mean within-task variance, world ICC | intervals for the disagreeing share and the within-task variance. The ICC is descriptive (one-way ANOVA ICC(1) on task values, unequal world sizes) with its undefined cases named, and no interval |
| Planning margins (section 4) | half-width at p = 0.5 from the assumed and observed ICC | the worlds and tasks counted are those in the analysed rows. Previously every split under the dataset root was counted, for example 24 worlds instead of 20 on the confidential root |

**Ambiguous malformed tool calls (A8.7).**
- **Primary analysis:** a cell whose attempt ended with a malformed tool call is an ambiguous infrastructure failure.
  It gets the single re-attempt; its terminal attempt then counts as any other.
- **Reported alongside:**
  - the number of ambiguous first attempts and re-attempts, per model and condition, with what the re-attempt
    produced;
  - a sensitivity analysis that counts every cell whose first attempt was ambiguous as a terminal model failure,
    disregarding its re-attempt. It covers the three outcome rates and every paired comparison, and flags any
    comparison whose Holm-adjusted conclusion or direction changes.
- **Freeze:** the classification is automatic and frozen before held-out execution.

**Completeness and labelling (A8.5, A8.9, A8.10).**
- **Reconciliation:** a report on a matched batch is reconciled against the batch manifest (`--manifest`). Every
  scheduled cell gets one outcome:
  - model outcome: counted;
  - infrastructure after the single re-attempt: excluded and listed;
  - infrastructure awaiting its re-attempt: listed, batch not final;
  - unrecorded: listed, batch not final.
- **Denominators:** the report's eligible runs must equal the model outcomes.
- **Spending interruptions:** these leave cells unrecorded until resumed under the same manifest. The grid never
  shrinks.
- **Evaluation label:** only with `--evaluation`, which requires the manifest, the grader input audit and a final
  reconciliation, and checks purpose, split, dataset and protocol hashes, policies, profiles, tasks and grader
  versions (ADR-0007 A8.10). A report without it is labelled as not evaluation results.

## 8. Official results and verification (ADR-0007 A9, 2026-12-19)

Sections 1–7 are unchanged. A9 adds the rule that decides which report is the registered evaluation:
- **Label.** Only `revenuescope.analysis.official` produces a report labelled "v0.2 evaluation results". Every other
  report says it is not evaluation results.
- **Approved plan.** It must be approved in `decisions/evaluation-approvals.json`. The approval pins the runner, the
  tool-call policy, the grader and the analysis settings, which are the registered 2,000 resamples and seed 0.
- **Complete grid.** The plan covers every evaluation task with A, B and C and three repetitions.
- **Verified lineage.** The dataset, the manifest and every attempt are checked against the plan, then the frozen
  grader is re-executed. Diagnostics and ambiguity are recomputed from verified artifacts.
- **Final batch.** The batch must be complete: no pending re-attempt, interruption or unrecorded cell.
- **Restricted outputs.** The official report and its lineage sidecar are restricted. The public artifact is the
  release projection (aggregates, provenance disclosure, review status), checked on the exact file.

M1 completeness rules apply to every report. Required diagnostics must join their score rows exactly and carry
non-null accounting values. A report states when diagnostics are missing. A ratio interval states whether it is
conditional on the resamples with a non-zero denominator, and says when no bootstrap ran.

Open statistical questions (weighting under missingness, undetermined comparisons, small-cluster intervals, sparse
outcomes) are not decided here: [STATISTICAL_REVIEW_SUPPLEMENT.md](STATISTICAL_REVIEW_SUPPLEMENT.md).

