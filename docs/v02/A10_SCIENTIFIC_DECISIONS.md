# Scientific decisions requested before Stage 1, calibration and held-out evaluation (ADR-0007 A10)

**Status:** recommendations for decision by Alp and an independent statistical reviewer. **Nothing here is adopted
or implemented.** The frozen dataset, answer keys, grader, protocol and registered primary estimators are unchanged,
and the runner still applies the approved A8.7 tool-call policy (`a8-tool-call-provenance-1`). Each recommendation
gives the options, the recommended one and when the decision is needed. A10 changed no methodology; the registered
primary output is byte-identical to the archived base (A10 review, section 4).

Sources: [A9_MALFORMED_POLICY_PROPOSAL.md](A9_MALFORMED_POLICY_PROPOSAL.md) (H3),
[STATISTICAL_REVIEW_SUPPLEMENT.md](STATISTICAL_REVIEW_SUPPLEMENT.md) (R1–R14), and the independent A9 review's
refinements of both.

## Timing at a glance

| Decision | Before public Stage 1 | Before calibration | Before held-out execution |
|---|---|---|---|
| D1. Tool-call policy for Stage 1 (keep A8.7 for the smoke) | **needed** | | |
| D2. H3 decision table, including B/C precedence (D2a) and A continuation (D2b) | | **needed** (frozen: new policy ID, runner identity, approval) | frozen, unchanged |
| D3. Calibration stop rule (distinct cells, exposure denominator) | | **needed** | |
| D4. Terminal-attempt sensitivity and how it is used | | recommended | **needed** (frozen) |
| D5. Corrected paired missingness bounds (R4) | | | **needed** |
| D6. Sparse and small-cluster intervals (R9–R14) | | | **needed** |
| D7. Remaining reporting rules (R1–R3, R5–R8) and the Holm rounding question | | | **needed** |
| D8. Whether a broader simulation is required first | | | **needed** |

None of D5–D8 blocks code merge, Stage 1 or calibration: calibration qualifies routes on operability and stop rules,
not on comparisons.

## D1. Stage 1 policy

**Recommendation:** run Stage 1 under the current A8.7 policy with its existing check (any malformed tool call on a
route fails `no_malformed_tool_calls`, P5), adopted expressly for this public operability smoke. Stage 1 uses only
public development data and produces no evaluation result, so a later policy change does not invalidate it; it
supplies the first live evidence on rows 3 and 5–8 below.

## D2. H3 malformed-response decision table

**Recommendation:** approve the proposal's rows as written (readable unknown names become ordinary `unknown_tool`;
message-level corruption becomes ambiguous; B/C tool calls do not decide the outcome; no repair, exact names), with the
two specifications the audit asked for.

### D2a. Precedence in B and C when the text is absent or corrupt and the tool-call data are also malformed

One classification per response, independent of check order, applied in this order:

1. No model output received (transport error, timeout, HTTP error, unparseable body, missing `choices` or
   `message`): **confirmed infrastructure**.
2. Any message-level defect (rows 5–7: `tool_calls` not a list, content neither text nor null, text that is not valid
   Unicode): **ambiguous**, in every condition.
3. B/C with usable text (a parseable ADR-0005 envelope): **graded as usual**; any tool calls are recorded, not used.
4. B/C with text present but not a usable answer (readable text that does not parse): **`invalid_output`**, a model
   failure, whatever the tool calls look like. The text is a readable choice.
5. B/C with no text and only readable tool calls: **`invalid_output`** (proposal row 12).
6. B/C with no text and at least one unreadable tool-call entry (row 2): **ambiguous**. Nothing readable shows what
   the model chose.

Option B (simpler): treat every B/C response without usable text as `invalid_output`, including case 6. Fewer
exclusions, but possible adapter corruption would count as a model failure. **Recommended: the six-step order above**,
because it follows principle 1 (a model failure needs a readable choice).

### D2b. How Condition A continues after a readable but provider-invalid name

The runner replays the model's assistant turn in the next request exactly as received
(`revenuescope/runner/tool_client.py`, the `history` message). Many providers reject tool-call names outside
`[A-Za-z0-9_-]{1,64}` in request history. Under row 3, a name such as `functions.search_crm` or `café` would therefore
be charged as `unknown_tool` and then make the next request fail as a provider error: the infrastructure exclusion row 3
was meant to remove would come back.

Options:
- **A. Replay exactly** (today). Faithful, but it recreates the exclusion on strict providers.
- **B. Replay with a fixed placeholder.** In request history only, an out-of-pattern name is replaced by one reserved
  name that is valid and not an offered tool (for example `unoffered_tool`), and the tool result says that the
  requested name is not an offered tool. The exact original is kept in the restricted transcript. The model's choice
  is not mapped to a real tool, so this is not a repair. The transformation is deterministic and the same for every
  model.
- **C. End the run at the first out-of-pattern name** as a model failure. No exclusion, but it is harsher than
  ADR-0006, which lets a run continue after an unknown tool.

