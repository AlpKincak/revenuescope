# Condition A (search): design proposal, revision 2

- **Status:** revision 2, **approved 2026-12-17**. The decisions are recorded in
  [ADR-0006](../../decisions/ADR-0006.md), which takes precedence over this document where they differ (D5 is fixed at
  30; D15 and the D16 values remain unresolved). No paid model run is authorized. Revision 1 remains in the Git
  history.
- **Governance:** Alp is the primary developer and decision-maker. Accepted decisions will be recorded in one ADR
  (proposed: ADR-0006) approved by Alp. Layla's approval is not an architectural gate. Licensing and privacy decisions
  that affect a contributor still need that contributor's clearance.
- **Based on:** `main` at `4d48e34`, with dataset v0.1.1 (`6013b4d`) and the grader frozen at `6937432`. The dataset,
  answer keys, task definitions, grader, scoring rules and historical results are unchanged by this proposal, and no
  gold annotation is added.
- **Labels:** **[E]** = already established by the roadmap (`docs/ROADMAP_V3.md`), the playbook
  (`docs/PARALLEL_WORKFLOW.md`), the contract or an ADR. **[Dn]** = a decision in the matrix in §18.
- **Evidence:** every number comes from two scripts in `docs/design/condition-a/`. Both are analysis only: they search
  model-visible records, read private files only to score or classify, and make no model calls.
  - `search_probe.py` reproduces revision 1's numbers.
  - `reachability.py` produces everything new in this revision, plus `ROUTES.md`: two visible-information routes for
    each of the 33 pilot and held-out tasks.

## What changed since revision 1

1. **Reachability investigated task by task (§7).** In all 33 pilot and held-out tasks, every annotated evidence record
   can be reached from visible information alone, under every search design examined. The six "incomplete" crawler
   cases are not inaccessible evidence. Each is a deliberate look-alike distractor that the annotation lists only
   because evidence sets include the whole candidate universe.
2. **Search alternatives compared (§6).** The conjunctive search is kept for realism and predictability, not difficulty.
   Revision 1 implied it would limit retrieval, and it does not.
3. **Budget re-analyzed (§8).** With no access to the answers, an agent using the proposed conjunctive search retrieves
   88–96% of a world within 20 calls (median 91%). The other designs make this cheaper still: under the current search
   a pasted objective returns 78–100% of a world in 4–5 calls, and type search lists every record in 15. No budget can force selective retrieval at this world size without also
   cutting off careful, targeted agents. The recommended rule gives 30 calls and openly permits near-total retrieval.
   How selectively an agent searches becomes something we *measure*, not something we enforce.
4. **World size named as the principal limitation (§9).** This revision separates what Condition A can show on the
   existing dataset from what needs a future, larger dataset.
5. **Comparable A/B/C protocol for the comprehensive evaluation (§14),** with per-model inference profiles (§11).
6. **Evidence metrics and failure attribution (§12).** The historical metric is kept. Task-relevant metrics are derived
   without any new annotation, and the six failure categories use only observable evidence.
7. **The decision matrix records approvals already given (§18),** and the unresolved decisions are listed in §19.

## 0. Summary

**The current search makes A nearly identical to B.** It matches any query word, indexes field names and returns up to
50 results, so pasting the objective retrieves a complete minimal evidence set on 20 of 24 held-out tasks in 4 to 5
calls. The proposed conjunctive search (every query word must match; titles, text and field values indexed) is more
realistic and removes that artifact.

**But the conjunctive search does not make retrieval scarce.** The worlds hold only 24 to 35 records. Broad words that
appear in the objective or in returned records ("open", "2026", "signed") act like listing commands, and a key-blind
agent retrieves 91% of a typical world within 20 calls.

**The principal limitation is world size, not search design.** On the existing dataset, Condition A can test whether
an agent assembles the evidence through tools, decides when it has enough, and applies the objective. It cannot test
retrieval under scarcity; that needs larger worlds (§9).

**Recommendations:**
- keep the roadmap's five tools with conjunctive search;
- fix the budget by a published rule (currently 30 calls), stated before any A output exists;
- measure retrieval selectivity rather than enforce it;
- run A, B and C comparably on the same endpoint with three repetitions;
- derive task-relevant evidence diagnostics without new annotations;
- attribute failures only from observable evidence.

## 1. The capability Condition A measures

**Intended capability** [E: roadmap §1, §7]. Starting from an objective and read-only tools, the agent finds the
records the objective makes relevant. It works out which names and IDs denote related entities and which relationships
matter for this objective, then selects the exact atomic financial records and their total.

**What the existing dataset can support (revised claim).** Because a world is small enough to retrieve almost entirely
(§8), A on v0.1.1 measures:
1. **Agentic evidence assembly:** whether the agent gathers what it needs through partial views returned by tools.
2. **Stopping:** whether it knows when it has enough.
3. **Scope selection:** whether it then selects the right records.

It does **not** measure discovery under retrieval scarcity. Results will be reported with that limitation, and the
A−B difference is read as the cost of working through tools in small worlds, not as a retrieval-scarcity effect.

**Not a retrieval benchmark.** The grade stays exact record scope and total [E: roadmap §8]. Retrieval matters only as
support for task-dependent scope, which is decided by the objective [E: roadmap §3].

## 2. How A differs from B and C

| | A: search | B: all raw records | C: facts-only oracle |
|---|---|---|---|
| What the model receives | objective, five tools, environment card | objective and every visible record | objective and every canonical fact (distractors included) |
| Record content | B's records, through tools only | all, in the prompt | none; facts instead |
| Must find evidence | yes | no | no |
| Must match identities and discover relationships | yes | yes | no |
| Must apply the objective | yes | yes | yes |
| Interaction | multi-turn tool calls, then one submission | one response | one response |
| Submission | identical schema, through `submit_answer` | identical schema, as text | identical schema, as text |

