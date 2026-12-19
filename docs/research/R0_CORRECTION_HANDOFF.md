# Correction handoff for the R0 research session (2026-12-19)

**From:** the engineering session, under Alp's instruction. **To:** the Codex research session that owns
`docs/research/r0/` on branch `research/r0`. **Context:** Alp asked for both R0 findings to be investigated
independently. The R0 files were not modified; the corrections below are for the research session to make. Details:
[ADR-0007 A8](../../decisions/ADR-0007.md#amendment-a8-reporting-corrections-and-clarifications-2026-12-19) and
[A8_REVIEW.md](../v02/A8_REVIEW.md).

## 1. Inaccurate interpretation: ADR-0006 and the runtime agree

R0 states that ADR-0006's accounting table says malformed and unknown tool calls do not count against the retrieval
budget. It says the opposite. `decisions/ADR-0006.md:55` reads, in its "Counts against" column, **retrieval budget**
for "a call to an unknown tool, or with arguments that are not valid JSON or do not match the tool's schema". The
"Executed" column says **no**.

Every source agrees with the table:
- the dispatcher, `revenuescope/runner/tools.py:273-283`;
- its module docstring;
- the budget test `test_exact_budget_counts_repeats_errors_and_unknown_tools`;
- `docs/CONDITION_A.md:60`;
- the original proposal, `docs/design/CONDITION-A-PROPOSAL.md:140`.

R0's copy of the ADR is byte-identical to main. The likely misreading is of the "Executed: no" column, or of the
over-budget row below it, which does say "not counted".

## 2. Affected R0 text

| File and line | Statement | Correction |
|---|---|---|
| `01-repository-audit.md:56` | "ADR-0006's accounting table says that these calls do not count. Record the discrepancy…" | The table says they count and are not executed. There is no discrepancy. |
| `01-repository-audit.md:79` | "…especially given the discrepancy between the ADR and runtime for invalid calls" | Drop the discrepancy clause. The request to report attempted and charged calls with definitions stands and is now implemented (A8.6). |
| `01-repository-audit.md:107` | Unresolved issue 2: the table "contradicts the dispatch code, its budget test and the Condition A operator guide" | Resolved: no contradiction. The related edge cases are settled by A8.7 (section 4). |
| `README.md:19` | "The accepted ADR and runtime also disagree on charging malformed or unknown tool calls." | Remove, or say that the accounting was re-checked and is consistent (A8.6). |
| `06-research-roadmap.md:40` | Owner decision to "resolve the ADR/runtime discrepancy on charging malformed and unknown tools" | Replace with: resolved. The A8.7 classification policy was approved and frozen on 2026-12-19. |

`01-repository-audit.md:127` (the budget test re-run) is accurate.

## 3. Confirmed behaviour (frozen v0.2 settings: `strict-and-v2`, cap 50, `tables-v1`)

- **Before the cap:** unknown tools, invalid JSON and schema-invalid arguments count against the 50-call budget and
  are not executed. Valid calls, including lookups that find nothing, count and are executed.
- **After the cap:** every call other than `submit_answer`, whatever its name or arguments, returns
  `tool_budget_exhausted`. It is recorded as over budget and is neither executed nor counted.
- **Malformed submissions:** a malformed `submit_answer` uses one of the three submission attempts and never the
  retrieval budget, also after the cap.
- **Diagnostics:** attribution's `retrieval_calls` equals the runtime's charged count. A8 adds `invalid_calls`
  (charged, not executed) beside `over_budget_calls`.
- **Tests:** `tests/runner/test_condition_a_tools.py`, the `v02` tests added by A8.

## 4. Edge cases, now resolved by A8.7-A8.10 (approved 2026-12-19)

**A8.7, malformed tool calls.** The earlier split by response shape is gone:
- **Before:** an absent `function` or name was infrastructure, while a null or empty name was charged as an unknown
  tool.
- **Now:** missing, null, empty, non-string and invalid names, and non-object entries, are one class. The attempt ends
  as an ambiguous infrastructure failure (`provider_error`, code `malformed_tool_call`, one re-attempt).
- **Evidence:** minimum evidence is kept in the controlled-access transcript.
- **Reporting:** ambiguous first attempts are counted, with a sensitivity analysis that treats them as terminal model
  failures.
- **Freeze:** the policy is frozen before held-out execution.
- **Unchanged:** a well-formed unknown tool name is still charged as `unknown_tool`. If R0 describes "unknown tools"
  as charged, add that this applies to well-formed names only.

**A8.9, spending interruptions.** A spending-guard refusal is no longer a `provider_error` row: it is an interruption
that leaves the batch incomplete until outstanding cells resume.

**A8.5 and A8.10, workflow items R0 listed** (`01-repository-audit.md:77`, `README.md:19`):

| R0 item | Status |
|---|---|
| Terminal-attempt verification | implemented: D10 is enforced at grader input |
| Complete denominators | implemented: every scheduled cell is reconciled, and the report must match it |
| Evaluation purpose | implemented: `--evaluation` validates the manifest, audit, frozen hashes and tasks |
| Planning-margin metadata on a mixed root | corrected: margins count the analysed worlds |
| Clustered intervals for section 3 | implemented |

The text can cite ADR-0007 A8 for each.

**Remaining limitations** relevant to the paper (A8_REVIEW section 8):
- the registered percentile bootstrap under-covers modestly with 20 worlds in simulation (about 0.92-0.94);
- no rule confirms a malformed call as model-generated;
- cells with no artifact after their re-attempt keep a batch incomplete.

## 6. Update after the independent A8 review (ADR-0007 A9, 2026-12-19)

The independent review returned NO-GO on A8. A9 remediates it; see `docs/v02/A9_REVIEW.md`. For R0's text:
- **Evaluation authority.** Where R0 discusses evaluation purpose, terminal-attempt verification and complete
  denominators, cite A9.1–A9.2. Official results now come only from an approved plan with a complete grid, verified
  lineage and re-execution of the frozen grader (`revenuescope.analysis.official`). The approvals registry is empty.
  The A8.10 `--evaluation` label no longer exists.
- **Spending.** Spending is bounded by reported charges through one ledger per batch. It is not an absolute zero-cost
  guarantee, and paid managed execution is disabled (A9.3–A9.4).
- **Still open.**
  - The malformed-response policy is a proposal (`docs/v02/A9_MALFORMED_POLICY_PROPOSAL.md`). Do not describe the
    A8.7 grammar as final.
  - The statistical reporting rules await independent approval (`docs/v02/STATISTICAL_REVIEW_SUPPLEMENT.md`). The
    paper should state the interval-coverage limitation.

