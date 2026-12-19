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
| `01-repository-audit.md:107` | Unresolved issue 2: the table "contradicts the dispatch code, its budget test and the Condition A operator guide" | Resolved: no contradiction. Replace with the open edge case in section 4 below, if an open item is wanted. |
| `README.md:19` | "The accepted ADR and runtime also disagree on charging malformed or unknown tool calls." | Remove, or say that the accounting was re-checked and is consistent (A8.6). |
| `06-research-roadmap.md:40` | Owner decision to "resolve the ADR/runtime discrepancy on charging malformed and unknown tools" | Replace with the A8.7 decision: classification of tool calls without a function name. |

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

## 4. Remaining edge cases

- **Tool call with no `function` object or `name` key:** it is a provider error, i.e. infrastructure: re-attempted
  once, then excluded.
- **Null, empty or non-string name:** charged as an unknown tool, i.e. a model outcome.
- **Why it is open:** the response metadata cannot establish who produced such a call. The classification policy is
  open as A8.7 and awaits Alp's approval (A8_REVIEW section 3).

## 5. The other finding (evidence completeness) was accurate

R0's account of the 0% evidence-complete rate is correct, and A8.1-A8.3 correct it:
- the frozen grader's `evidence_complete` is the primary metric;
- attribution's task-relevant completeness is supplementary;
- infrastructure runs are excluded;
- calls per exact success uses the registered divisor.

The R0 text may cite A8 as the resolution.