**[E]** A and B expose identical records, and the objective, response schema and settings are identical across
conditions (roadmap §7; ADR-0005).

**Comparable runs [D12, approved].** Historical B and C ran on a Modal endpoint that no longer exists. For the
comprehensive evaluation, A, B and C run for each model on the same endpoint, with the same inference profile (§11),
interleaved and in randomized order. Historical results stay unchanged as the hackathon record.

**[E] Interpretation is diagnostic, not causal** (roadmap §7, §10):
- **A worse than B:** the cost of working through tools.
- **B worse than C:** identity or relationship discovery.
- **Errors that persist in C:** application of the objective.

## 3. The simulated business applications

The applications are the existing read-only record stores; nothing new is invented [E: roadmap §6; contract §3].

| App | Record types (union of all worlds) |
|---|---|
| CRM | account, opportunity, renewal_opportunity |
| Slack | message |
| Finance | legal_entity, ownership_register, corporate_transaction, agreement, order_form, amendment, reseller_agreement, booking_draft, quote_draft, order_form_draft, purchase_order_draft |

Records reference each other only through local IDs in field values (for example `crm_account: "crm:acct_cih"`),
exactly as in B. **[D4]** There are no list, browse or count operations and no write access. Broad queries already
make listing cheap (§8), so this exclusion keeps the roadmap's interface rather than adding difficulty.

## 4. Agent tools: schemas and behavior

**[E]** The tool set and return shapes come from roadmap §6 and playbook §7.7. Feedback is schema-only, the first
accepted submission is final, and every returned record is logged (playbook §7.6, §7.7, RUN-02).

| Tool | Arguments | Returns | Errors |
|---|---|---|---|
| `search_crm`, `search_slack`, `search_finance` | `{query: string (1..512 chars), cursor: string or null}` | `{records, next_cursor, error}` | `invalid_query`, `invalid_cursor`, `tool_budget_exhausted`, `already_submitted` |
| `get_record` | `{app, record_id}` (exact ID lookup) | `{record, error}` | `record_not_found` (also for a wrong app), `tool_budget_exhausted`, `already_submitted` |
| `submit_answer` | `{answer}` per `schemas/submission.schema.json` | `{accepted, error, schema_errors}`, where `schema_errors` lists failing JSON paths only | `submission_attempts_exhausted`, `already_submitted` |

Behavior:
- **Deterministic and session-local.** Records are returned whole and unchanged, as the same JSON objects B shows.
- **[D3] Unseen IDs.** `get_record` accepts any visible ID. Fetching an ID that never appeared in an earlier result is
  allowed but tagged `unreferenced_fetch`, to make ID guessing visible.
- **[D7] Separate budgets.** Search and `get_record` calls count against the retrieval cap. `submit_answer` has its own
  cap of 3 attempts. After 3 rejected attempts the run ends as `invalid_output`.
- **[D8] Parallel tool calls** in one turn are executed in the order given, and each counts against the budget. Calls
  past the cap return `tool_budget_exhausted` without running. Where a provider cannot issue parallel calls, the run
  simply makes sequential calls; the protocol is identical either way.
- **Malformed tool calls** return `invalid_tool_arguments`, count as one retrieval call, and are never repaired.

## 5. Information accessibility and initial context

**[E]** Model-facing code reads only `visible/` (contract §4; AGENTS.md). The initial context, with its template hash
recorded in the manifest:
1. **The shared response block, byte-identical to B/C prompt v2** [E: ADR-0005].
2. **The existing A tool sentence.** **[D13]** Proposed addition: "Submit only once you are confident; the first
   accepted submission is final."
3. **[D4, D13] An environment card, identical for every task.** It gives:
   - the three apps and the record types above;
   - the fact that records reference each other by IDs such as `crm:acct_x`;
   - the matching rule: "a search returns records that contain every word of the query; field names are not searched".

   It gives no record counts and no completeness signal.
4. **The objective, unchanged** [E: contract §6].

**[E]** Each task runs in an independent session with no memory across tasks (roadmap §3).

## 6. Search: alternatives and recommendation

**Design constraints** (from your review): the search must be realistic, deterministic and independent of the correct
answer, and must not be tuned merely to stop retrieval.

**Variants compared** on the existing data. All of them include `get_record` for exact ID lookup, and every page of 10
results costs one call (at most 50 results per query).

| Variant | Matching | Realism | Every annotated record reachable from visible info | Gold-aware shortest route to a complete annotated set (held-out) | Key-blind calls to a complete annotated set | Key-blind calls to the whole world |
|---|---|---|---|---|---|---|
| **Current** | any query word; field names and values indexed; ranked by shared words | crude relevance: a pasted paragraph matches almost everything | 24/24 | 1–4 (median 2) | 2–12 (median 4) | 4–124 (median 10) |
| **Conjunctive (proposed)** | every query word must match; title, text and field values indexed; ordered by ID | how CRM, Slack and mail search treat multi-word queries | 24/24 | 1–6 (median 3) | 4–25 (median 7) | 7–120 (median 25) |
| **Conjunctive plus type search** | as above, and `record_type` searchable ("ownership register") | realistic; convenient | 24/24 | 1–4 (median 2) | 2–13 (median 12) | 15 (one query per type) |
| **Structured** | entity-name lookup (title contains phrase), exact field=value filters, `record_type` filter | realistic "related lists"; more tool surface | 24/24 | 2–5 (median 4) | 2–15 (median 12) | 15 (one filter per type) |

