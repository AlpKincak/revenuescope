# A10 review package: targeted remediation of the independent A9 review

**For:** the targeted independent confirmation gate. This is not a request for another open-ended audit: please
confirm that each A9 finding below is closed by the stated change and its regression evidence.

**Branch:** `alp/v02-reporting-a8` (local only; not pushed or merged), on main `0339344`. A8: `8727e01`, `be9bd1c`,
`f0ab113`. A9: `25fcb8d`, `2ba936e`. A10: `bfc5cd0` (implementation) and the documentation commit that adds this
file. Decision record: [ADR-0007 amendment A10](../../decisions/ADR-0007.md).

**Not done, by instruction:** no push, merge or publication; no paid inference; no credential read; no provider
contacted; no confidential data or held-out outcome inspected; no methodological change adopted.

## 1. Approach

A10 implements the restricted execution model by **removing states rather than handling them**:

- paid inference runs locally only;
- one execution at a time (an exclusive lock);
- one paid path (`runner.execute`), behind one authorization (`runner.authority.authorize`) that is also used for
  reporting;
- every batch is bound to its approved plan, its stage and one durable ledger;
- managed paid execution is refused at every entry point;
- any uncertain spending or artifact state halts and needs audited manual reconciliation (`runner.recovery`);
- the official public label is written only by `analysis.official.publish`.

No distributed coordination, automatic recovery or generalized framework was added. The lower-level paid entry points
that the A9 reproductions exercised (`run_matched_batch(..., ledger=...)`, `official.execute_official`) no longer
exist.

## 2. Finding → remediation → regression evidence

Test files: `tests/analysis/test_official.py` (O), `tests/runner/test_a9_spending.py` (S),
`tests/runner/test_qualify.py` (Q), `tests/analysis/test_release.py` (R).

