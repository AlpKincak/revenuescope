# ADR-0007 A9: independent re-review package (2026-12-19)

For the independent Codex re-review of the remediation after its A8 NO-GO.

**Status:**
- **Not pushed, merged or published.** No paid inference ran, no held-out model outcome was inspected, and no
  confidential record was sent anywhere.
- **Unchanged:** the frozen dataset, answer keys, `protocol.json` and its hash, raw-row schema, grader and registered
  primary estimands.
- **Owner technical review has not happened** (section 7).

## 1. Commits and change inventory

**Location:** branch `alp/v02-reporting-a8`, isolated worktree. **Main base:** `0339344`. **A8 head reviewed by Codex:**
`f0ab113`.

| Commit | Content |
|---|---|
| `25fcb8d` | A9 remediation: official verifier and approvals registry, lineage module, ledger schema 2 and batch binding, packaging closure and runner identity, receipts and snapshots, sanitized codes and release projections, diagnostic completeness, response-boundary robustness, proposals, docs, tests |
| the commit adding this file | the collector regression test for transcript substitution, this package and the handoff note |

**New modules:**
- `revenuescope/analysis/official.py`
- `revenuescope/analysis/release.py`
- `revenuescope/runner/lineage.py`
- `revenuescope/runner/package.py`
- `decisions/evaluation-approvals.json` (empty)

**Changed modules:**
- `runner/spend.py`, `matched.py`, `matched_agent.py`, `matched_bundle.py`, `managed_bundle.py`, `managed_agent.py`
- `runner/matched_collect.py`, `matched_grader_input.py`, `qualify.py`, `tool_client.py`, `agent_loop.py`,
  `records.py`, `inference.py` (`InferenceProfile.simulated`)
- `analysis/inference.py`, `analysis/reconcile.py`

**New tests:**
- `tests/analysis/test_official.py`, `test_release.py`
- `tests/runner/test_a9_spending.py`, `test_a9_robustness.py`, `test_packaging.py`
- additions to `test_spend.py`, `test_reporting_a8.py`

**Documents:**
- ADR-0007 A9;
- `docs/v02/A9_MALFORMED_POLICY_PROPOSAL.md`, `docs/v02/STATISTICAL_REVIEW_SUPPLEMENT.md`;
- ANALYSIS section 8;
- CONDITION_A, BUDGETS, PROVIDERS, CALIBRATION_PLAN, DECISIONS, RELEASES;
- revised `a8_coverage.py`.

## 2. Finding-by-finding disposition