In the key-blind columns, the current and conjunctive designs use a frequency-driven strategy; the other two list one
record type at a time. The other key-blind baselines are in §8.

**Findings:**
- **Nothing is inaccessible** under any design.
- **Every design permits near-total retrieval cheaply.** Type search and type filters make it exact: 15 calls retrieve
  every record of every world.
- **Pagination barely matters at this size.** The largest app in any world has 20 records, so a broad query costs at
  most 2 pages. It matters only in larger worlds (§9).
- **Exact ID lookup and entity-name lookup** are both useful: IDs are how records reference each other, and names are
  how the objective names the target. Conjunctive free text already serves name lookup ("Cobalt", "Bayview MRI"),
  and `get_record` serves ID lookup.

**[D1] Recommendation: conjunctive free-text search plus exact ID lookup.** This is the roadmap's tool set, unchanged.
- **Why this design:**
  - It is the realistic default for application search.
  - It is easy to explain in one sentence of the environment card.
  - It is deterministic and independent of the answer.
  - It removes one artifact of the current design: a pasted paragraph no longer returns the whole world.
- **Not chosen to limit retrieval.** The analysis shows it does not limit retrieval.
- **Field names and `record_type` are not indexed**, because searching matches content, not schema labels. That also
  avoids accidental matches such as `account` matching every account.
- **Structured filters and type search are deferred.** They are realistic, but they widen the interface beyond the
  roadmap, and on small worlds they only make listing more convenient. They become important in larger worlds (§9).

**Query rules:**
- case-folded word tokens;
- duplicate tokens, one-character tokens and a published stop-word list (`a an and by for in of on or the to with`)
  are dropped from queries;
- ordered by `record_id`;
- page size 10, at most 50 results per query;
- opaque session-bound cursors [E: playbook §7.7];
- the policy is versioned (`strict-and-v1`), with its configuration hash recorded in every manifest.

## 7. Evidence reachability: the six cases and every task

### 7.1 The three categories

| Category | Held-out finding |
|---|---|
| Accessible, but not discovered by the revision 1 crawler | **6 tasks** (all of Cobalt and Ridgeway): one record each |
| Inaccessible through the proposed tools | **none** (in any of the 33 pilot and held-out tasks, under any design in §6) |
| Required by the annotation but not necessary to determine or justify the answer | the same 6 records, and every other "unrelated" annotated record: **25 of 277** minimal-set records in held-out tasks (9%) and 10 of 92 in pilot (11%) |

**How "not necessary" was established**, using private files at analysis time only:
1. **The relationship test.** A record is *unrelated* when neither of its parties is connected to the task's anchor
   companies by any ownership or reseller relationship, at any date.
2. **Membership is always positive.** Every task rule (36 of 36) requires positive membership in the anchor's group or
   channel. The five indirect-channel rules also require the end customer to be in the group. So an unrelated record
   can never be in scope for any task.
3. **No information content.** Unrelated records mention no connected entity, so they carry no information about the
   target's network.
4. **They are designed distractors.** All 13 distinct unrelated records are deliberate look-alikes:
   - twelve have names close to a target company: Cobalt Medical Supply, Granite State Paving, Harborview Capital,
     Kestrel Air Charter, Lumina Retail, Fennel & Co Brokerage, Tidewater Analytics, Helix Health Partners, Orionis
     Software, Quantum Freightworks;
   - the thirteenth is Brightwater Inns, a Kestrel-*branded* franchisee that Kestrel does not own.

   The annotation lists them because `sufficient_evidence_sets` include the whole eligible universe, which is right for
   B, where everything is visible.

The verdict: these records are unnecessary for a correct answer, but they are exactly the records that reveal
name-based over-inclusion. A's diagnostics track whether an agent retrieves them and whether it wrongly includes them
(§12).

### 7.2 The six cases

**Cobalt t01, t02, t03.** The missed record is `crm:opp_c07`, "Cobalt Medical Supply – Inventory Forecasting", an open
opportunity of Cobalt Medical Supply Co.
- **Why it is unrelated:** that company has no ownership link to Cobalt Health System, and its CRM parent is empty.
- **Why the crawler missed it:** its seeds were multi-word ("Cobalt Imaging", "Cobalt Health System"), and no Cobalt
  family record references this account.
- **How to reach it:** one call. `search_crm("Cobalt")` uses a brand word in the objective, and `search_crm("open")`
  also works.
- **Verdict:** accessible; not necessary; a designed name trap.
- **Task-relevant evidence route:** 7 calls. It searches "Cobalt" in each app, then the referenced accounts `acct_nic`,
  `acct_rbr` and `acct_cih`, then "Bayview MRI".

**Ridgeway t01, t02, t03.** The missed record is `finance:fd_fb_v1`, a signed order form of Fennel & Co Brokerage LLC.
- **Why it is unrelated:** the group's subsidiary is Fennel *Freight* Inc. (with Fennel Cold Chain), not Fennel & Co.
- **Why the crawler missed it:** it never references a Ridgeway entity, and its title ("MSA-FB-12 Order Form")
  contains no seed.
- **How to reach it:** one call. `search_finance("signed")` uses a word that appears in every Ridgeway objective.
- **Verdict:** accessible; not necessary; a designed name trap.
- **Task-relevant evidence route:** 4 calls. It searches "Ridgeway" in finance, then the legal-entity IDs `le_r3`,
  `le_r2` and `le_r4` found in the ownership register.

### 7.3 Every task has a visible-information route

