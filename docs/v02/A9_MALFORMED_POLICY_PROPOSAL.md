# Malformed-response policy: proposed decision table (ADR-0007 A9, H3) — for approval, not implemented

**Status:** proposal. The runner still applies the approved A8.7 policy (`a8-tool-call-provenance-1`). A9 changed only
behaviour that A8.7 left undefined or that crashed:
- falsey non-list tool-call containers are now invalid envelopes;
- invalid Unicode is an invalid envelope instead of a crash;
- evidence hashing can no longer raise.

Nothing below takes effect until Alp approves it. It then needs a new policy ID, a new runner identity and a new
approval entry, and it must be frozen before held-out execution.

## 1. Principles

1. **Model failure, infrastructure failure and uncertain provenance stay distinct.** An event is a model failure only
   when the response shows a readable choice the model made. It is confirmed infrastructure only when no model output
   was received. Everything in between is ambiguous.
2. **No repair.** Names are matched exactly, with no trimming, case folding, Unicode normalisation or namespace
   stripping. This follows the Condition A rule that malformed calls are never repaired.
3. **Automatic and frozen.** Classification uses only the response structure, before grading, and never outcomes.
4. **Same rule in every condition, with a contract-specific outcome.** B and C send no tools, so tool calls there are
   outside the contract.

## 2. Decision table

"Ambiguous" means ambiguous infrastructure: status `provider_error`, code `malformed_tool_call` (or a new
`malformed_response` code), one D10 re-attempt, and inclusion in the ambiguity sensitivity analysis.

| # | Response shape | A8.7 today | Proposed | Rationale |
|---|---|---|---|---|
| 1 | No response, transport error, timeout, HTTP error, unparseable body, missing `choices` or `message` | confirmed infrastructure | confirmed infrastructure (unchanged) | No model output was received |
| 2 | Tool-call entry not an object; `function` missing or not an object; name missing, null or not a string; name empty or whitespace-only | ambiguous | ambiguous (unchanged; whitespace-only now named) | Unreadable: no tool choice can be read |
| 3 | Name is a non-empty string that is not an offered tool: unknown words, more than 64 characters, `functions.search_crm`, `crm:search`, `crm/search`, non-ASCII (`café`), inner spaces, trailing newline | ambiguous when outside `[A-Za-z0-9_-]{1,64}`; `unknown_tool` otherwise | **ordinary `unknown_tool` (ADR-0006):** charged against the budget, not executed, run continues; evidence stored, bounded | A readable wrong tool choice. The syntax rule could not establish who wrote the name, and it made namespaced names exclusions |
| 4 | Arguments missing, not JSON or off-schema | `invalid_tool_arguments` (ADR-0006) | unchanged | Readable call, wrong arguments |
| 5 | `tool_calls` present but not a list (including `0`, `""`, `{}`, `false`) | invalid envelope, confirmed infrastructure (A9) | ambiguous | Message-level corruption; the provenance is unknown, like row 2 |
| 6 | Assistant `content` neither text nor null (for example a list of parts or a number) | confirmed infrastructure ("non-text completion content") | ambiguous | Message-level corruption; often an adapter shape, but not provably |
| 7 | Text anywhere in the message that is not valid Unicode (unpaired surrogate) | invalid envelope, confirmed infrastructure (A9) | ambiguous | A model token stream cannot produce it, but an adapter or transport can; unknown |
| 8 | Several defects in one response (rows 2, 5, 6, 7 together, or several bad entries) | first check wins: row 6 before row 2, so it counts as confirmed infrastructure and escapes the sensitivity analysis | **every defect recorded; ambiguous if any message-level defect (rows 2, 5, 6, 7) exists**; confirmed infrastructure only for row 1 | One response gets one classification, independent of check order |
| 9 | Condition A: valid calls mixed with unreadable entries (row 2) | whole response rejected; valid calls never run; ambiguous | unchanged: whole response rejected and ambiguous; valid entries recorded in the evidence | Executing part of a corrupted response would make the attempt depend on a provider's partial parse |
| 10 | Condition A: valid calls mixed with unknown names (row 3) | the unknown name made the whole response ambiguous when outside the pattern | all calls dispatched in order: valid calls run, unknown names are charged as `unknown_tool` | Readable choices, accounted for as ADR-0006 specifies |
| 11 | B or C: tool calls (readable or not) alongside usable text | readable calls ignored and text graded; unreadable calls end the attempt as ambiguous | **tool calls ignored for the outcome:** text graded as usual, calls recorded in the evidence (count and defect codes) | Tools are not offered in B and C, so calls are outside the contract and should not decide the outcome or exclude a usable answer |
| 12 | B or C: tool calls and no usable text | `invalid_output` for readable calls; ambiguous for unreadable ones | `invalid_output` (ADR-0005: no parseable answer), calls recorded | The answer is the text; its absence is a model failure |
| 13 | Missing or duplicate tool-call IDs | IDs synthesised (`call_<index>`) | unchanged; duplicates recorded in the evidence | Does not affect what the model chose |

The model-generated confirmation rule stays empty: no rule is adopted that would confirm a row 2 or row 5–8 event as
model-generated. A provider-specific rule could be added from Stage 1 or calibration evidence by an approved amendment
before held-out execution.

## 3. Effects on eligibility, retry exposure and comparisons

- **Fewer exclusions from readable names (row 3).** A route that emits namespaced or otherwise non-conforming names
  would now record model failures, not ambiguous retries and exclusions. Under A8.7 such a route could get extra
  attempts and have unresolved cases excluded. That can inflate its conditional accuracy when the excluded cases are
  failures, or lose correct turns. The direction is empirical. Row 3 removes the mechanism for readable names.
- **More ambiguity from message-level corruption (rows 5–8).** These become ambiguous instead of confirmed
  infrastructure, so the ambiguity sensitivity covers them. They are expected to be rare, but no live frequency
  evidence exists yet.
- **B and C no longer exposed (rows 11–12).** An unsolicited tool call can no longer exclude a usable B or C answer,
  so the A versus B/C contrasts are not distorted by a mechanism that only tool-offering requests trigger.
- **A remains more exposed than B and C.** Only A offers tools. Identical code does not mean identical exposure, so
  ambiguity counts are reported per model, condition and route, and every paired comparison has the sensitivity
  analysis beside it.
- **Retry exposure.** Each ambiguous event uses the cell's single D10 re-attempt. A route with more ambiguous events
  gets more re-attempts, which is why rows 3 and 11 matter for balance.

## 4. Stop rules and freeze, proposed with the table

1. **Stage 1:** any ambiguous event on a route fails the `no_malformed_tool_calls` check (implemented). The route is
   investigated before calibration.
2. **Calibration:** if ambiguous events exceed 1% of a model's cells, or occur in more than one world, the profile is
   disqualified for evaluation, or its route is changed and recalibrated. This happens before evaluation, never after.
3. **Second sensitivity:** add a pre-specified sensitivity for ambiguous *terminal* attempts (an ambiguous re-attempt
   after a confirmed infrastructure first attempt), counted as model failures. Today it stays excluded in both
   analyses (A9 review L1).
4. **Freeze:** the approved table becomes policy `a9-response-provenance-2` with a new runner identity, a new approval
   entry and regression tests for every row, before any held-out execution.

## 5. Decisions requested

1. Approve rows 3, 5–8 and 10–12 as proposed, or keep the A8.7 behaviour for any of them.
2. Approve the calibration stop rule (1%, or more than one world) and the second sensitivity.
3. Confirm "no repair" (exact names, no normalisation).
