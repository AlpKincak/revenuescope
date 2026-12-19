# ADR-0007 A8: independent-review package (2026-12-19)

> **Superseded for status by [A9_REVIEW.md](A9_REVIEW.md).** The independent review returned NO-GO on this package; A9 records the remediation. This file is kept as the A8 record; its section 3 table, evaluation labelling (A8.10) and verdicts no longer describe the branch.

For the independent Codex review. **Status:**
- **Not pushed, not merged.** No paid inference ran, no held-out model outcome was inspected, and nothing was
  published.
- **Unchanged:** the frozen dataset, answer keys, `protocol.json`, freeze record and frozen grader.

## 1. Commits and change inventory

**Location:** branch `alp/v02-reporting-a8` in an isolated worktree. **Base:** `03393447831f3c58dbe08b1408b6f12289040013`
(main, PR #19).

| Commit | Content |
|---|---|
| `8727e01` | A8.1-A8.6: evidence-completeness correction, one eligibility rule, calls per exact success, section 3 intervals, terminal-cell reconciliation, tool-accounting regression tests, first review record and research handoff |
| `be9bd1c` | A8.7-A8.10: malformed tool-call policy (runner), spending interruptions (batch runner), evaluation labelling, S1-S4 transparency, coverage simulation with Monte Carlo uncertainty |
| the commit adding this file | this package, the updated handoff and `docs/v02/a8_compare.py` |

**Changed files, by role** (`git diff --stat 0339344` lists them):

| Role | Files |
|---|---|
| Runner, model-facing behaviour | `revenuescope/runner/tool_client.py` (malformed tool calls, evidence), `agent_loop.py` and `records.py` (failure records, interruptions propagate), `matched.py` (interruptions, `tool_call_policy` in the manifest), `matched_agent.py` (transcript fields) |
| Runner, artifacts | `matched_grader_input.py` (D10 enforcement, missing cells, attempt provenance), `qualify.py` (interruptions, P5 check) |
| Analysis and diagnostics | `revenuescope/analysis/inference.py`, new `revenuescope/analysis/reconcile.py`, `revenuescope/diagnostics/attribution.py` (`invalid_calls`) |
| Tests | new `tests/analysis/test_reporting_a8.py`, new `tests/runner/test_a8_runtime.py`, additions to `test_condition_a_tools.py`, `test_tool_client.py`, `test_matched.py`, `test_condition_a_pipeline.py`; adjusted `test_inference.py` (renamed report keys) and `test_qualify.py` (a refusal no longer writes a row) |
| Decisions and docs | `decisions/ADR-0007.md` (A8), `docs/v02/ANALYSIS.md` (section 7), `BUDGETS.md`, `CALIBRATION_PLAN.md`, `PROVIDERS.md`, `docs/CONDITION_A.md`, `docs/DECISIONS.md`, `docs/RELEASES.md` |
| Review material | this file, `docs/v02/a8_coverage.py`, `docs/v02/a8_compare.py`, `docs/research/R0_CORRECTION_HANDOFF.md` |

Not changed: `datasets/`, `data/`, `fixtures/`, `revenuescope/grading/`, the dispatcher (`runner/tools.py`) and the
tool specs.

## 2. Final amendment A8

The text is in [ADR-0007](../../decisions/ADR-0007.md#amendment-a8-reporting-corrections-and-clarifications-2026-12-19)
(A8.1-A8.10). In brief:
- **Reporting corrections:** A8.1-A8.4.
- **Reconciliation:** A8.5.
- **Accounting clarification:** A8.6.
- **Malformed tool calls:** A8.7, with versioning in A8.8.
- **Spending interruptions:** A8.9.
- **Evaluation labelling:** A8.10.

No new protocol or dataset version is needed (A8.8).

## 3. Classification decision table

Applied automatically at run time, before any grading. The policy is frozen (`a8-tool-call-provenance-1`) before
held-out execution, and no event is classified by hand or after seeing outcomes.

| Event | Classification | Raw row | Re-attempt (D10) | Primary analysis | Sensitivity analysis | Evidence kept (controlled access) |
|---|---|---|---|---|---|---|
| Transport error, timeout, HTTP error, invalid envelope, non-text content | confirmed infrastructure | `provider_error`, message | one | excluded after the re-attempt; the re-attempt's outcome counts | unchanged | transcript `failure`: error class, HTTP status, turn |
| Harness exception (Valkyrie agent) | confirmed infrastructure | `harness_error` | one | as above | unchanged | transcript `failure` kind `harness_error` |
| No artifact at all (sandbox died) | infrastructure | none | one | `unrecorded`; the batch stays incomplete | n/a | collector receipt |
| Tool-call entry not an object; `function` missing or not an object; function name missing, null, not a string, empty, or not `[A-Za-z0-9_-]{1,64}` | **ambiguous infrastructure** (one class) | `provider_error`, `malformed_tool_call: <defect codes>` | one | as infrastructure: the re-attempt's outcome counts, or excluded if it fails again | a cell whose **first** attempt was ambiguous counts as a terminal model failure, whatever the re-attempt did | malformed entries, their SHA-256, finish reason, usage, response ID, serving provider; content and reasoning by length only |
| Same, confirmed model-generated | model failure | — | never | counted | — | no confirming rule adopted |
| Well-formed name of a tool that does not exist | model outcome (ADR-0006) | charged `unknown_tool`, run continues | never | counted | unchanged | trace |
| Arguments not valid JSON or off-schema | model outcome (ADR-0006) | charged `invalid_tool_arguments`, run continues | never | counted | unchanged | trace |
| Spending-guard refusal | interruption, not an attempt | none (`interruptions.jsonl`) | not used | cell outstanding, batch incomplete; resumes as the same attempt | n/a | run, attempt, time, reason |
| `completed`, `invalid_output`, `budget_exhausted`, `timeout` | model outcome | as recorded | never | counted | unchanged | transcript |

**Behaviour changes, against the base commit:**
- A null, empty, non-string or rule-breaking name was charged as an unknown tool and the run continued; it now ends
  the attempt as ambiguous infrastructure.
- A spending refusal wrote a `provider_error` row that used the cell's re-attempt; it now writes no row.
- B and C apply the same tool-call rule.

**Versioning:** A8.8.

## 4. Statistical definitions and verification

**Notation and shared definitions:**
- *Eligible run:* status not `provider_error` or `harness_error` (section 1).
- *Task value:* the mean over a task's eligible runs.
- *World bootstrap:* resample the worlds that contribute to the statistic, with replacement (2,000 resamples,
  seed 0), recompute the statistic, and take the percentile interval as in section 2.

| Quantity | Estimator | Undefined or degenerate cases |
|---|---|---|
| Rates and means (exact vs total, retrieval means, failure shares, disagreeing-task share, within-task variance) | mean over tasks of task values | none when any eligible run exists |
| Evidence completeness (S1) | eligible runs *E*; assessable runs *A* (grader defines `evidence_complete`); complete runs *C*; not assessable *E − A*. Rate: task-weighted mean over assessable runs. Conservative rate: over all *E*, not-assessable counted as incomplete | rate undefined if *A* = 0; reported with all counts |
| Calls per exact (strict) success (S2) | (mean over tasks of mean charged calls) / (mean over tasks of the exact-scope (strict) rate), on the same eligible runs and tasks; bootstrap of the ratio over worlds | point estimate undefined, not 0, if no success; replicates with a zero denominator counted (`undefined_resamples`) and left out of the percentile set (`defined_resamples`) |
| All three objectives exact (S3) | Σ over worlds of complete world-repetitions with all three exact / Σ of complete world-repetitions (registered pooled share); bootstrap of the ratio of sums | undefined without a complete world-repetition |
| Insensitivity (S3) | Σ identical-set pairs / Σ eligible pairs (correct sets differ, both predictions present), within complete world-repetitions | undefined without an eligible pair |
| ICC (S4) | one-way ANOVA ICC(1) of task values within worlds, unequal sizes (*n0* adjustment); descriptive, no interval | fewer than two worlds; no world with two tasks; non-positive denominator (e.g. all values equal). Can be negative |
| Ambiguity sensitivity (A8.7) | cells whose first attempt was ambiguous set to exact = total = strict = false, then the three outcome rates and every paired comparison (with Holm) recomputed | none; identical to the primary analysis when there is no ambiguous first attempt |

**Verification on synthetic data.** All of it can be rerun from the repository.

*Before and after* (`python docs/v02/a8_compare.py`):
- **Balanced batch:** every estimate A8 did not correct is identical before and after. These are the exact, total and
  right-total-wrong-scope rates (0.4444, 0.5722, 0.1278), the consistency shares (0.1667, 0.3667) and mean retrieval
  calls (28.28).
- **The two corrections:** the evidence-complete rate goes from 0.0 to 0.5778. Calls per success goes from 77.14,
  which divided by strict successes, to 63.64 per exact success; per strict success it is 77.14.
- **Unbalanced batch** (15% of runs dropped, 5% infrastructure): the pre-A8 exact-versus-total rate was run-weighted
  (0.4275) and differed from the primary estimate (0.4444); it now equals it. The pre-A8 retrieval denominator counted
  144 runs including 6 infrastructure runs; A8 counts 138.

*Interval coverage* (`python docs/v02/a8_coverage.py`): 1,000 synthetic batches of 20 worlds × 3 tasks × 3
repetitions, with world random effects.

| Estimator | Observed coverage (nominal 0.95) | Monte Carlo SE | 95% Wilson interval |
|---|---:|---:|---|
| exact-scope rate (the registered section 2 estimator) | 0.937 | 0.008 | 0.920-0.950 |
| calls per exact success | 0.934 | 0.008 | 0.917-0.948 |
| all-three-exact share | 0.919 | 0.009 | 0.900-0.934 |

**Interpretation, within that uncertainty and for this process only:**
- The world-clustered percentile bootstrap with 20 worlds under-covers modestly: about 2-3 points for rates and
  ratios, more for the skewed all-three share.
- This is a property of the registered estimator, which A8 reuses; it is not introduced by A8.
- It is reported, not corrected; see 8.1.

**Other checks:**
- the planning margins of section 4 now count the analysed worlds and tasks rather than every split under the root.
  This is a non-substantive correction of an R0 observation, tested by
  `test_planning_margins_count_the_analysed_worlds_not_every_split_under_the_root`;
- the registered primary analysis is unchanged;
- `tests/analysis/test_inference.py::test_the_20_worlds_are_the_independent_units_not_tasks_or_repetitions` passes;
- `world_ratio` reproduces `clustered_mean` exactly when given (sum, count).

## 5. Reconciliation invariants

| # | Invariant | Enforced in | Tested by |
|---|---|---|---|
| I1 | Every scheduled cell has exactly one outcome: `model_outcome`, `infrastructure_after_reattempt`, `infrastructure_not_reattempted`, `unrecorded` | `analysis/reconcile.py:reconcile` | `test_every_scheduled_cell_gets_one_explicit_outcome` |
| I2 | No score row that is unplanned, from another batch, duplicated, carrying a wrong logical run ID, beyond attempt 1, or with a category that contradicts its status | `reconcile` | `test_reconciliation_refuses_inconsistent_score_rows` (6 cases) |
| I3 | Attempts are 0 or 1; every earlier attempt is an infrastructure failure | `runner/matched_grader_input.py` | `test_grader_input_enforces_the_reattempt_rule_and_lists_missing_cells` |
| I4 | Planned cells without an attempt, and cells re-attempted after a missing original, are listed | `matched_grader_input.py` | same; `test_a_spending_interruption_keeps_completed_outcomes_and_resumes_only_outstanding_cells` |
| I5 | Final ⇔ no infrastructure cell awaiting its re-attempt and no unrecorded cell; administrative or spending constraints never make a batch final (U1) | `reconcile` | `test_an_incomplete_grid_or_an_outstanding_reattempt_is_not_evaluation_results` |
| I6 | The report's eligible runs per model and condition equal the reconciled model outcomes | `reconcile.check_denominators` | `test_report_denominators_agree_with_reconciliation` |
| I7 | Score rows and the audit's graded attempts correspond one to one, and the audit was prepared from the same manifest | `reconcile.check_audit`, `validate_evaluation` | `test_the_audit_must_match_the_score_rows`, `test_calibration_contamination_and_incompatible_artifacts_are_refused` |
| I8 | A spending interruption writes no row, keeps the attempt index, keeps completed outcomes, and resumes only outstanding cells under the identical stored manifest (U2) | `runner/matched.py:run_matched_batch` (existing manifest-equality check) | `test_a_spending_interruption_…`, `test_an_interruption_inside_a_condition_a_run_leaves_no_attempt` |
| I9 | "Evaluation results" only from an authoritative, final, audited evaluation batch with the frozen hashes, policies, profiles, evaluation-only tasks and the frozen grader (U3) | `reconcile.validate_evaluation` | `test_a_complete_authoritative_…`, `test_incompatible_manifests_are_refused` (5 cases), `test_calibration_contamination_…` |

## 6. Regression-test results

- **Suite:** `REVENUESCOPE_DATA_ROOT=$PWD REVENUESCOPE_EXPORT_ROOT=$PWD uv run --locked --python 3.13 python -m pytest`
  gives **478 passed** on 3.13.14. The same with `--python 3.11` gives **478 passed** on 3.11.14. The base commit
  had 416.
- **New tests:** 44 functions, 62 cases with parameters:
  - `test_reporting_a8.py`: 28;
  - `test_a8_runtime.py`: 7;
  - `test_condition_a_tools.py`: 5;
  - `test_tool_client.py`: 2;
  - `test_matched.py` and `test_condition_a_pipeline.py`: 1 each.
- **Coverage of the requested cases:**
  - ambiguous first attempts with a successful and with a failed re-attempt (unit and end to end through the
    frozen grader);
  - spending interruptions, between cells and inside an A run;
  - incomplete manifests and outstanding re-attempts;
  - calibration contamination and incompatible artifacts;
  - zero-success estimators;
  - mixed tool traces, invalid calls after the budget is spent, and malformed submissions;
  - both evidence definitions, and denominator consistency.
- **Existing tests adjusted, with reasons:**
  - `test_inference.py`: renamed report keys;
  - `test_qualify.py`: a refusal is now an interruption without a row;
  - `test_tool_client.py`: the first-step test that pinned the old shape split was replaced by the policy tests.

**Other checks repeated:**
- `scripts/reproduce.sh` exits 0, and all 11 stored score files are byte-identical. 12 legacy environments validate.
- `python -m revenuescope.datagen.checks --root datasets/v0.2` passes 4/4 public worlds.
- `protocol.json`, `freeze.json`, `COMMITMENT.md` and `index.json` are byte-identical to the base. The protocol hash
  and the confidential index's dataset hash equal the freeze record; that check printed booleans only.
- **Confidentiality audit** of the full branch diff: 0 of 34,611 confidential strings, and no personal paths, emails
  or keys.

## 7. Research handoff and U4-U5

- **Research handoff:** [docs/research/R0_CORRECTION_HANDOFF.md](../research/R0_CORRECTION_HANDOFF.md), updated for
  A8.7-A8.10.
- **U4** (nothing of a failed turn kept): corrected without changing any classification. Every provider failure
  now leaves a `failure` record (error class, HTTP status, turn) in the transcript. Usage of a turn without a
  response cannot be recovered; the spending ledger records its cost.
- **U5** (legacy descriptive CLI coverage): left unchanged. It serves legacy reports only, and changing it could
  alter reproduced legacy output.

## 8. Remaining limitations and unresolved decisions

1. **Interval under-coverage (needs a statistical decision).** The registered percentile bootstrap covers about
   0.92-0.94 instead of 0.95 in the simulation (section 4). Options:
   - keep it and report it as a limitation;
   - add a small-cluster alternative (BCa, bootstrap-t or a cluster-robust t interval with 19 degrees of freedom) as
     a pre-specified sensitivity;
   - change the registered interval before evaluation.

   The third option is a methodology change for the statistical reviewer and Alp.
2. **"Invalid function name" is defined by the tool contract's pattern.** A string name outside
   `[A-Za-z0-9_-]{1,64}` (for example `functions.search_crm`) is ambiguous infrastructure, not an unknown tool. This
   follows the instruction to treat invalid names like missing ones. If a model emits such names routinely, its A
   cells end up as infrastructure exclusions, which the sensitivity analysis and the Stage 1 check (P5) expose. The
   reviewer should confirm the pattern.
3. **No confirmation rule for model-generated calls.** Every malformed call is ambiguous, so the "confirmed
   model-generated" class is empty until an approved, pre-held-out amendment adds a provider-specific rule, for
   example from Stage 1 or calibration evidence.
4. **Cells with no artifact after their re-attempt** stay `unrecorded`, so the batch cannot become final. Finalising
   them would need an auditable placeholder row, a design decision that A8 does not take.
5. **Interrupted A runs restart from turn 1** when resumed, and the tokens spent before the refusal are lost. The
   ledger records that spend; no outcome is kept from the partial run.
6. **The ambiguity sensitivity covers outcomes and paired comparisons only,** not the section 3 diagnostics.
7. **Profile verification** in the evaluation check compares the manifest's profiles with its scheduled models and
   requires their hashes. The link from each row to its profile hash rests on the collector's transcript checks;
   the score rows do not carry profile hashes.
8. **Out of scope for A8, unchanged:** credit verification and Stage 1 approval (Phase 4), the human practitioner
   review, backups and licensing.