`ROUTES.md` gives two routes for each pilot and held-out task (Atlas needs 5 calls). The key is used only to choose the
next step; an agent never sees it.
- **A targeted route** uses only entity-driven steps: names or brand words from the objective, titles of returned
  records, and record IDs seen in returned records.
- **A shortest route** may also use broad words from the objective or returned records.

Held-out results (per-task table in Appendix B):

| Route | Calls | Tasks |
|---|---|---|
| Targeted, task-relevant evidence | 2–10 (median 6) | 24/24 |
| Targeted, complete annotated set | 4–13 (median 7) | 24/24 |
| Shortest derivable, complete annotated set | 1–6 (median 3) | 24/24 |

For pilot, the targeted routes need 3–8 and 5–9 calls.

**[D2] Discoverability acceptance.** These checks become the acceptance test, rerun on the frozen implementation.
Every task must have both routes within half the retrieval cap. An automated checker confirms each step is derivable:
every query token appears in the objective or an earlier result, and every fetched ID appeared earlier.

## 8. Tool budget

### 8.1 Gold-aware feasibility versus key-blind retrieval

**Gold-aware feasibility** (§7.3) answers: can a competent agent reach the evidence? It uses the key only to pick among
derivable steps. The longest targeted route over all 36 tasks is **13** calls for a complete annotated set (Ridgeway)
and **10** for the task-relevant evidence (Tidewater).

**Key-blind baselines** never read a key. They answer: what can an agent get without deciding what is relevant?

| Key-blind baseline (conjunctive search, held-out) | Result |
|---|---|
| Name-and-reference crawler (names from the objective, follow every ID) | complete annotated set on 18/24 tasks, 33–63 calls |
| Frequency-driven enumeration (query the most common unqueried word in every app) | complete set on 23/24 tasks, 4–25 calls (median 7) |
| "Grab everything" sweep (broad words from the objective, then app ID prefixes, then frequent words) | complete set on 24/24 tasks, 3–19 calls (median 16) |

Share of a world retrieved by the sweep:

| Budget (calls) | 10 | 15 | 20 | 25 | 30 | 40 |
|---|---|---|---|---|---|---|
| Median share of the world retrieved | 74% | 79% | 91% | 96% | 96% | 98% |
| Tasks with a complete annotated set | 6/24 | 8/24 | 24/24 | 24/24 | 24/24 | 24/24 |

### 8.2 What this means

- **No budget separates selective from indiscriminate retrieval robustly.** A cap of 13 to 15 calls would sit between
  the optimal targeted route and this particular sweep. But it leaves no room for the detours real agents take, and the
  frequency-driven strategy is already cheaper than the targeted route on many tasks (median 7 calls).
- **A cap low enough to block indiscriminate retrieval blocks careful agents first.** Their failures would then be
  recorded as `budget_exhausted`, which is a confound, not a measurement.
- **The budget's job on this dataset is therefore twofold:**
  1. never be what fails a competent targeted agent;
  2. bound runaway cost.

  Selectivity is measured instead (§12): share of the world retrieved, unrelated records retrieved, calls used.

### 8.3 Recommended rule [D5]

**Retrieval cap = the larger of (3 × longest targeted route to task-relevant evidence) and (2 × longest targeted route
to a complete annotated set), over all 36 tasks, rounded up to a multiple of 5.**

| Item | Value |
|---|---|
| Current value | max(3 × 10, 2 × 13) = 30, which rounds to **30** |
| Recomputed | on the frozen implementation at step A2, before any A model output |
| What 30 permits | an indiscriminate agent can retrieve about 96% of a world; this is accepted and disclosed |
| Cost-sensitive alternative | 20 (2 × 10). Cheaper in the worst case, but only 1.5 × headroom on Ridgeway's complete annotated set |

Other limits:

| Limit | Proposal |
|---|---|
| Submission attempts | 3 (§4) |
| Model turns | retrieval cap + 10 |
| Per-response output tokens | from the model's inference profile (§11), identical in A, B and C |
| Cumulative tokens per run | set from calibration (step A9), per model; reaching it gives `budget_exhausted` |
| Time | 60 s per request; 900 s per run, adjusted to the Valkyrie sandbox limit |

## 9. World size: the principal limitation

**On the existing dataset (v0.1.1):**
- keep the worlds unchanged, so the historical B and C results and the planned comparable runs share one dataset;
- report A as evidence assembly through tools, with selectivity measured, not as retrieval under scarcity;
- treat the name-trap records as a built-in diagnostic: whether an agent retrieves them, and whether it includes them.
  This is the existing dataset's strongest test of entity reasoning in A;
- do not add records for A alone, which would break information parity with B.

**For a future dataset expansion (proposed v0.2; not part of this phase):**
- **Realistic background volume in all three apps,** such as other customers' accounts, opportunities and contracts, and
  routine Slack traffic. The aim is that broad queries hit the 50-result cap and indiscriminate enumeration costs far
  more than any reasonable budget, while targeted routes stay short. With roughly 300 or more records per app, a word
  like "open" returns only the first 50 matches, and the agent must narrow its search.
- **Generated deterministically from a seed, with an answer-independent generator,** audited so it adds volume rather
  than ambiguity. Roadmap §4 warns against difficulty from irrelevant volume; here the volume serves realism of the
  retrieval setting, not difficulty of the objective, and it applies to every condition.
- **B changes character.** At that size B becomes a long-context condition, possibly beyond some models' context, so
  the A/B contrast must be redesigned and B's feasibility judged per model.
- **Structured filters, type search and pagination become necessary for realism** (§6) and should be reconsidered then.
- **New held-out worlds, new keys, new runs of all conditions,** and a new dataset version. v0.1.1 results stay the
  comparison point.

## 10. Preventing answer leakage

