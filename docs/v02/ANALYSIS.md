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
