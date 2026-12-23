# A13 report: closure of the four A12 findings

**Status: confirmed on 2026-12-23** at commit `9aed3ba` by an independent Claude session (`a13-audit.md`): all four
findings fixed, no P0 or P1, five P2 items. That is the same model family as the author, so the owner reviews remain the
fully independent check. Later commits on the branch change documentation only.

Branch `alp/v02-reporting-a8`; reviewed A12 head `1e42e8b`. Decision record:
[ADR-0007 amendment A13](../../decisions/ADR-0007.md). Findings: the A12 confirmation report, `a12-audit.md`.

Nothing was pushed, merged or published; no credential was read; no paid inference ran.

Tests are in `tests/invariants/test_a13_closure.py`. They cover classes of cases, not only the reported instances.

| A12 finding | Fix | Evidence |
|---|---|---|
| **P1-1.** A delayed record for model 2 or 3 blocked every rerun | `qualify.run` reconciles the whole authorization before its first model | `test_a_delayed_record_of_any_model_resolves_on_rerun` (each model), `test_a_late_record_with_a_large_charge_halts_before_anything_is_sent` |
| **P1-2.** A crash between the journal and the mark made an intact ledger look lost | `SpendLedger._update_mark` recounts from the journal; `_append` rolls back a failed write; `private._publish` publishes whole files | `test_a_failure_between_the_journal_and_its_mark_leaves_the_ledger_usable` (every write x process loss, Ctrl-C, full disk), `test_a_failed_journal_append_leaves_no_partial_line`, `test_an_append_never_moves_the_mark_over_a_truncated_journal`, `test_stage1_recovers_after_a_crash_between_the_two_writes` |
| **P1-3.** `activate` created a fresh ledger although a mark survived | `SpendLedger.activate` accepts only the files an interrupted activation leaves; `history_problems` messages corrected | `test_no_partial_loss_can_start_a_fresh_ledger` (every partial loss), `test_an_activation_stopped_at_any_write_can_be_completed` |
| **P1-4.** Timeouts, 502s and truncated bodies were never marked unresolved | `SpendLedger._unresolved`: every request except never-billed refusals; `confirm_billing` also settles crashed requests | `test_a_transport_failure_needs_billing_evidence`, `test_a_preflight_timeout_blocks_and_a_never_billed_refusal_does_not`, `test_a_request_a_crash_interrupted_needs_evidence_after_its_discard`, `test_only_never_billed_refusals_are_exempt` |

**The tests detect the defects:** against the A12 source, 33 of the 40 fail; the other 7 cover behaviour that was already
correct.

**The reviewer's own scripts**, rerun unchanged except for one renamed method (`unverified_responses` is now
`unresolved_billing`), show the four scenarios closed. Two outcomes differ by design: after a crash during a request, the
operator also records that request's charge; and the three-file loss is still undetected (documented).

**One operational cost:** a single timeout or 5xx now stops Stage 1 until an operator records a decision, because no
provider record can be looked up for it.

The confirmation's P2 items: torn journal line, activation message, disk error during a preflight, recovery order and
truncated chunked responses. All five are covered by the runbook (section 6) rather than by code, so the confirmed code
stays unchanged.

Verification results are in the commit message. Deferred P2 items are listed in the ADR; two of them (checks between
requests, and automatic charge lookup outside Stage 1) must be closed before calibration.
