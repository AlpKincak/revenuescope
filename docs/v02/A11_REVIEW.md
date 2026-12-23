# A11 review package: invariant-based remediation and Stage 1 readiness

## 1. Common root causes of the recurring findings (A8–A10)

The spending, authorization and artifact findings of the last three reviews share five causes. Each one produced
several findings, so each is the basis of one invariant (section 2).

1. **Enforcement keyed to the wrong unit.** The approval is the unit of financial authority, but spending was bound to
   a *store* (one batch) and a *ledger object* the caller built with caller-chosen options (path, limits, model
   shares). Checks then compared the caller's values with the approval **only where the caller supplied them**, so
   an omitted flag or a new output directory reset or removed a limit (A10 P0.1: $0.00675 spent under a $0.001 model
   cap; $0.36002 booked against one $0.25 authorization). → **I1**
2. **More than one paid path.** Each review closed a path (direct runner, client factories, managed callable), and
   the next found another. The Stage 1 preflight was a paid request outside the lock and claim lifecycle (A10 P1.1).
   The execution boundary was drawn around benchmark attempts, not around paid requests. → **I2**
3. **Absence read as success.** Missing billing evidence produced no discrepancy, so "no discrepancy" became
   "reconciled"; a single tolerance decided both what was booked and what halted, so small known charges were never
   booked (A10 P1.2). → **I3**
4. **The verifier re-implemented the producer.** Official verification derived its own expectations of null answers,
   usage totals and receipt counts instead of using the producer's conventions. That produced false rejections of
   legitimate failures and gaps that accepted contradictory receipts (A10 P1.3). → **I4**
5. **Release checks trusted the caller and the parser.** The release check compared a caller-supplied receipt and
   lineage with each other and inspected the parsed view of a file, which silently drops duplicate keys (A10 P0.2).
   → **I5**

The common pattern: checks validated *what was present or supplied*, instead of **deriving the authoritative state
centrally and requiring equality, failing closed on absence**. A11 applies that rule throughout and removes the paths
and options that let a caller supply the state.

## 2. The five invariants and where each is enforced

| Invariant | Statement | Single point of enforcement |
|---|---|---|
| **I1** Authorization-wide spending integrity | One spending authorization governs all of its expenditure, whatever the path, output directory, ledger creation, interruption or restart | `authority.approval_for` (complete, unique spending terms) and `authority.open_ledger`, which opens the approval's one ledger (`spend.ledger_path`) via `SpendLedger.for_approval`. No paid entry point or verifier accepts a ledger, a path or a limit |
| **I2** One execution boundary | Every paid request (benchmark turns and the Stage 1 preflight) passes authorization, the exclusive lock, a worst-case reservation and a durable claim; uncertainty halts | `matched.exclusive_execution` (re-entrant for the holder), `matched._claim` / `open_claims`, `GuardedTransport`; the preflight via `qualify.claimed_preflight` |
| **I3** Billing fails closed | Known charges and positive adjustments are booked before further paid activity or qualification; missing evidence is never zero or reconciled; resolution keeps history | `SpendLedger.reconcile_charges` (book versus escalate) and `qualify.reconcile_billing` (missing evidence) |
| **I4** Artifact integrity | Contradictions are refused, legitimate terminal failures accepted, by the producer's own conventions | `matched.receipt_counts` (one derivation for exporter and verifier), `tool_client.answer_text`, `agent_loop.usage_total`, `release.strict_loads` |
| **I5** Release fails closed | Nothing unverified, ambiguous or confidential enters the public path | `release.check_release` (strict parse, canonical bytes, decoded scan, official label refused) with official publication disabled (`official.publish`) |

**Official publication is disabled** (I5, as the directive allowed): until the publication milestone, no supported path
can produce a public file with the official label. Verification still runs and writes restricted outputs. Re-enabling
it requires a release path that re-verifies the source snapshot itself (no caller-supplied lineage or receipt), an
independent review and an approval.

## 3. A10 findings → remediation → evidence