**Recommended: B**, tested prospectively before calibration: a regression test for every row-3 name in the audit's
matrix, plus Stage 1 evidence of whether each pinned provider accepts the placeholder. The placeholder name and the
result text become part of the frozen policy (`a9-response-provenance-2`).

## D3. Calibration stop rule

The proposal said "more than 1% of a model's cells, or more than one world". **Recommended wording:**

- **Unit:** distinct planned cells with at least one ambiguous attempt (first or re-attempt). Events are not counted,
  so a single cell cannot trigger the rule twice.
- **Exposure denominator:** the model's planned calibration cells (108). The rate for A alone (affected A cells / 36)
  is reported beside it, because only A offers tools.
- **Rule:** a model is disqualified for evaluation, or its route is changed and recalibrated, if 2 or more of its 108
  cells are affected, or the affected cells lie in 2 or more worlds. With 108 cells, "more than 1%" means at least 2
  cells; the rule says so directly.
- **Timing:** decided before calibration, applied after calibration and before evaluation, never after evaluation.

## D4. Terminal-attempt sensitivity

Today an ambiguous re-attempt that follows a confirmed-infrastructure first attempt is excluded in both the primary
analysis and the ambiguity sensitivity (A9 review L1). **Recommended:**

- Add a second pre-specified sensitivity that counts those terminal attempts as model failures.
- Report both sensitivities beside every primary result.
- Decide their use in advance: the primary result stays the headline. Any comparison whose conclusion changes under
  either sensitivity (direction, or significance after Holm) is labelled "provenance-sensitive" and is not described
  as a finding without that label.
- Freeze this before held-out execution.

## D5. Corrected paired missingness bounds (R4)

R4 as written would fill both arms with the same outcome. As the audit showed, that can give [0, 0] when the paired
difference can range from −0.5 to +0.5. **Recommended:**

- **Common grid:** the planned matched cells of the two arms (every task × repetition both arms planned). Excluded
  cells are imputed on this grid; the registered task-weighted estimator is then applied unchanged.
- **Paired bounds by opposite-arm imputation:** lower bound = arm X's excluded cells as failures and arm Y's as
  successes; upper bound = X's as successes and Y's as failures.
- **Single-arm rates:** keep R4's bounds (all failures, all successes), with the share of cells excluded.
- **Label:** "worst-case bounds under arbitrary missingness". They are not confidence intervals and carry no sampling
  claim.

## D6. Sparse and small-cluster intervals (R9–R14)

The supplement's simulation (2,000 resamples) reproduced balanced coverage of 94.7%, 94.3% and 91.5% for exact scope,
calls per exact success and the all-three share. In the rare-success process, 582 of 600 all-three intervals were
[0, 0]. **Recommended:**

- **R9:** keep the registered percentile interval as primary, with the explicit limitation (possible under-coverage of
  a few points for ratio and pooled-share estimators with about 20 worlds) in every report.
- **R10, revised:** a cluster-level t interval on the world means with **df = contributing worlds − 1** (not a fixed
  19), labelled as the **equally weighted world estimand**, distinct from the task-weighted primary effect. Report a
  disagreement about whether zero is included.
- **R11:** adopt no BCa or bootstrap-t interval without the broader simulation (D8).
- **R12, revised:** when every world has the same value, report the point estimate and label the interval
  "degenerate". The count of worlds with any success may be reported as a descriptive count. It is a different, binary
  world-level endpoint, so no Clopper–Pearson interval is presented as an interval for the rate. Option: show one,
  labelled with that endpoint and its assumption (worlds as independent Bernoulli units).
- **R13:** keep (fewer than 5 contributing worlds, or more than 10% undefined resamples: report with a "not
  interpretable" label).
- **R14:** keep (report the number of worlds with a complete all-three success; when it is zero, "no complete success
  observed", never a [0, 0] interval as evidence of zero).

## D7. Remaining reporting rules

- **R1, R2, R6, R7, R8:** adopt as written. They are reporting additions and labels; no estimator changes.
- **R3, Holm rounding:** the code rounds raw p-values before the Holm adjustment, which can change adjusted values in
  the fourth decimal. **Recommended:** record the fix (Holm on unrounded p-values, rounding only for display) as an
  implementation correction to the registered method, approved by the reviewer, not as a deviation.
- **R5, revised:** label "incomplete coverage" when more than 5% of a model and condition's planned cells are excluded
  after re-attempts, or when **at least 3** excluded cells exist and more than half of them are in one family. Without
  the minimum, a single exclusion is 100% concentration. Option: accept that a single exclusion triggers the label.
- Any change to Holm families, unequal-support handling, no-overlap handling or interval conventions beyond the above
  needs reviewer and Alp approval.

## D8. Broader simulation

**Recommended:** not required before held-out execution if D6 is adopted as above, because no alternative interval is
introduced. It is required before any alternative interval (R11) is adopted, under family strata, persistent task
effects, paired conditions and informative missingness.