| A9 finding | Remediation (ADR-0007) | Regression evidence |
|---|---|---|
| **C1** The lower-level runner sent for a different one-cell plan under the full plan's approval | A10.1: the loop accepts a paid, calibration or evaluation plan only with an `Authorization` issued for that exact plan object; `run_matched_batch` runs unpaid verification plans only; the grid comes from the approved bytes | O `test_an_unapproved_plan_or_a_borrowed_approval_cannot_execute` (no request is sent via `execute`, `_run_batch` with another plan's authorization, or `run_matched_batch`) |
| **C1** Execution sent with a wrong ledger authorization, a stale grader and policy, and unregistered analysis settings | A10.1: `authorize` checks stage, plan, runner and batch-runner identities, policy, grader, analysis settings, ledger authorization and cap before any request | O `test_a_mismatched_approval_or_ledger_refuses_before_any_request` (7 cases; no request, no store) |
| **C1** Bind stage and manifest to the authorization and cap; the same gate for confidential calibration | A10.1: stage-specific approvals (`stage1`, `calibration`, `evaluation`); `spend-binding.json` carries stage and plan hash and is checked at reporting | O `test_confidential_calibration_is_gated_like_evaluation`, `test_an_approved_but_unregistered_design_is_refused`, `test_a_substituted_profile_or_altered_manifest_is_refused`; Q `test_stage1_needs_an_approval_for_the_ledger_it_spends_from` |
| **C2** A receipt with no checksum map and an explicit pending state was accepted | A10.2: complete receipt required (every file's checksum, final states, counts) | O `test_an_incomplete_receipt_is_refused`, `test_an_incomplete_batch_is_never_official` |
| **C2** Editing a classification to `model_generated` changed ambiguous first attempts from 1 to 0 | A10.2: classifications are recomputed from the stored evidence under the frozen policy | O `test_an_edited_classification_cannot_change_the_ambiguity_result` (1 ambiguous first attempt verified, then the edit is refused) |
| **C2** An unrelated prompt body behind an unchanged prompt hash passed | A10.2: the recorded body must hash to the prompt hash, which must equal the regenerated manifest's; answers, A tool calls and usage are checked against the row | O `test_altered_transcript_content_is_refused` (5 cases including `prompt-body`) |
| **C2** Bind accepted snapshots to independently preserved producer evidence | A10.2: the ledger records raw-row and transcript hashes when each attempt commits; the export must match one for one | O `test_any_edit_after_production_breaks_the_producer_evidence`; also `test_altered_scores_are_refused_by_trusted_re_execution`, `test_an_altered_raw_row_or_a_stale_receipt_is_refused`, `test_a_reattempt_without_a_verified_original_is_refused` |
| **C3** Settlement and halt were separate locked operations; a second send fit between them | A10.3: the discrepancy travels in the same `settle` event (ledger schema 3) | S `test_a_discrepancy_and_its_charge_are_one_atomic_ledger_event`, `test_a_billing_discrepancy_halts_the_batch_until_an_audited_resolution` |
| **C3** Stage 1 qualified a profile with $3.80 billed against $0.0003625 committed | A10.3: known gateway charges are reconciled into the ledger before further paid activity and before qualification; a discrepancy halts and fails `billing_reconciled` | Q `test_qualification_reconciles_known_gateway_charges_before_qualifying`, `test_stage1_qualifies_operable_models_and_reconciles_billing` |
| **C3** The managed callable accepted a real profile with an injected transport and no ledger | A10.4: refused at the callable, the bundle builder and the CLI | S `test_managed_execution_against_a_real_provider_is_refused_before_any_request` (callable with and without a transport; bundle builder) |
| **H2** Two concurrent resumes both sent and billed attempt 0 | A10.5: exclusive execution lock; claims before the first request | S `test_two_executions_never_run_at_once` (one request, `ExecutionBusy`) |
| **H2** A crash between raw row and transcript left the row "complete" and export failing | A10.5: transcript before row (the row commits); an open claim or a missing producer record halts execution and export; audited recovery | S `test_a_crash_between_transcript_and_row_halts_until_reconciled`, `test_a_crash_after_the_commit_but_before_the_producer_record_halts` |
| **H2** A refusal before the Stage 1 preflight kept no schedule or cell states | A10.5: schedule and ledger binding persisted before the preflight | S `test_stage1_persists_its_schedule_before_a_refused_preflight`; existing `test_stage1_resumes_into_a_new_snapshot_without_resending_its_preflight`, `test_an_interrupted_reattempt_is_pending_not_complete` |
| **H4** An arbitrary gateway balance string passed the public Stage 1 check | A10.6: credit values must be decimal; anything else is dropped | R `test_an_arbitrary_gateway_balance_string_never_reaches_the_public_stage1_file`; S `test_stage1_keeps_only_allowlisted_credit_fields` |
| **H4** Nested free text and the official label with an empty lineage passed | A10.6: typed projection (no free text); the official label only with the publish receipt | R `test_nested_free_text_is_dropped_and_an_unsupported_official_label_is_never_granted` (including a forged well-formed lineage); O `test_publish_writes_the_only_releasable_official_projection` |
| **H4** A JSON-escaped restricted identifier passed | A10.6: decoded strings and keys are scanned | R `test_a_json_escaped_restricted_identifier_is_caught` (value and key) |
| **H1** Resolved in A9 | unchanged | existing isolated-packaging tests pass |
| **H3 policy**, statistical supplement | Not adopted (instruction). Concise recommendations with timing | [A10_SCIENTIFIC_DECISIONS.md](A10_SCIENTIFIC_DECISIONS.md) |
| Minor: trailing blank lines in four documentation files | Removed | `git diff --check 0339344` is clean |

**The audit's own scripts.** `verify_official_boundary.py`, `verify_spending_boundary.py` and
`verify_approval_policy.py` stop at their first call into an entry point that A10 removed
(`official.approval_for`, `run_matched_batch(..., ledger=...)`, `official.load_protocol`). That is the intended effect of
the single paid path. Every scenario they reproduced is ported to the remaining path in the tests above.
`verify_legacy.py` passes unchanged. `verify_release_package.py` was not re-run, because it writes into the audit's
isolated virtual environment. Its three OPEN cases are reproduced exactly in R; its PASS cases are covered by the
packaging tests.

## 3. Acceptance checklist (A10 section 5)

| Standard | Met | Evidence |
|---|---|---|
| Authorization cannot be bypassed | **Yes**, through every supported entry point. Trust model: a local, non-adversarial operator. Code that imports private names (`authority._ISSUED`) is outside it, as is any code edit. An edit changes the runner identity that the approval pins; a borrowed plan still fails the reporting check (regenerated manifest, binding, producer evidence) | C1 rows above; the committed registry stays empty (O `test_the_committed_registry_approves_nothing_yet`) |
| Official results are reproducible from verified, complete artifacts | **Yes** | C2 rows; the frozen grader is re-executed in process; the lineage includes `ledger_id` |
| Spending is cumulative across interruptions and resumes | **Yes** | S `test_a_resume_cannot_switch_to_a_fresh_ledger_and_keeps_the_original_history` ($0.03 total after a raise and restart); recovery keeps every booked charge (`test_a_crash_between_transcript_and_row_halts_until_reconciled`: 2 requests booked) |
| Duplicate paid execution is prevented | **Yes**: an attempt is never re-sent silently. A re-send happens only after an audited `discard`, with both charges kept | S `test_two_executions_never_run_at_once`, crash tests |
| Ambiguous financial and artifact states halt safely | **Yes** | S atomic discrepancy, crash and halted-ledger tests; Q `test_an_uncertain_state_stops_stage1_instead_of_reading_as_a_billing_halt` |
| Confidential data cannot enter supported public release artifacts | **Yes** | R H4 tests; restricted-marker scan of the A10 diff: 2,372 markers checked, 0 hits (the one held-out-shaped string, `heldout_synthetic_037_t02`, is the audit's synthetic identifier) |
| Frozen methodology unchanged | **Yes** | no diff under `datasets/`, `protocol.json`, `revenuescope/grading/`, `schemas/` or the tool specifications since `0339344`; the audit's primary-fixture script (`compare_primary.py`) gives output byte-identical to both the archived base and the A8 candidate |
| All regression tests pass | **Yes** | 555 passed on Python 3.13 and on 3.11 (CI's version); `scripts/reproduce.sh`: every stored result reproduced; `revenuescope.data.validate`: 12 OK |

## 4. Verification run

```
uv run --locked --python 3.13 python -m pytest -q -rs     # 555 passed
uv run --locked --python 3.11 python -m pytest -q -rs     # 555 passed
bash scripts/reproduce.sh                                  # every stored result reproduced
python -m revenuescope.data.validate                       # 12 OK
git diff --check 0339344                                   # clean
```

Both pytest runs and `reproduce.sh` used `REVENUESCOPE_DATA_ROOT` and `REVENUESCOPE_EXPORT_ROOT` set to the worktree,
as in CI.

## 5. Other discoveries

| Class | Finding | Disposition |
|---|---|---|
| P1 | The Stage 1 CLI opened its ledger without a spending authorization, so every approved Stage 1 run would have been refused (fail-safe, but the planned run could not start), and it read the key and contacted the gateway before any approval check | Fixed (A10.7): `--authorization` is required with `--execute`; authorization is checked before the key is read |
| P1 | The approvals registry gained required fields (`stage`, `limit_usd`) without a schema change | Fixed: `revenuescope-evaluation-approvals-2`; still no entries |
| P2 | A ledger file created with a wrong authorization reference stays bound to it; a later correct run on the same path is refused | Deferred. Fail-safe: delete the empty ledger, or use a new path |
| P2 | Public model keys allow `[A-Za-z0-9._/-]`; a model ID containing `_` would be dropped from public projections | Deferred. Fail-closed; no shortlisted ID contains `_` |
| P2 | An interrupted A run restarts from turn 1, so pre-interruption work is paid twice | By design; budgeted as the interruption allowance ([BUDGET_AND_MODELS.md](BUDGET_AND_MODELS.md), section 5) |
| P2 | Gateway budgets are soft caps, and provider billing can differ from reported usage | Disclosed limitation, retained (ADR-0007 A9.3, A10.3) |

No P0 discovery.

## 6. Outstanding human decisions

**Scientific** (Alp with an independent statistical reviewer; [A10_SCIENTIFIC_DECISIONS.md](A10_SCIENTIFIC_DECISIONS.md)):
D1 Stage 1 policy (before Stage 1); D2 H3 table with B/C precedence and A continuation, and D3 the calibration stop
rule (before calibration, then frozen as a new policy ID and runner identity); D4 terminal sensitivity, D5 corrected
missingness bounds, D6 sparse and small-cluster intervals, D7 R1–R3 and R5–R8 including Holm rounding, D8 broader
simulation (before held-out execution).

**Operational** (Alp):
1. Verify the Vercel credit: balance, type, expiry, auto-reload off, no restrictions. Create a key with an API-key
   budget, saved to the key file. No credit is assumed to remain.
2. Choose the lineup and limits ([BUDGET_AND_MODELS.md](BUDGET_AND_MODELS.md)): minimum, preferred or optional; Stage 1
   at $12.50 ($1 / $4 / $7.50) as recommended, or the Phase 4 $10.
3. Add the Stage 1 approval entry (stage `stage1`, plan SHA-256, runner identities, policy, grader, analysis,
   spending authorization reference, `limit_usd`, `scope_limits`) by an approved change.
4. Confirm the Stage 1 settings (effort `high`, 32,768 output tokens, `caching: "auto"`, per-request ZDR) and what to
   do if ZDR is unavailable.
5. Before calibration: the receiving providers, ZDR requirements, Qwen (CN) and Anthropic inclusion, the transmission
   of confidential inputs, local execution, and the calibration budget from Stage 1 measurements.
6. Owner technical reviews: Layla (runner, packaging, CI), Luc (analysis and grading), all three (shared contracts).
7. Unchanged from earlier phases: human practitioner review, optional AI blind review, external backup copies and an
   offline key copy, licensing clearance.

## 7. Readiness

| Gate | Assessment | What remains |
|---|---|---|
| **Merge** | **Ready for targeted independent confirmation; not yet merge-ready** | Confirmation of section 2; owner reviews (Layla, Luc, shared contracts); CI on the pushed branch, after Alp approves a push |
| **Public Stage 1** | **Technically ready once confirmed; blocked on operational approvals** | Operational items 1–4; D1 (run under A8.7); the approval entry. No scientific decision beyond D1 is needed |
| **Calibration** | **Not ready** | Qualified Stage 1 profiles; D2 and D3 implemented as a new frozen policy (new policy ID, runner identity, regression tests for every row, including the D2b placeholder); a calibration plan and approval; operational item 5; the calibration budget measured from Stage 1 |
| **Held-out evaluation** | **Not ready** | Calibration complete and its stop rule applied; D4–D8 frozen; the canonical evaluation plan, runner and analysis versions approved with providers, ledger authorization and budget; a release under `analysis.official.publish` and `check_release` only |