| A10 finding | Remediation | Regression tests |
|---|---|---|
| **P0.1** An omitted ledger model cap spent $0.00675 under an approved $0.001 cap | I1: caps come only from the approval; a cap for every model is required; a ledger with caps refuses an uncapped model | `tests/invariants/test_i1_spending.py::test_an_approved_model_cap_binds_without_any_caller_option`, `::test_missing_incompatible_or_substituted_limits_are_refused`, `tests/runner/test_spend.py::test_a_ledger_with_model_limits_refuses_a_model_without_one` |
| **P0.1** Three fresh stores and ledgers under one $0.25 authorization booked $0.36002 | I1: one canonical ledger per authorization; a reference may be named by only one approval | `test_i1_spending.py::test_new_stores_under_one_approval_share_one_cumulative_cap`, `::test_stage1_under_new_output_directories_shares_one_cumulative_cap`, `::test_one_reference_cannot_govern_two_approvals`, `::test_a_relocated_environment_cannot_open_a_second_ledger_for_real_spending` |
| **P0.2** Caller-written receipt and invented lineage passed as official | I5: official publication disabled; no projection carries the label or a lineage; the check refuses either | `tests/analysis/test_official.py::test_official_publication_is_disabled_until_the_publication_milestone`, `tests/analysis/test_release.py::test_nested_free_text_is_dropped_and_the_official_label_is_never_releasable`, `tests/invariants/test_i5_release.py` |
| **P0.2** A duplicate allowed key hid an escaped restricted identifier | I5: strict parsing (duplicates refused) and canonical bytes | `test_release.py::test_a_duplicate_key_cannot_hide_a_restricted_value`, `::test_only_the_canonical_bytes_of_a_projection_are_releasable`, `test_i5_release.py::test_a_stage1_public_file_is_strict_and_canonical_too` |
| **P1.1** Concurrent Stage 1 runs both sent and billed the preflight | I2: one lock hold covers the whole Stage 1 run | `tests/invariants/test_i2_boundary.py::test_two_stage1_runs_cannot_both_send_a_preflight` |
| **P1.1** A write failure after a paid preflight made the next run resend it | I2: claimed preflight; an open claim halts for audited reconciliation | `test_i2_boundary.py::test_a_persistence_failure_after_a_billed_preflight_halts_instead_of_resending`, `::test_a_process_loss_during_the_preflight_leaves_an_open_claim_that_halts` |
| **P1.2** Records without a numeric charge passed as reconciled | I3: missing evidence blocks qualification | `tests/invariants/test_i3_billing.py::test_a_record_without_a_numeric_charge_is_missing_evidence_not_zero`, `::test_a_response_without_a_generation_id_is_missing_evidence`, `::test_delayed_records_prevent_qualification_until_they_arrive` |
| **P1.2** A known $0.104 charge against $0.10 was neither booked nor flagged | I3: every positive difference booked; only one above the tolerance halts | `test_i3_billing.py::test_a_small_positive_difference_is_booked_without_halting`, `::test_a_large_difference_halts_and_blocks_qualification` |
| **P1.3** A genuine null B/C completion and a genuine partial-usage A run were refused | I4: the verifier uses the producer's conventions | `tests/invariants/test_i4_artifacts.py::test_a_batch_full_of_legitimate_failures_is_verified` (shown to fail against the A10 verifier and pass against A11) |
| **P1.3** A receipt claiming 0 terminal cells, 155 timeouts and only final infrastructure states passed | I4: every receipt count re-derived and compared | `test_i4_artifacts.py::test_every_contradictory_receipt_count_is_refused` (8 fields), `::test_the_a10_contradictory_receipt_is_refused` |
| **P2** "108 cells per condition" in the calibration forecast prose | Corrected to 36 per condition (108 per model) | `docs/v02/BUDGET_AND_MODELS.md`, section 7 |
| **P2** The all-cells-retried request count doubled the Stage 1 preflight (112) | Corrected to 111 | `docs/v02/a10_budget.py` output, `BUDGET_AND_MODELS.md` section 8 |
| D2 placeholder needs a route-specific check | Unchanged: a calibration prerequisite (section 7) | — |

The A10 audit's own scripts (`review_official.py`, `review_spending.py`, `review_partial_usage.py`) stop at their first
call, because they pass a caller-built ledger (`ledger=`), which no entry point accepts any more (I1). Every scenario
they reproduced is ported above. `verify_legacy.py` passes unchanged.

## 4. Invariant-to-test matrix

Unless noted, tests are in `tests/invariants/` (files `test_i1_spending.py` … `test_i5_release.py`).