**Existing guards** [E]:
- loaders read only `visible/` and `oracle/`;
- the validator rejects canonical IDs in visible files;
- `group_visible_records` rejects non-visible fields;
- the grader never imports the solver;
- model-facing code has no business-rule solver.

**Added guards, each with a test:**
1. The environment, loop and dispatcher import nothing from the grader, the solver, the validator or any `private/`
   reader. This is checked statically.
2. Matching and order depend only on public tokens and IDs. A property test permutes key files and checks that results
   are unchanged.
3. No correctness signal: schema paths only, no totals or match counts, opaque cursors.
4. An A bundle contains only the public task and that world's `visible/` files. This is checked by listing the bundle.
5. Tool descriptions, environment card and prompt template are identical across all tasks, with hashes frozen.
6. Fresh session and history per run; no trace or telemetry is returned to the model.
7. **Disclosed residual risk:** the answer keys are public on GitHub, so later models may have seen them. This affects
   all conditions equally and is reported.

## 11. Model-independent execution, provider compatibility and model-specific settings

**The harness-owned loop [D9, approved].** RevenueScope's own loop drives every model through OpenAI-compatible Chat
Completions with native function calling: `tools` holds the five schemas and `tool_choice` is `auto`.
- Tool results go back as `tool` messages containing the exact result JSON, serialized the way B serializes records.
- A model without native function calling is excluded from the matched comparison, and the exclusion is reported.
- **[D6]** A turn without a tool call or submission gets one fixed reminder; a second such turn ends the run as
  `invalid_output` (`no_submission`).

**Per-model inference profile [D16].** One profile per model, fixed before any held-out run and identical in A, B and
C for that model:

| Setting | Rule |
|---|---|
| Temperature | 0 where the provider accepts it; otherwise the provider default, recorded |
| Reasoning setting | one fixed value per model (for example a reasoning-effort level or thinking budget), the same across conditions; if a provider offers no control, its default is recorded |
| Per-response output limit (including reasoning tokens) | chosen on dev and pilot calibration only, never held-out, with a margin above the largest observed response. The stored diagnostics show why this must be per model: on the Helix pilot task in B, DeepSeek used about 700 output tokens, GLM-5.4 about 5,000–6,000, and Kimi K3.1 Pro 11,775 (it truncated at 8,192) |
| Context budget | A's cumulative context must fit the model's window with margin. The cumulative-token cap is set per model from calibration. B's prompt is about 2,000–3,000 tokens of records plus instructions, and C's oracle view is comparable |
| Reasoning content between turns | handled as the provider requires; some APIs require reasoning items to be returned with tool results. Logged, never counted as tool calls, documented per adapter |
| Parallel tool calls | accepted when the provider issues them; never requested differently per model |

**Comparability rule.** Within a model, A, B and C are matched. Across models, comparisons are descriptive, because
profiles differ by design. The historical DeepSeek protocol (2,048 tokens, temperature 0, prompt v2) remains the
historical headline. The comprehensive evaluation defines its own per-model protocols [D17].

**Provider adapters.** One adapter per provider family behind the same loop, with conformance tests for:
- tool-call parsing;
- tool-message format;
- usage reporting;
- errors;
- parallel calls;
- reasoning-content handling.

Whether an endpoint supports native tool calling is verified per endpoint before calibration.

## 12. Grading, evidence metrics and failure attribution

**The frozen grader runs unchanged on all three conditions [E; D11 approved].** For A:
- retrieved IDs come from successful search and `get_record` trace entries;
- an unretrieved citation fails strict success;
- `evidence_complete` and `evidence_partial_coverage` are reported unchanged for historical comparability.

They mean "found every annotated record, including the look-alike distractors" (§7.1).

**Task-relevant diagnostics, derived without new annotations [D11].** These are computed in a separate analysis module
from existing private files (`world.json`, `id_map.json`, keys), using the documented rule in §7.1:
1. **In-scope retrieval:** the share of the answer's records with at least one alias retrieved.
2. **Task-relevant evidence coverage:** the share of the annotated set's in-scope and *connected* records that were
   retrieved, taking the best alternative set.
3. **Distractor retrieval and inclusion:** which look-alike records were retrieved, and which were included in the
   answer.
4. **Selectivity:** the share of the world retrieved, the share of retrieved records that are unrelated, calls used,
   and `unreferenced_fetch` count.

These are diagnostics. They are reported with their derivation and never change scoring. The relationship-support
sidecar proposed in revision 1 is withdrawn: no new gold annotation.

**Failure categories.** Every run of every condition gets one category, assigned from observable evidence only: run
status, the frozen score row, the trace, and the private ID map at analysis time. The labels describe what was
*observed*, not what a model "thought".

| Category | Assigned when (observable) | Notes |
|---|---|---|
| **Infrastructure missing** | `provider_error` or `harness_error` | excluded from model results; reported separately |
| **Protocol or formatting failure** | no accepted submission (schema rejections exhausted, no submission, truncation), `budget_exhausted`, `timeout`, or submitted IDs that do not exist | subtypes recorded; a correct-scope run whose citations were never retrieved is reported as an evidence-citation failure (strict success only) |
| **Retrieval failure** (A only) | scope wrong, and every missing answer record had **no alias retrieved**, with no other error pattern present | "never retrieved" is observed; why is not inferred |
| **Entity-relationship reasoning failure** | scope wrong, the relevant records **were** available (retrieved in A; always in B and C), and the submission asserts a false relationship or includes a look-alike distractor | the evidence is the submitted relationships and inclusions |
| **Task-dependent scope failure** | scope wrong, relevant records available, required relationships reported correctly and no false relationship asserted | the facts were right but the selection was wrong, for example the date basis, role, status or replacement rule. Inferred only from the reported relationships |
| **Arithmetic failure** | exact scope correct, total wrong | subtype: duplicate-alias double count, when duplicate IDs are present |
| **Indeterminate or multiple** | more than one pattern applies (for example a missing record never retrieved plus a false relationship), **or** the submission reports no relationships, so reasoning and scope cannot be told apart | components listed; no forced single cause |

