# ADR-0007 A8: review record (2026-12-19)

What the Codex R0 audit reported, what was confirmed, what changed, how it was verified, and what is still open.
The amendment itself is in [ADR-0007](../../decisions/ADR-0007.md#amendment-a8-reporting-corrections-and-clarifications-2026-12-19);
the registered plan and its new implementation section are in [ANALYSIS.md](ANALYSIS.md). No paid inference was run,
no held-out model outcome was inspected, and the frozen dataset, keys, protocol and grader are unchanged.

## 1. Statistical verification

**Method.** Each section 3 estimate was checked against the registered plan in three ways:
- **Estimand:** what it estimates.
- **Eligibility:** which cells enter.
- **Weighting:** how runs, tasks and worlds combine.

Three numeric checks were then run, on synthetic data only:
- **Balanced batch** (20 worlds × 3 tasks × 3 repetitions, no infrastructure): every estimate that A8 did not correct
  equals main's value exactly. These include the exact-versus-total rates, the contrast-consistency shares and mean
  retrieval calls.
- **Unbalanced batch** (15% of runs dropped, 5% infrastructure): main's exact-versus-total rate (run-weighted, 0.3873)
  differed from the primary estimate (0.387). After A8 they are equal. Main's retrieval denominator counted 150 runs,
  including 8 infrastructure runs; A8 counts 142.
- **Coverage simulation** ([a8_coverage.py](a8_coverage.py), 300 synthetic batches, world random effects):

| Estimator | Nominal | Empirical coverage |
|---|---:|---:|
| exact-scope rate (section 2 estimator, reference) | 0.95 | 0.947 |
| calls per exact success (ratio of task-weighted means) | 0.95 | 0.940 |
| all-three-objectives-exact share (pooled, world bootstrap) | 0.95 | 0.937 |

The two corrected quantities on the balanced batch:
- **Evidence-complete rate:** main 0.0, A8 0.5833. The synthetic grader flag was true in 58% of runs.
- **Calls per success:** main 97.8, which divided by strict successes. A8 gives 75.58 per exact success, equal to
  pooled calls over exact successes, and 97.80 per strict success.

**Agreement with the plan.**

| Analysis | Estimand | Eligibility | Weighting | Interval | Agrees? |
|---|---|---|---|---|---|
| Exact vs total | rates of exact scope, correct total, right total with wrong scope | section 1 | task-weighted (sections 1-2) | world bootstrap | yes (was run-weighted) |
| Contrast consistency | registered pooled shares | section 1; complete world-repetitions | pooled, as registered | world bootstrap | yes; weighting flagged (S3) |
| Retrieval means and rates | per-run diagnostic, task mean | section 1 (was: all attributed runs) | task-weighted | world bootstrap | yes |
| Evidence-complete rate | grader `evidence_complete` | section 1, where defined | task-weighted | world bootstrap | yes; null handling flagged (S1) |
| Calls per exact success | mean calls / mean exact rate | section 1 | task-weighted ratio | world bootstrap | yes; estimator flagged (S2) |
| Failure attribution shares | category share | section 1 | task-weighted | world bootstrap | new reporting, counts kept |
| Repetition variability | disagreeing-task share, within-task variance | section 1 | task-weighted | world bootstrap | yes; ICC without interval (S4) |

**Choices escalated for review.** Each is implemented as shown and can be switched without touching data or grading.

| # | Choice | Implemented | Alternative | Note |
|---|---|---|---|---|
| S1 | Runs where the grader leaves `evidence_complete` null (no scorable submission) | left out of the evidence-complete rate and counted (`evidence_complete_undefined_runs`); sensitivity `evidence_complete_rate_undefined_as_incomplete` counts them as 0 | count them as incomplete in the primary rate | The grader treats the field as unscorable for these runs. Section 1's "model-invalid counts as failure" is registered for outcomes, not for diagnostics. |
| S2 | Ratio estimator for calls per success | ratio of task-weighted means | pooled ratio of run totals; mean of per-task ratios | Equal to the pooled ratio under balanced coverage. Per-task ratios are undefined for tasks without a success. |
| S3 | Contrast-consistency weighting | registered pooled shares (world-repetitions, objective pairs) | world-weighted means | Identical when every world has the same number of complete repetitions |
| S4 | ICC interval | none (point estimate, as registered in section 4) | percentile bootstrap with a caveat | With 20 clusters a bootstrap interval for a bounded variance ratio is unreliable, and the ICC serves planning only |
| S5 | Percentile intervals with 20 clusters | as registered | none proposed | Slight under-coverage (0.937-0.947 above). This is a property of the registered estimator, recorded rather than changed. |

## 2. Terminal-cell reconciliation

**The chain reviewed:**
1. Plan.
2. Seeded schedule.
3. Bundle manifest (planned cells, purpose, `excluded_from_results`).
4. Execution: Valkyrie or local.
5. Verifying collector, which lists missing cells.
6. Re-attempt plan, bundle and merge (D10).
7. Grader input (terminal attempts).
8. Frozen grader.
9. Attribution.
10. Report.

**Fixed in A8:**

| # | Finding | Fix |
|---|---|---|
| R1 | The grader input graded the highest attempt without checking D10. A re-attempted model outcome, or a third attempt, would have been graded silently. The re-attempt tool refuses both, but a hand-assembled or local raw file was not checked. | refused: attempt indexes 0 or 1, and earlier attempts must be infrastructure failures |
| R2 | A planned cell with no attempt disappeared after the grader input. Only the collection receipt listed it. | `missing_planned_cells` in the input audit; cells whose original left no artifact are listed too |
| R3 | The report could not see the schedule. Missing, duplicate, unplanned or foreign-batch rows, and the batch purpose, went unchecked. | `--manifest` reconciliation with a denominator equality check; without a manifest the report says it is not reconciled |
| R4 | An infrastructure cell that had not had its re-attempt was excluded as if final. Section 1 excludes infrastructure cells *after* the re-attempt. | labelled `infrastructure_not_reattempted`; the batch is not final |

**Unresolved discrepancies (reported separately, not changed):**

| # | Discrepancy | Proposed resolution |
|---|---|---|
| U1 | The re-attempt is automatic in the local path but an operator step on Valkyrie, and no rule says when an operator may decline one. | Require a re-attempt for every infrastructure cell before a batch is reported as evaluation results, or record each decline with a reason. Reconciliation already blocks "final". |
| U2 | A spending-guard refusal (A7.3) stops a model's batch and is recorded as an infrastructure stop. The remaining cells are unrecorded. Section 1 knows only transient infrastructure failures, so a budget stop could exclude many cells of one model. | Treat a budget-stopped model's batch as incomplete. Resume it under an approved budget, or report that model as not evaluated. Never report the completed subset as its result. |
| U3 | Score rows do not carry the batch purpose, so a report run without `--manifest` cannot refuse non-evaluation rows. | Make `--manifest` mandatory for any report labelled as evaluation results. It is optional today, to keep the legacy commands working. |
| U4 | When a provider error ends a turn, nothing of the response is kept: no usage, finish reason or raw tool call. Token accounting for that turn rests on the spending ledger. | Part of the evidence capture proposed in section 3 (P1) |
| U5 | The legacy descriptive CLI (`python -m revenuescope.analysis`) keeps its own coverage helper, which does not distinguish re-attempts. | Legacy reporting only; left unchanged |

## 3. Tool calls without a function name (A8.7, open)

**Current behaviour:**
- **Name absent:** `revenuescope/runner/tool_client.py:147-153` raises a provider error when a tool call has no
  `function` object or no `name` key. `agent_loop.py:149-151` then ends the run as `provider_error`. The run is scored
  infrastructure-missing, gets the single D10 re-attempt and is excluded if it fails again.
- **Name present but unusable:** a name that is null, empty or not a string reaches the dispatcher as an empty name. It
  is recorded as `invalid_tool_name`, charged as an unknown tool, and the run continues: a model outcome.
- **The inconsistency:** two response shapes that may have the same cause are classified in opposite ways. Tests pin
  both shapes until a policy is approved.

**Provenance investigation.**
- **What a response carries:** an OpenAI-compatible response has the finish reason, usage (prompt, completion and
  reasoning tokens) and, through the gateway, a generation ID and the serving provider. None of these says who produced
  a malformed call. A provider or gateway adapter that drops a name and a model that emits a nameless call give the
  same response. Non-zero completion tokens show only that the model generated something.
- **What we keep:** when the absent-name error is raised, none of that metadata is kept, so no after-the-fact
  classification is possible.
- **Observed cases:** none. No live Condition A run was ever recorded; legacy runs are B/C, which send no tools. The
  stored non-held-out artifacts contain no malformed-tool-call error. No v0.2 run exists, and held-out outcomes were
  not inspected.
- **Conclusion:** the available metadata cannot reliably distinguish model-generated malformed calls from provider,
  transport or adapter failures.

**Proposed policy (not implemented; needs approval):**

| # | Rule |
|---|---|
| P1 | **Evidence capture first.** For any structurally malformed tool call (name absent, null, empty or non-string, or `function` not an object), record in the transcript: the raw tool-call entry, finish reason, usage, generation ID and serving provider. Capture does not change classification. |
| P2 | **One class.** Treat all those shapes as one class, `malformed_tool_call`, instead of splitting them by shape. |
| P3 | **Classification.** *Confirmed infrastructure:* a transport or HTTP error, an invalid envelope, or a provider error object. Follows D10. *Confirmed model-generated:* the provider returns the model's own output showing the nameless call, for example raw tool-call markup in the content or reasoning. Counts as a model outcome, charged as an unknown tool, run continues. *Indeterminate* (neither confirmed): infrastructure for the primary analysis (one re-attempt, then excluded and listed), because assigning a failure to a model needs evidence of responsibility. |
| P4 | **Sensitivity analysis.** For every model and condition with an indeterminate cell, report the primary estimate (excluded) beside the estimate with those cells counted as failures, for the exact-scope rate and every paired comparison. Flag any Holm-adjusted conclusion that differs. |
| P5 | **Stage gate.** An indeterminate malformed call during Stage 1 or calibration triggers a check of the provider route before evaluation. A profile that keeps producing them is disqualified for A under the calibration stop rule, so the question is settled before evaluation rather than after. |

What it changes:
- P2 changes today's model-outcome treatment of a present-but-null name.
- P3 confirms the infrastructure treatment of an absent name, but only for indeterminate cases.
- Both are methodology changes and need approval. P1 and P4 add records and reporting only.

## 4. Remaining decisions

1. **A8.7:** approve, amend or reject P1-P5.
2. **S1-S4:** confirm the four estimator choices, or pick the alternatives.
3. **U1-U3:**
   - require re-attempts before evaluation results;
   - treat budget-stopped batches as incomplete;
   - make `--manifest` mandatory for evaluation reports.
4. **Release:** merging this change, and anything public, wait for review.
