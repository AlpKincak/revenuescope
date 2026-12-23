# A12 remediation report: closure of the four A11 findings

**For:** the targeted independent confirmation gate. Please verify these four fixes and check directly related paths,
not the whole repository. Branch `alp/v02-reporting-a8` (local only). A11 head `ae78e19`; A12 commits follow it.
Decision record: [ADR-0007 amendment A12](../../decisions/ADR-0007.md).

Nothing was pushed, merged or published. No credential was read, no confidential task content accessed, no paid
inference run. Official publication remains disabled.

## Findings → implementation → regression evidence

Tests are in `tests/invariants/test_a12_closure.py` unless noted.

| A11 finding | Implementation | Regression tests |
|---|---|---|
| **P0, ledger restoration.** With the canonical journal missing after an incomplete restore, a replacement output booked a second $0.094297 under the same $0.18 approval | Explicit one-time activation (`authority activate`) writes the journal, a high-water mark and an activation record; executions only resume and halt on missing or inconsistent history (`spend.SpendLedger.activate`, `for_approval`, `history_problems`; `authority.activate`, `open_ledger`) | `test_a_missing_journal_halts_instead_of_starting_a_fresh_ledger` (the A11 scenario: old store and replacement output both halt, nothing sent or created, re-activation refused, a restore resumes the cumulative history); `test_a_stale_or_foreign_journal_halts`; `test_a_journal_without_its_activation_record_halts`; `test_first_activation_is_explicit_and_happens_once`; `test_an_activation_interrupted_before_its_record_is_completed`; `test_stage1_halts_on_a_missing_journal_before_any_request`; `test_the_stage1_command_refuses_an_unactivated_or_broken_ledger_before_reading_the_key` |
| **P1, recovery locking.** The documented recovery command closed a live preflight claim while qualification held the lock; the live commit then failed | `recovery.resolve` and every recovery subcommand hold the execution lock of the ledger's state directory, and an attempt reconciliation checks the store's binding (`recovery._held`; `matched.exclusive_execution(state=...)`) | `test_recovery_refuses_while_an_execution_holds_the_lock` (the A11 scenario: the CLI and the function refuse, the claim stays open, and the live run completes and qualifies); `test_recovery_refuses_a_store_bound_to_another_ledger` |
| **P0, failed-response billing (1).** A preflight failed the pinned-route check with a $0.90 charge ready; it was never looked up, and the next model was sent and qualified | Billing comes from the ledger's response settlements; each model's billing is reconciled after its preflight, passed or failed, before any later request (`qualify.reconcile_billing`, `execute.require_billing_resolved`) | `test_a_failed_preflight_is_billed_before_the_next_model` (the A11 scenario: the $0.90 is booked, the ledger halts, no later model is sent); `test_a_failed_preflight_without_billing_evidence_blocks_further_requests` |
| **P0, failed-response billing (2).** A billed invalid-envelope response's record was delayed, and the route qualified after its D10 re-attempt | Every settled response stays unverified until reconciled or confirmed; unverified responses block further paid requests (including the re-attempt) and qualification (`SpendLedger.unverified_responses`, `confirm_billing`, `verify` events) | `test_a_failed_benchmark_response_before_a_successful_retry_needs_billing_evidence` (the A11 scenario: not qualified; a resume while still delayed sends nothing; after the record arrives the re-attempt runs and the route qualifies); `test_a_failed_benchmark_response_with_a_large_charge_halts`; `test_an_operator_can_resolve_billing_that_never_arrives_without_losing_charges`; `tests/invariants/test_i3_billing.py` (updated to the stricter rule) |
| **P1, restricted permissions.** Under umask 022 the restricted writer created a 0755 directory and 0644 report and lineage | Owner-only creation (0700 directories, 0600 files) in `runner/private.py`, used by the atomic writers, ledgers, the lock, snapshots, the interruption log, recovery quarantine, Stage 1 reports and `official.write_restricted` | `test_restricted_verification_outputs_are_owner_only` and `test_stage1_stores_exports_reports_and_ledgers_are_owner_only`, each under umask 022 and 000 (stores, exports, atomic writes, ledgers, marks, activation records, the lock, the report) |

The A11 audit's `check_spend_boundary.py` and `check_artifacts.py` now stop at their first execution with "not
activated": first activation is explicit by design. Their scenarios are ported above. `check_release_runbook.py` and
`verify_legacy.py` pass unchanged.

## Directly related checks

- **Previously verified invariants:** all of `tests/invariants/` (I1–I5) and the A8–A11 regression tests pass. The
  tests now activate their ledgers explicitly and, where billing is not under test, confirm a simulated provider's
  charges (`tests/support.confirm_booked`).
- **Frozen science:** no diff under `datasets/`, `protocol.json`, `revenuescope/grading/`, `schemas/` or the tool
  specifications since `0339344`. The audits' primary-fixture output is byte-identical to the archived base and the
  A10 and A11 candidates.
- **Runbook:** updated only for the fixes: the activation step, backing up state with outputs, recovery waiting for
  the process to exit, the billing-evidence stop, and sections 6e (missing ledger) and 6f (a record that never arrives).

## Remaining limits (documented, not addressed)

- A complete, consistent loss or rollback of the ledger, its mark and its activation record together cannot be detected
  locally, nor can deliberate edits of earlier journal lines; both are outside the local trust model.
- Gateway budgets are soft caps, and provider records can be delayed. A12 makes delay block further spending until
  the record arrives or an operator records a decision.

## Readiness after confirmation

| Gate | Verdict |
|---|---|
| Technical merge | Ready for the targeted confirmation; then owner reviews (Layla, Luc, shared contracts) and CI |
| Paid public Stage 1 | Technically ready once confirmed; blocked only on Alp's approvals ([STAGE1_RUNBOOK.md](STAGE1_RUNBOOK.md), section 1) |
| Confidential calibration, held-out evaluation | Unchanged: not ready (A11 review, section 7) |
| Official publication | Disabled |