| Scenario | I1 spending | I2 boundary | I3 billing | I4 artifacts | I5 release |
|---|---|---|---|---|---|
| Sequential bypass | new stores; new Stage 1 output dirs; omitted cap; restart across models (`test_every_per_model_cap_holds_across_models_and_restarts`) | resume reuses the preflight (`tests/runner/test_a9_spending.py::test_stage1_resumes_into_a_new_snapshot_without_resending_its_preflight`) | delayed records resume | — | — |
| Concurrency | `test_concurrent_executions_under_one_approval_cannot_both_spend` | `test_two_stage1_runs_cannot_both_send_a_preflight`; `test_an_export_cannot_run_during_an_execution`; `test_a9_spending.py::test_two_executions_never_run_at_once` | — | — | — |
| Interruption | amendment after a cap interruption keeps every charge (`test_a_cap_changes_only_through_the_approval_and_keeps_every_charge`) | refused preflight closes its claim (`test_a_refused_preflight_sends_nothing_and_runs_once_after_an_approved_amendment`) | — | interrupted then resumed batch verified (`test_a_batch_full_of_legitimate_failures_is_verified`) | — |
| Retry | — | — | — | HTTP 500 and ambiguous re-attempts in the verified batch; orphan re-attempt refused (`tests/analysis/test_official.py::test_a_reattempt_without_a_verified_original_is_refused`) | — |
| Persistence failure | — | after a billed preflight; after a benchmark commit (`test_a9_spending.py::test_a_crash_between_transcript_and_row_halts_until_reconciled`, `::test_a_crash_after_the_commit_but_before_the_producer_record_halts`) | — | — | — |
| Process loss | — | `test_a_process_loss_during_the_preflight_leaves_an_open_claim_that_halts` | the reservation stays booked (same test) | — | — |
| Missing or partial evidence | missing caps refused | — | no charge; no generation ID; unmatched charge | null completion; partial usage | — |
| Contradictory or malformed artifacts | substituted limits; a shared reference | — | small and large positive differences | receipt counts (8 fields); duplicate receipt keys; edited null-answer and usage records | duplicate keys; escapes; non-canonical bytes; NaN; official label or lineage |
| Audited resolution | amend event recorded | discard after preflight loss | resolution keeps every charge (`test_resolving_a_discrepancy_keeps_every_charge_and_requalifies_only_with_reconciled_billing`) | `record` after a lost producer record | — |
| Caller-supplied state | no entry point accepts a ledger or limit (`test_a_caller_cannot_present_its_own_ledger`) | caller-built ledger refused (`test_a9_spending.py::test_a_paid_profile_can_never_run_outside_the_authorized_path`) | — | — | caller lineage refused |

**Previously resolved critical regressions** (still passing):

| Finding | Tests |
|---|---|
| A9 C1, approval binding | `tests/analysis/test_official.py::test_an_unapproved_plan_or_a_borrowed_approval_cannot_execute`, `::test_a_mismatched_approval_refuses_before_any_request`, `::test_confidential_calibration_is_gated_like_evaluation` |
| A9 C2, artifacts | `test_official.py::test_altered_transcript_content_is_refused`, `::test_any_edit_after_production_breaks_the_producer_evidence`, `::test_an_edited_classification_cannot_change_the_ambiguity_result`, `::test_altered_scores_are_refused_by_trusted_re_execution` |
| A9 C3, spending | `tests/runner/test_a9_spending.py::test_a_discrepancy_and_its_charge_are_one_atomic_ledger_event`, `::test_managed_execution_against_a_real_provider_is_refused_before_any_request` |
| A9 H2, execution | the crash, lock and pending-reattempt tests in `test_a9_spending.py` |
| A9 H4, confidentiality | `tests/analysis/test_release.py::test_a_json_escaped_restricted_identifier_is_caught`, `::test_an_arbitrary_gateway_balance_string_never_reaches_the_public_stage1_file` |

## 5. Verification