Correct runs are labelled **success**. For each run the analysis also records a per-record breakdown:
- each missing record: retrieved or not;
- each extra record: retrieved or not, distractor or not;
- the turn at which the relevant evidence was first complete.

**Paired with comparable B and C on the same task.** Outcomes across conditions are tabulated per task: for example A
fails and B succeeds, or B fails and C succeeds. They are environment-weighted, with denominators, as descriptive
evidence [E: roadmap §10].

## 13. Logging, reproducibility and cost

- **Raw row:** the 18-field run contract [E: playbook §7.8], with usage summed over turns. A-specific fields (turns,
  reminders, transcript hash, search policy) are carried as extras that a grader-input adapter strips [D14].
- **Transcript sidecar,** one immutable file per run. It holds every message in order, the exact tool-result text, and
  per-turn usage, finish reason, latency and parameters. Reasoning content is included where returned. No secrets.
- **Manifest additions:**
  - search-policy identifier and hash;
  - tool-schema, card and template hashes;
  - all limits;
  - the inference profile;
  - the endpoint;
  - reminder and retry policy;
  - list rates with source and date.
- **Deterministic reproduction versus fresh inference, kept distinct:**
  - *Deterministic:* re-grade the stored rows byte for byte, and **replay every tool call** from the trace against the
    pinned dataset under the recorded policy. Every result ID list and digest must match.
  - *Fresh inference:* new calls under the frozen manifest, expected to differ.
- **Registry:** A batches carry their protocol. `artifacts verify` checks per-model matched protocols across A, B and C
  [D17], and `reproduce.sh` adds trace replay.
- **Cost:** provider-reported tokens summed per run, with `cost_usd` estimated from recorded list rates. A batch stops
  at its approved cap, and missing runs are reported.
  - Order of magnitude, to be replaced by calibration: an A run with about 15 turns and an average context of about
    8,000 tokens uses about 120,000 input tokens. Reasoning models add output tokens in every turn.
  - Per model, 24 tasks × 3 conditions × 3 repetitions = 216 runs, of which the 72 A runs dominate cost.

## 14. The finalized experimental protocol

1. **Data:** dataset v0.1.1, its answer keys and the frozen grader, for all conditions. The 24 held-out tasks are
   reported. Atlas (dev) and pilot are used only for calibration and qualification.
2. **Conditions:** A, B and C for each evaluated model, on one endpoint per model, with one inference profile per model
   (§11). All prompts share the ADR-0005 v2 response block.
3. **Repetitions:** three independent runs per task, condition and model [D10, approved]: 216 runs per model.
4. **Order and isolation:** all cells of a model interleaved in one seeded random order; every run is a fresh session.
5. **Condition A settings:**
   - `strict-and-v1` search [D1];
   - retrieval cap by the [D5] rule (currently 30), 3 submission attempts, turns = cap + 10;
   - cumulative-token cap from calibration;
   - reminder rule [D6];
   - native function calling [D9].
6. **Retries:** none at model level. A cell that ends in infrastructure failure may be re-attempted once under the
   predeclared policy, with the original preserved [D10 detail].
7. **Freeze before any held-out call:** the policy hash, tool and card hashes, limits, profiles, model IDs, endpoint,
   analysis plan and a freeze tag (`eval-freeze-a1`) [E: playbook §16].
8. **Primary outcomes:**
   - exact scope per condition and model, as the mean over the three repetitions per task, then environment-weighted;
   - strict success, total correctness, gross scope error, transitions;
   - consistency across repetitions.
9. **Secondary outcomes:** failure categories (§12); A retrieval diagnostics; paired A/B/C outcome tables; usage and
   cost.
10. **Reporting:** within-model comparisons across conditions, descriptive cross-model comparisons, every missing run
    and denominator, and the world-size limitation (§9).
11. **Approvals:** paid calibration (step A9) and the held-out run (step A11) each need explicit approval. **None is
    authorized now.**

## 15. Necessary changes to the existing architecture

No dataset, key, task, grader or stored-result change.

| Component | Today | Change |
|---|---|---|
| `runner/environment.py` | any-word search; one budget | `strict-and-v1`; separate retrieval and submission budgets; `invalid_tool_arguments`; schema paths; `unreferenced_fetch` |
| Tool schemas and dispatcher | none | five JSON schemas; strict argument parsing; ordered parallel execution |
| Agent loop | mock only | provider-neutral loop with caps, reminder, status mapping, transcript |
| `runner/chat_provider.py` | one message, no tools | multi-turn with tools; per-provider adapters; per-turn usage; reasoning-content handling |
| `runner/conditions.py` | A prompt exists | card plus sentence; template hash; B/C prompts byte-identical (tested) |
| `runner/plan.py`, bundles, collector | B/C only | A plans and cells (visible files only); collector accepts traces for A only; inference profiles in plans |
| `runner/adr0005_grader_input.py` | three modes | A modes; strip A extras [D14] |
| `runner/retrieval_audit.py` | route replay; trivially exhaustive probe | derivability checker; targeted and shortest routes as acceptance [D2] |
| Analysis | none for A | separate module: §12 diagnostics and categories, for A, B and C |
| Registry, `artifacts.py`, `reproduce.sh` | B/C headline rules | per-model matched protocols; trace replay [D17] |
| Grader | frozen | **none** |