| Finding | Disposition | What changed | Regression evidence |
|---|---|---|---|
| **C1** evaluation label accepts an incomplete or substituted grid | **Fixed** | Only `analysis/official.py` labels results, and only for a plan approved in the committed registry, which is empty. The approval pins runner, policy, grader and analysis settings. The plan must be `"task_ids": "all"` with A/B/C × 3. The dataset index, world manifests and files are checked against the freeze. The manifest is regenerated and must be identical. An evaluation batch cannot start without an approval. `--evaluation` is removed. Reconciliation's status field now means only the declared purpose (`purpose_is_evaluation`). | `test_official.py`: `test_an_approved_but_unregistered_design_is_refused` (one-cell grid, 1 repetition, B only, calibration purpose); `test_an_unapproved_or_differently_approved_plan_is_refused` (no approval; 1 resample and seed 99; other runner; other grader; other policy); `test_a_substituted_profile_or_altered_manifest_is_refused`; `test_the_committed_registry_approves_nothing_yet`; the fixture's pre-execution refusal. `test_reporting_a8.py::test_the_ordinary_report_is_never_labelled_evaluation_results` |
| **C2** no authentication of terminal attempts, grading or sensitivity inputs | **Fixed** | The verifier trusts only the approved plan, the frozen dataset and the raw attempt bytes. Shared lineage checks cover fields, transcript schema and policy, runner identity, profile *body* hash, prompt and failure records; the collector uses them too. A traces replay. Receipt hashes are checked. D10 numbering is enforced and attempt-1-only is refused. Grader input is rebuilt, the frozen grader is re-executed and supplied scores must be byte-identical. Diagnostics and ambiguity are recomputed from verified transcripts, so supplied audits and lists are ignored. A lineage sidecar is produced. | `test_official.py`: `test_altered_scores_are_refused_by_trusted_re_execution` (flipped exact result); `test_mismatched_transcripts_are_refused` (pre-A8 schema, substituted embedded profile, status, attempt, runner); `test_an_altered_raw_row_or_a_stale_receipt_is_refused`; `test_a_reattempt_without_a_verified_original_is_refused`; `test_an_incomplete_batch_is_never_official`. `test_a9_spending.py::test_the_collector_refuses_a_transcript_that_is_not_the_attempt` (3 cases). `test_reporting_a8.py::test_an_unverified_audit_that_lists_an_attempt_twice_is_refused` |
| **C3** spending authorization and accounting across resumes and paths | **Fixed for local execution; managed paid execution disabled** | Ledger schema 2: `ledger_id`, authorization, audited `raise`, `discrepancy`/`resolve`. Reported charges always count, and charges above reservation or prices fail closed. Every charge carries batch, run, attempt and turn. Paid profiles run only through the runner-built guard, client factories are refused, and each batch is bound to one ledger. Interruptions record discarded spend. The Stage 1 preflight is recorded once. The managed entry point refuses real providers. | `test_spend.py`: `test_reported_charges_count_even_without_token_usage` (the audit's 2 × $0.15 against $0.20 case); `test_a_reported_charge_above_the_profile_prices_fails_closed`; `test_a_ledger_keeps_one_history_and_raises_limits_only_by_audited_event`; `test_every_charge_is_associated_with_its_run_attempt_and_turn`. `test_a9_spending.py`: `test_a_paid_profile_can_never_run_through_an_arbitrary_client_factory`; `test_a_resume_cannot_switch_to_a_fresh_ledger_and_keeps_the_original_history` (the audit's ledger a/b case); `test_a_billing_discrepancy_halts_the_batch_until_an_audited_resolution`; `test_managed_execution_against_a_real_provider_is_refused_before_any_request` |
| **H1** packaged Valkyrie runner fails to start in isolation | **Fixed** | Bundles carry the import closure computed by `runner/package.py`. `runner_source_sha256` hashes it and is recorded in manifests and transcripts (schema 3). | `test_packaging.py` (4 tests): the closure includes `encoding`, `spend`, `package`, `lineage`. Run from a copy outside the repository, in a fresh venv with only `jsonschema`, with `-E -s`: imports resolve inside the bundle; startup, A and B execution, a provider interruption and artifacts all work; the collector accepts the artifacts with the runner identity matched; a real provider is refused with nothing written |
| **H2** Stage 1 resume and receipt semantics | **Fixed** | Explicit cell states (`model_outcome`, `infrastructure_after_reattempt`, `infrastructure_pending_reattempt`, `interrupted_pending`, `not_started`); `batch_complete` means no pending cell. Immutable `snapshot-NNN` exports. The Stage 1 preflight is reused on resume. The collector lists partial artifacts (`incomplete_cells`). The schedule is persisted before spend (unchanged), and evaluation additionally needs an approval. | `test_a9_spending.py`: `test_an_interrupted_reattempt_is_pending_not_complete` (the audit's attempt-1 case); `test_stage1_resumes_into_a_new_snapshot_without_resending_its_preflight` (the audit's FileExistsError case); `test_a_partial_managed_artifact_is_listed_as_lost_not_a_crash` |
| **H3** malformed-name boundary changes eligibility and retry exposure | **Proposal submitted; robustness defects fixed** | Complete decision table, effects and stop rules in `A9_MALFORMED_POLICY_PROPOSAL.md`, not implemented. The approved A8.7 policy stays in force. Defects fixed without policy change: falsey non-list containers and invalid Unicode are invalid envelopes (no crash, no silent "no calls"); evidence hashing cannot raise; evidence is bounded. Dual-defect precedence is recorded as current behaviour, and its change is in the proposal. | `test_a9_robustness.py`: `test_every_non_list_tool_call_container_is_an_invalid_envelope` (6 cases); `test_text_that_is_not_valid_unicode_is_an_invalid_envelope_never_a_crash` (3 cases, including the audit's two); `test_malformed_evidence_is_bounded`; `test_dual_defect_precedence_is_recorded_as_it_stands`. `test_tool_client.py` policy tests unchanged |
| **H4** confidential material can cross the publication boundary | **Fixed** | Raw-row errors are stable codes and harness errors carry the class only. Credits are allowlisted. Evidence is bounded and restricted. `analysis/release.py` projections are aggregates plus provenance and review status. `check_release` runs on the exact file: it must equal its own projection and contain no marker or identifier. The restricted artifact classes are listed in A9.7. | `test_release.py` (5 tests): markers planted in malformed arguments, extra response fields, a transport exception, credit metadata, case identifiers and record-level diagnostics are absent from raw rows, receipts, Stage 1 reports and public projections. The unprojected report is refused; tampered public files are refused. `test_a9_robustness.py::test_report_facing_error_codes_never_carry_free_text`; `test_valkyrie_retry.py` (sanitized harness error) |
| **M1** diagnostics missing or with inconsistent denominators | **Fixed** | Exact joins (run, attempt, task, model, condition, status); stray rows refused; required accounting values non-null; counts from joined rows; explicit "not computed"; conditional-interval flags and a "bootstrap not run" note. The official path always recomputes diagnostics. | `test_reporting_a8.py`: `test_a_missing_accounting_value_is_refused_not_averaged_over_fewer_runs` (the audit's ratio-of-24 case); `test_attribution_rows_must_join_their_score_rows_exactly`; `test_conditional_intervals_and_no_draw_cases_are_explicit` (the 584-of-2,000 style conditional case and the zero-success case); `test_a_report_without_diagnostics_says_so` |
| **M2** effect weighting versus test weighting; no-overlap convention | **Proposal for statistical approval** | Supplement sections 1–3 (R1–R8); no estimator changed | — |
| **M3** percentile coverage is endpoint- and regime-dependent | **Limitation recorded; proposal for statistical approval** | Coverage script revised (exact targets, 2,000 resamples, rare-success case, Monte Carlo error); supplement sections 4–6 (R9–R14) | `python docs/v02/a8_coverage.py`: section 4 below |
| **L1** documentation and secondary reporting | **Fixed, except the second sensitivity (proposed)** | CONDITION_A distinguishes charged retrieval calls from billable inference and limits dispatcher precedence to calls that reach it. BUDGETS, PROVIDERS and CALIBRATION_PLAN reconcile A7/A8/A9 spending language and soft gateway limits, and say there is no absolute zero-cost guarantee. Ambiguity is reported by model, condition and route, with re-attempt outcomes split into exact and not exact, plus a note on first-attempt scope. The second sensitivity for ambiguous terminal attempts is in the H3 proposal. Planning conventions are documented as context (supplement section 7). | `test_reporting_a8.py::test_ambiguous_first_attempts_count_as_failures_in_the_sensitivity_whatever_the_retry` (outcome split) |

**Previously reported items** (the audit's table):
- **U1, outstanding re-attempts:** fixed through H2 states and C1 finality.
- **U2, spending interruptions:** fixed through C3 and H2.
- **U3, the evaluation label:** fixed through C1 and C2.
- **U4, failure-turn evidence:** classification is bound to verified transcripts, encoding is safe, and release
  controls exist.
- **U5, the legacy descriptive CLI:** unchanged. Record-level transition artifacts stay restricted for v0.2.

**Optional improvements the audit listed** (complete-world coverage beside pooled consistency, a broader simulation):
- deferred to the statistical decisions (supplement R5, R6, R11);
- the planning conventions are documented.

**The audit's own scripts, rerun against `25fcb8d`:**
- `verify_artifacts.py` now stops at its first trial: `--evaluation` no longer exists.
- `verify_runtime.py` stops at its first assertion: the isolated agent no longer fails to start.
- `verify_edges.py` stops while importing its stats fixtures: their diagnostic rows lack the join fields M1 now
  requires.

Each defect they demonstrated is ported as a regression test above.

## 3. Classification and execution decision table, as implemented

The A8.7 policy (`a8-tool-call-provenance-1`) is unchanged except for the A9.9 robustness rows. The proposed revision
is in `A9_MALFORMED_POLICY_PROPOSAL.md`.

| Event | Classification | Raw row | Re-attempt | Primary | Sensitivity |
|---|---|---|---|---|---|
| Transport, timeout, HTTP error, invalid envelope; non-list `tool_calls` (A9.9); invalid Unicode (A9.9); non-text content | confirmed infrastructure | `provider_error` with a stable code | one | the re-attempt counts, or the cell is excluded | unchanged |
| Malformed tool-call entry or function name (A8.7) | ambiguous infrastructure | `malformed_tool_call: <codes>` | one | as infrastructure | a first attempt counts as a model failure |
| Well-formed unknown name; bad arguments | model outcome (ADR-0006) | charged in the trace | never | counted | unchanged |
| Spending refusal or billing discrepancy | interruption, not an attempt | none (`interruptions.jsonl`, with discarded spend) | not used | cell pending, batch incomplete | n/a |
| Harness exception | infrastructure | `harness_error: <Class>` | one | as infrastructure | unchanged |
| Real provider on the managed path | refused before any request (A9.4) | none | — | — | — |

## 4. Statistical definitions and verification

**Estimators:** unchanged from the A8 package (`A8_REVIEW.md`, section 4). A9 adds transparency only:
- conditional-interval flags;
- a no-draw explanation;
- exact diagnostic joins.

The registered primary analysis is byte-identical in behaviour; the auditor reproduced the base-versus-candidate
primary calculations independently.

**Coverage**, revised script, registered 2,000 resamples, exact or numerical targets matching the reviewer's:

| Scenario | Exact-scope rate | Calls per exact success | All-three share |
|---|---|---|---|
| Balanced, 1,000 batches | 0.947 (Wilson 0.931–0.959) | 0.943 (0.927–0.956) | 0.915 (0.896–0.931) |
| Rare success, 600 batches | 0.920 (0.896–0.939) | 0.922 (0.897–0.940) | 0.030 (0.019–0.047); 582 of 600 intervals [0, 0] |

The independent figures (0.944, 0.932, 0.910 balanced; 0.928, 0.928, 0.023 rare) agree within Monte Carlo error.
Statistical sign-off remains open. Decisions R1–R14 are in the supplement.

## 5. Reconciliation and lineage invariants

The A8 invariants I1–I9 still hold. I9 is replaced by L1–L4, and spending adds S1–S2.

| # | Invariant | Enforced in | Tested by |
|---|---|---|---|
| L1 | "v0.2 evaluation results" only from an approved plan, the registered design and analysis settings, a frozen dataset and a regenerated, identical manifest | `analysis/official.py` | `test_official.py` (C1 tests) |
| L2 | Every terminal score is the frozen grader's re-execution on grader input derived from verified attempts | `official.verify_official` | `test_altered_scores_are_refused_by_trusted_re_execution` |
| L3 | Every raw row has exactly one transcript, of the current contract, with the manifest's profile body, prompt and runner | `runner/lineage.py` (collector and verifier) | `test_mismatched_transcripts_are_refused`, collector test |
| L4 | Diagnostics and ambiguity come only from verified artifacts | `official.verify_official` | `test_a_complete_approved_verified_grid_is_official_and_carries_its_lineage` |
| S1 | A paid batch spends only from its bound ledger; history survives raises and resumes; discrepancies halt until resolved | `runner/spend.py`, `matched.run_matched_batch` | `test_spend.py`, `test_a9_spending.py` |
| S2 | No evaluation batch starts without an approval for the current runner | `matched.require_approval` | `test_official.py` fixture |

## 6. Regression and other checks

- **Suite:** `REVENUESCOPE_DATA_ROOT=$PWD REVENUESCOPE_EXPORT_ROOT=$PWD uv run --locked --python 3.13 python -m pytest`
  gives **532 passed** on 3.13.14. With `--python 3.11` it gives **532 passed** on 3.11.14. (A8 head: 478; main base:
  416.) This includes the isolated packaging tests, spending and resume tests, lineage tests and release tests.
- **Reproduction:** `scripts/reproduce.sh` exits 0; all 11 stored score files are byte-identical; 12 legacy
  environments validate. The script prints stored legacy result tables, and only its status lines were read.
- **Public validation:** `python -m revenuescope.datagen.checks --root datasets/v0.2` passes 4/4 worlds.
- **Frozen files:** `git diff` against main over `datasets/`, `data/`, `fixtures/`, `revenuescope/grading/`,
  `runner/tools.py` and `schemas/` is empty.
- **Release artifact check:** a public projection of an official report on a simulated complete public-dev grid (test
  approval and test freeze) passed `check_release` against 30,354 restricted identifiers from the public dev root and
  the confidential root, of which only counts were printed. The restricted report itself was refused.
- **Confidentiality scan** of the A9 diff, as a second layer: 0 of 34,611 confidential strings; no paths, emails or
  keys.

## 7. Owner technical review required (not obtained)

Under `AGENTS.md` and `docs/PARALLEL_WORKFLOW.md` section 3, internal changes need the owner plus one relevant reviewer.
Shared-contract changes need all three. Nothing was sent to anyone; Alp decides how to request these.

| Reviewer | Scope |
|---|---|
| Layla (runner, packaging, CI) | `revenuescope/runner/*` (spend, matched, matched_agent, bundles, collector, grader input, qualify, tool_client, agent_loop, records, lineage, package), `tests/runner/*` including the isolated packaging test, paid managed execution disabled |
| Luc (grading, analysis) | `revenuescope/analysis/{inference,reconcile,official,release}.py`, `tests/analysis/*`. Confirm the frozen grader is re-executed unmodified and that `grader_identity()` covers the right files |
| All three (shared contracts) | transcript schema 3, ledger schema 2, manifest `runner_source_sha256`, receipt fields, the approvals registry, the release projection schema, `tests/integration/*` changes, ADR-0007 A9 |
| Unassigned in the ownership map | `revenuescope/diagnostics/attribution.py` (`invalid_calls`, A8), `tests/diagnostics/test_matched_registry.py` (approval in its fixture) |

## 8. Remaining decisions

**Owner (Alp):**
1. **H3 policy:** approve, amend or reject the decision table (rows 3, 5–8, 10–12), the calibration stop rule and
   the second sensitivity, then freeze it.
2. **Evaluation plan:** approve the canonical plan, models, profiles and budget (P-11), with an authorization
   reference for the ledger, and add the approval entry.
3. **Lost artifacts:** decide how a cell with no artifact after its re-attempt can become final; today it keeps the
   batch incomplete.
4. **Managed execution:** keep paid managed execution disabled, or approve a design that binds a sandbox to the
   ledger.
5. **Spend authorization:** approve the calibration and held-out spend authorization and the confidentiality controls,
   then confirm provider transmission per route.
6. **Headline disclosures:** confirm that the Anthropic-authoring exposure and the pending practitioner review appear
   in future headline reports. The projection carries both.

**Statistical** (independent reviewer and Alp): R1–R14 in the supplement, the Holm rounding question, and whether a
broader simulation is required.

## 9. Proposed readiness verdicts

| Gate | Proposed verdict | Conditions |
|---|---|---|
| Merge | **Ready for re-review; NO-GO until approved** | Independent Codex re-review passes. Layla, Luc and the shared-contract reviewers approve (section 7). CI passes on the pushed branch. |
| Paid public Stage 1 | **NO-GO now** | Merged. The Vercel credit is verified in the dashboard. Alp approves the Stage 1 limits and the authorization reference for a fresh ledger. Stage 1 runs under the current A8.7 policy with the P5 check. |
| Held-out evaluation | **NO-GO** | All of the above, plus: the H3 policy approved and frozen; the statistical rules approved; a canonical evaluation plan approved in the registry (models, profiles, budget); Stage 1 qualification; calibration approved and run; provider transmission and spend approvals. |

## 10. Limitations

- Coverage is evidence about synthetic processes only.
- The official path trusts the local machine that runs the verifier and the frozen grader code identified by its
  source hash. A remote trusted grading receipt is not implemented.
- The lineage sidecar and official report are restricted. Only the projection is publishable.
- Two identities are recorded and approved:
  - `runner_source_sha256`, the closure of the attempt-producing entry point, bundled and local;
  - `batch_runner_sha256`, the closure of the local batch runner: schedule, spending binding and export.

  Analysis code is pinned by the approval's grader identity and by review, not by a hash.