| Check | Result |
|---|---|
| Full suite, Python 3.13 and 3.11 (CI's version) | 608 passed on each (41 in `tests/invariants/`) |
| `scripts/reproduce.sh` | every stored result reproduced |
| `revenuescope.data.validate` | 12 OK |
| Frozen science | no diff under `datasets/`, `protocol.json`, `revenuescope/grading/`, `schemas/` or the tool specifications since `0339344`; the audits' primary-fixture output is byte-identical to the archived base, the A8 candidate and the A10 audit's candidate |
| Operator state | the tests use private state directories; `~/.revenuescope` holds no ledger |
| Confidentiality scan of the A11 diff | 2,356 restricted markers, 0 hits (the only held-out-shaped string is the audits' synthetic `heldout_synthetic_037_t02`) |
| `git diff --check` | clean |

## 6. Newly discovered issues

| Class | Issue | Disposition |
|---|---|---|
| P1 | Tests that run the real Stage 1 profiles against simulated transports would have written locks and ledgers into the operator's `~/.revenuescope` under I1 | Fixed: every test module gets a private state directory (`tests/conftest.py`) |
| P1 | The Stage 1 CLI took caps from flags (`--limit-usd`, `--model-limit`), the source of the omitted-cap bypass | Fixed: removed; the caps come from the approval |
| P1 | ADR A10.5 said the lock admits "one execution or export", but export did not take it, so an export during a run failed with a misleading uncertain-state message | Fixed: export takes the (re-entrant) lock (`test_an_export_cannot_run_during_an_execution`) |
| P2 | Deleting a ledger file, or changing the operator's home directory, starts a fresh ledger | Outside the local trust model; documented. The gateway key's API-key budget stays a soft second layer |
| P2 | Missing billing evidence blocks qualification, not further paid activity for other models | By design: settled amounts (usage at list prices, or the full reservation) stay booked; documented in the runbook |
| P2 | The A10 audit scripts cannot run against the A11 interfaces | Their scenarios are ported (section 3) |

No P0 discovery.

## 7. Readiness gates

| Gate | Minimum requirements | Verdict |
|---|---|---|
| **1. Technical merge** | A11 targeted confirmation of the five invariants; Layla's runner review, Luc's analysis review, shared-contract approval; CI green after Alp approves a push | **Ready for targeted confirmation; not merge-ready until the reviews and CI** |
| **2. Paid public Stage 1** | Gate 1 (recommended) or at least the confirmed commit; Alp: D1, profiles and routes, ZDR decision, verified credit type, expiry and auto-reload, key with API-key budget, the approval entry (reference and caps) | **Technically ready once confirmed; blocked only on those approvals** ([STAGE1_RUNBOOK.md](STAGE1_RUNBOOK.md)). It does not depend on any calibration, held-out or publication feature: those need approvals for other stages (none exist) or are disabled |
| **3. Confidential calibration** | Qualified Stage 1 routes; D2 and D3 approved and implemented as a new frozen policy (new policy ID and runner identity), including the route-specific check of D2's request-history placeholder; a canonical calibration plan and approval; providers, confidential transmission and retention approved; caps from Stage 1 measurements | **Not ready** |
| **4. Held-out evaluation** | Calibration complete with its stop rule applied; D4–D8 approved prospectively; the final canonical plan, profiles, runner and analysis versions, providers, spending authorization and caps approved | **Not ready** |
| **5. Official publication** | Gate 4; a release path that re-verifies the source snapshot itself; an independent review of it; human practitioner review status; publication approval | **Disabled** until this milestone |

## 8. Outstanding owner and human approvals

- **Owners:** Layla (runner, packaging, CI), Luc (analysis and grading), all three (shared contracts).
- **Alp, for Stage 1:** D1; the three profiles and routes; ZDR or not for public data; credit verification (balance,
  type, expiry, auto-reload off, no restrictions); the API key and its budget; the approval entry with a new spending
  authorization reference and caps (planning assumption: $12.50 = $1 / $4 / $7.50); which commit runs.
- **Alp with a statistical reviewer, before later stages:** D2 and D3 (before calibration); D4–D8 (before held-out).
- **Alp, before calibration:** receiving providers, confidential transmission and retention, Qwen and Anthropic
  inclusion, local execution, calibration caps.
- **Unchanged:** human practitioner review, optional AI blind review, external backup copies and an offline key copy,
  licensing clearance.

## 9. For the targeted confirmation

Please test the five invariants independently rather than re-auditing the repository. Each has one enforcement point
(section 2) and a test file (`tests/invariants/test_i*.py`). The A10 scenarios are reproduced there with simulated
providers; an independent attempt to break each invariant through a supported path is the most useful review.