## 16. Risks, confounds and alternatives

| Risk | Mitigation |
|---|---|
| Near-total retrieval possible at this world size | disclosed; selectivity measured; v0.2 expansion (§9) |
| Search design shapes results | one realistic, versioned policy; alternatives documented (§6) |
| Tool-calling competence confound | qualification on Atlas; protocol failures kept separate |
| Budget confound | rule with 2–3 × headroom over targeted feasibility; `budget_exhausted` rates reported |
| Serving-stack drift | comparable A/B/C on one endpoint per model |
| Reasoning-token truncation | per-model profiles from calibration, identical across conditions |
| Over-confident attribution | observable-only rules; "indeterminate or multiple" category |
| Small n, non-determinism | three repetitions; environment weighting; no significance claims [E] |
| Public answer keys | disclosed |

Alternatives considered and not recommended now:
- **Keep the current search.** It collapses to B through pasted paragraphs, and its relevance ranking is crude.
- **Type search or structured filters.** Realistic, but on small worlds they only make listing more convenient; revisit
  in v0.2.
- **A tight cap of 13–15 calls.** It would penalize careful agents and separate selective from indiscriminate retrieval
  only against one naive strategy.
- **Distractors for A only.** Breaks parity with B.
- **Embedding search.** Not reproducible across library versions.
- **A text tool protocol for all models.** Handicaps native tool callers.
- **Accepting a final text answer instead of `submit_answer`.** Departs from the roadmap interface.

## 17. Sequential implementation roadmap

| Step | Work | Tests | Acceptance |
|---|---|---|---|
| **A0 Gate** | ADR-0006 records the accepted decisions (approved by Alp) | none | approved; nothing below starts before it |
| **A1** | `strict-and-v1`, budgets, errors | determinism, conjunctive matching, no field-name indexing, stop words, cursors, private-field rejection, answer-independence property test | all pass; pasted objective retrieves no complete set on dev and pilot |
| **A2** | derivability checker; targeted and shortest routes for all 36 tasks | checker unit tests | every task within half the cap; cap computed by the [D5] rule and recorded |
| **A3** | tool dispatcher and loop with scripted mocks | malformed arguments, parallel calls, mid-turn exhaustion, reminder, three rejections, token and time caps, every status | Atlas end to end offline |
| **A4** | provider adapters with tools | simulated responses per provider family; B/C request bodies unchanged | conformance suite passes; B/C regression byte-identical |
| **A5** | transcript, manifest, collector, grader adapter, trace replay | frozen grader consumes mock A rows; replay mismatch detected | byte-identical replay and re-grade |
| **A6** | analysis module (§12) for A, B and C | fixture runs for every category and diagnostic | every mock outcome categorized; derived metrics match hand-computed fixtures |
| **A7** | registry, `artifacts.py`, `reproduce.sh` | per-model matched-protocol rules | verify and reproduce pass with mock A/B/C batches |
| **A8** | Valkyrie path for A | bundle listing; local dataset check | Atlas A cell passes |
| **A9 Gate (paid, needs approval)** | calibration and qualification on Atlas and pilot per model; excluded from results | none | profiles, output limits and token caps fixed; cost estimate; approval sought |
| **A10** | freeze and pre-register (§14) | freeze checklist [E] | tag and manifest recorded; dry run printed |
| **A11 Gate (paid, needs approval)** | held-out A, B and C × models × 3 repetitions | none | within cap; registered by category; no setting changed in response to scores |

## 18. Decision matrix

| # | Decision | Status | Proposal or record |
|---|---|---|---|
| D1 | Search matching | **Proposed (revised rationale)** | conjunctive free text over title, text and field values; field names and `record_type` not indexed; ID order; pages of 10, at most 50; exact ID lookup; chosen for realism and predictability, not difficulty (§6) |
| D2 | Discoverability acceptance | **Proposed (revised)** | targeted and shortest derivable routes for all 36 tasks within half the cap, automatically checked; preliminary analysis passes on all 33 pilot and held-out tasks and Atlas (§7.3) |
| D3 | `get_record` on unseen IDs | Proposed | allowed; tagged `unreferenced_fetch` |
| D4 | Environment card; no list, browse or count tools | Proposed | union of record types and the matching rule; no counts; tools as the roadmap specifies |
| D5 | Retrieval budget | **Rule approved in principle; value proposed** | max(3 × longest targeted route to relevant evidence, 2 × longest targeted route to a complete annotated set), rounded up to 5: currently **30**. It permits near-total retrieval and says so; alternative 20 |
| D6 | No-submission rule | Proposed | one reminder, then `invalid_output` |
| D7 | Submission attempts | Proposed | 3, separate from retrieval |
| D8 | Parallel tool calls | Proposed | executed in order, each counted; no per-model differences in what is requested |
| D9 | Tool protocol | **Approved** | native function calling; models without it excluded from the matched comparison |
| D10 | Repetitions and retries | **Approved (3 repetitions)**; retry detail proposed | no model-level retries; one predeclared re-attempt of an infrastructure-failed cell, original preserved |
| D11 | Attribution and evidence metrics | **Approved (separate from grader)**; metrics proposed | historical metric kept; task-relevant diagnostics derived without new annotations; support sidecar withdrawn |
| D12 | Comparable reruns | **Approved** | A, B and C per model on one endpoint and profile; historical results preserved |
| D13 | A prompt additions | Proposed | the added sentence and the environment card, including the matching rule; hashes frozen at A10 |
| D14 | Grader-input adapter for A | Proposed | extend the ADR-0005 adapter with A modes; grader unchanged |
| D15 | Models and spending cap | **Unresolved** | no paid runs authorized |
| D16 | Per-model inference profiles | Proposed (new) | temperature, reasoning setting, per-response limit, context and token caps fixed per model from calibration, identical across conditions (§11) |
| D17 | Registry protocol for the comprehensive evaluation | Proposed (new) | per-model matched protocols across A, B and C; historical DeepSeek headline unchanged |
| D18 | Governance | **Approved** | Alp decides and approves ADR-0006; contributor clearance only for licensing and privacy matters affecting them |

## 19. Decisions that remain unresolved

1. **D15:** which models, which endpoints, and the spending cap for calibration and the held-out run.
2. **D5 value:** 30 (recommended) or 20. It is recomputed from the frozen implementation at A2 in either case.
3. **D16 values:** each model's reasoning setting, output limit and cumulative-token cap. They need the paid calibration
   at A9.
4. **Whether to add a sensitivity arm** under a second registered policy (for example conjunctive plus type search).
   Recommended: no, for v0.1.1.
5. **Whether and when to build the v0.2 expanded dataset** (§9), and how B would be defined at that scale.
6. **The exact environment-card and reminder wording** (D13, D6), frozen at A10.
7. **Whether `ROUTES.md` belongs in the public repository.** It names evidence records, but the keys are already
   public.

## Appendix A. Reproducing the evidence

From the repository root:
- `python3 docs/design/condition-a/reachability.py --routes docs/design/condition-a/ROUTES.md` prints the JSON behind
  §6–§8 and writes the routes.
- `uv run --locked python docs/design/condition-a/search_probe.py` reproduces the pasted-objective results
  (current search: 20/24 held-out and 9/9 pilot with a complete set; conjunctive search: 0/24 and 0/9).

Neither script makes model calls. Searches use visible records only; private files are read only to score routes and
to classify annotated records.

## Appendix B. Held-out tasks under conjunctive search

The smallest annotated set is given as total (in-scope / connected / unrelated).

| Task | Records | Smallest annotated set | Targeted route, relevant evidence | Targeted route, complete set | Shortest derivable route | Key-blind sweep to a complete set | Name-and-reference crawler |
|---|---:|---|---:|---:|---:|---:|---:|
| heldout_cobalt_001_t01 | 30 | 12 (4 / 7 / 1) | 7 | 7 | 4 | 4 | not reached |
| heldout_cobalt_001_t02 | 30 | 12 (4 / 7 / 1) | 7 | 7 | 3 | 4 | not reached |
| heldout_cobalt_001_t03 | 30 | 12 (1 / 10 / 1) | 7 | 7 | 3 | 4 | not reached |
| heldout_granite_001_t01 | 26 | 12 (3 / 8 / 1) | 6 | 6 | 2 | 3 | 33 |
| heldout_granite_001_t02 | 26 | 12 (3 / 8 / 1) | 6 | 6 | 2 | 3 | 33 |
| heldout_granite_001_t03 | 26 | 12 (2 / 9 / 1) | 6 | 6 | 2 | 3 | 36 |
| heldout_harbor_001_t01 | 32 | 13 (4 / 8 / 1) | 6 | 7 | 4 | 16 | 55 |
| heldout_harbor_001_t02 | 32 | 14 (4 / 9 / 1) | 5 | 7 | 3 | 16 | 55 |
| heldout_harbor_001_t03 | 32 | 14 (2 / 11 / 1) | 5 | 7 | 3 | 16 | 55 |
| heldout_kestrel_001_t01 | 32 | 12 (4 / 6 / 2) | 6 | 7 | 6 | 16 | 60 |
| heldout_kestrel_001_t02 | 32 | 13 (7 / 4 / 2) | 6 | 8 | 5 | 16 | 63 |
| heldout_kestrel_001_t03 | 32 | 12 (1 / 9 / 2) | 6 | 7 | 6 | 16 | 60 |
| heldout_lumen_001_t01 | 24 | 11 (3 / 6 / 2) | 4 | 7 | 3 | 14 | 55 |
| heldout_lumen_001_t02 | 24 | 4 (1 / 2 / 1) | 2 | 4 | 2 | 19 | 34 |
| heldout_lumen_001_t03 | 24 | 8 (1 / 6 / 1) | 2 | 6 | 1 | 15 | 61 |
| heldout_marlin_001_t01 | 24 | 9 (3 / 6 / 0) | 5 | 5 | 2 | 16 | 48 |
| heldout_marlin_001_t02 | 24 | 9 (2 / 7 / 0) | 4 | 4 | 2 | 16 | 48 |
| heldout_marlin_001_t03 | 24 | 9 (1 / 8 / 0) | 4 | 4 | 2 | 16 | 48 |
| heldout_ridgeway_001_t01 | 29 | 11 (4 / 6 / 1) | 4 | 13 | 3 | 16 | not reached |
| heldout_ridgeway_001_t02 | 29 | 11 (3 / 7 / 1) | 4 | 13 | 2 | 16 | not reached |
| heldout_ridgeway_001_t03 | 29 | 11 (1 / 9 / 1) | 4 | 13 | 2 | 16 | not reached |
| heldout_tidewater_001_t01 | 34 | 14 (6 / 7 / 1) | 10 | 10 | 5 | 16 | 53 |
| heldout_tidewater_001_t02 | 34 | 15 (5 / 9 / 1) | 9 | 9 | 4 | 16 | 53 |
| heldout_tidewater_001_t03 | 34 | 15 (2 / 12 / 1) | 10 | 10 | 5 | 16 | 53 |
