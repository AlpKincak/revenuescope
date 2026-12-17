# REVIEW-01 — independent blind solve and defect review

## Follow-up verification — source d9da2a6

**Current disposition: F1 is partially resolved; F2, F3 and F4 are resolved. One required group still demands an untested ownership fact.**

Verified after the user-authorised merge of `alp/data-03b` at `d9da2a6ddf5a37134be490134a01e53abffeeab9`; merge commit `de244a7883fbd6dde7bc06a0a7facb78e486317b`. Read ADR-0004, the updated contract/ADR-0003, changed keys and Harbor/Ridgeway text. No task was re-solved and no reference solver, grader, model run or pytest suite was invoked. The original blind artifacts remain byte-identical to their pre-key commits.

| Finding | Verification at this source |
| --- | --- |
| F1 | The original billing/deployment bundles are corrected: Kestrel t01 retains only the contracting-party role; Kestrel t02, Tidewater t01, Harbor t01, Marlin t01 and Atlas t01 no longer require counterpart billing facts. The agreement-only alternatives in the noted all-group tasks were also removed. **Not fully closed:** Cobalt t03/R4 remains outside the objective's ownership anchor, as detailed below. |
| F2 | **Resolved.** Ridgeway t03's oracle evidence set now includes `oracle:rel_d003_supersedes_d002`, along with ownership-chain facts. All checked oracle sets contain the eligible record facts and every stored owns/reseller/supersedes edge category read by their rule. This verifies the missing-fact repair without re-running task selection. |
| F3 | **Resolved.** Harbor h01: “Harbor Foods Retail signs and is billed directly; deployment at its own stores.” Harbor h08: “Harbor Foods Group plc signs and is billed directly; used by group finance.” Both sentences are also present in the review packet. |
| F4 | **Resolved.** All three Ridgeway objectives now say “A signed document's creation date is its signed_date.” The convention no longer applies to the unsigned draft. Packet wording matches the task JSON. |

### Residual F1 — Cobalt t03/R4 still requires the new owner's identity

[The key, lines 60–73](../data/heldout/heldout_cobalt_001/private/keys/heldout_cobalt_001_t03.json#L60) still requires:

> Cobalt Labs owns Northside from 2026-05-01

Its only acceptable assertion is `E003 owns E004`, `valid_from=2026-05-01`. [The objective, line 11](../data/heldout/heldout_cobalt_001/visible/tasks/heldout_cobalt_001_t03.json#L11) asks for:

> open opportunities whose account was in the Cobalt Imaging division on the opportunity's creation date but is NOT in the division on the reporting date

Both `in_scope` predicates in the rule are anchored at **E002 (Cobalt Imaging)**. E003 (Cobalt Labs) is a sibling division and is never reachable from E002, even in an over-approximation that ignores all ownership dates. Changing or omitting E003→E004 cannot change reachability from E002. The preceding required group **R3** already establishes the relevant E002→E004 ownership end, exclusive at 2026-05-01.

R4 therefore demands an outside branch's owner identity that this objective does not test. A response reporting Imaging's relevant ownership/end-date facts can miss **one of two required groups** solely by omitting this extra true fact. This is a dependency counterexample, not a new answer solve or a grader execution.

ADR-0004's present target-role criterion permits this because Northside holds a tested role, but it does not restrict the ownership edge's source to the queried anchor or a reachable branch. The relation-type-only checks consequently pass while this anchor-level issue remains. **Recommended adjudication:** move R4 to optional and make ownership relevance anchor/path-aware. Do not change the task's selected set, total or difficulty.

### Remaining wording

No remaining model-facing wording problem was found in the targeted Harbor/Ridgeway revisions. W6, W7 and W8 from the original review are resolved.

There is minor private annotation-label debt: some narrowed groups retain their old broader descriptions plus an explicit `[ADR-0004: facts not tested by this objective moved to optional]` suffix. For example, Harbor t01/R3 still says “Harbor Trading is a group company and contracts the pricing engine for Retail”, but its required alternative now contains only `E002 end_customer_of D004`; R5 still names Northwind's contracting role while requiring only the end-customer edge. The actual mandatory assertions are corrected, and the suffix explains the narrowing. Updating these labels to describe the remaining requirement would make review displays clearer; this is not another mandatory-fact defect.

For traceability, all 17 groups carrying the narrowing suffix are: Atlas t01/R3; Harbor t01/R3,R5; Kestrel t01/R4 and t02/R4,R5,R6,R7; Lumen t01/R3 and t02/R4; Marlin t01/R3,R4; Tidewater t01/R4,R5,R6; Quanta t01/R4 and t02/R5. Not every retained description needs rewriting.

### Verification record and limits

Read-only annotation checks covered **36 keys** (33 reviewed tasks plus the three Atlas fixture tasks), **115 groups**, **144 assertion instances** and the **17 narrowed groups**. No required assertion had a relation type absent from its rule's dependencies; the separate anchor check found exactly the Cobalt t03/R4 case above. No checked oracle set was missing eligible record facts or stored rule-read ownership/reseller/replacement edge-category facts.

All 36 stored selected sets and amounts are unchanged from the previous review snapshot. This was a version comparison, not a recomputation of answers. Both committed blind files remain unchanged. ADR-0004 is still marked PROPOSED; verifying these changes does not constitute team ratification or a runtime grader test.

## Original review at 25ee505 — historical findings and blind evidence

The original report below is preserved for provenance. Its “current/open” labels refer to that earlier snapshot and are superseded by the follow-up above.

**Disposition: REVIEW, with findings.** All **33/33 chosen canonical record sets and 33/33 totals** agree with the private keys: batch 1 = 24/24 and batch 2 = 9/9. There are **zero answer disagreements**. This agreement does not certify the relationship/evidence annotations, source completeness, practitioner realism, or execution harness.

Owner: Alp. Agent/reviewer: Codex. Branch: `alp/review-01`. Contract: proposed v1.0.0.

## Blind provenance and versions

| Event | Commit / scope |
| --- | --- |
| Original fetched baseline | `218da2a0a3fd57754bf1826eca93a9acf32c6e46`, from `origin/alp/data-03` |
| Batch 1 answers committed before any private/oracle inspection | `b8eaf358836fdbaf531cae815780c74a59014e40`; 8 worlds / 24 tasks |
| User-authorised merge of local `alp/data-03b` | Merge `cac9cfedf4a68b0ec7e2ea85b6308d612baa7a87`; source head `a34f7392496eaec36f53dd2b00a5c2e5106b2346` |
| Batch 2 answers committed before opening the new worlds' private/oracle files | `82f57f6129ab7501d637add983e1a81b315e360c`; Marlin, Granite, Harbor / 9 tasks |

The first two blind artifacts remain unchanged. Batch 1 was solved from the original packet versions; the merge subsequently clarified five specific wording concerns without changing those original worlds' keys. I verified the new wording after the second blind commit. I do not claim a second blind solve of the revised original packets.

Earlier conversation exposed proposed Kestrel/Ridgeway design briefs, disclosed in [batch 1](codex_blind_solve.md). No world specs were read or authored. During either blind phase I did not open private directories, authoring, solver code, results, DATASET.md or oracle facts. The merge's path/stat listing was not an answer source. During comparison I read keys, ID maps, visible/oracle artifacts and the decision record, but did not import the reference solver or grader, inspect authoring/world specs, or open results.

This is a coding-agent review, not an external revenue practitioner's review, a paid model run, or a measured A/B/C experiment. The agent's frozen realism ratings are subjective packet assessments.

## Ranked current findings

### F1 — P1: required relationship groups demand objective-irrelevant facts — classification (c), key annotation defect

This affects the signature task-relevant relationship metric even though selected sets and amounts agree.

The Kestrel t01 objective says:

> every open opportunity whose contracting party is a Kestrel group company, regardless of where it is deployed

[Objective, line 11](../data/heldout/heldout_kestrel_001/visible/tasks/heldout_kestrel_001_t01.json#L11). Yet its required group R4 conjunctively demands both `E003 contracting_party_of D003` and `E004 end_customer_of D003`; the latter deployment fact is unnecessary for this billing-only objective. The key labels the bundle:

> Procurement contracts the Wi-Fi deal for franchisee Brightwater

[Key R4, lines 83–102](../data/heldout/heldout_kestrel_001/private/keys/heldout_kestrel_001_t01.json#L83).

A response can report every correct group ownership and contracting-party fact needed for the complete answer, omit all irrelevant deployment assertions, and satisfy only **2/3** required groups under the contract's group-satisfaction rule. This is a contract-rule counterexample, not an observed grader invocation.

The reciprocal problem occurs in Kestrel t02: its end-customer objective includes deployments:

> whoever the contracting party is

but R6/R5/R7/R4 each require a contracting-party assertion as well as the relevant end-customer assertion. [Objective](../data/heldout/heldout_kestrel_001/visible/tasks/heldout_kestrel_001_t02.json), [key](../data/heldout/heldout_kestrel_001/private/keys/heldout_kestrel_001_t02.json). Reporting all needed ownership/end-customer facts without counterpart billing facts satisfies **2/6** annotated groups.

The same bundling affects Tidewater t01 R4/R5/R6 (**3/6** groups for ownership/end-customer facts only), although the objective says:

> whoever the contracting party is (direct, indirect or otherwise)

[Objective](../data/heldout/heldout_tidewater_001/visible/tasks/heldout_tidewater_001_t01.json#L11), [key](../data/heldout/heldout_tidewater_001/private/keys/heldout_tidewater_001_t01.json#L105).

It also affects new **Harbor t01**, whose objective says:

> every open opportunity deployed at a Harbor group company, whoever the contracting party is

[Objective](../data/heldout/heldout_harbor_001/visible/tasks/heldout_harbor_001_t01.json#L11). R3 requires Trading's ownership plus its contracting-party role as well as the relevant Retail deployment; R5 also requires Northwind's billing role. Key descriptions include:

> Harbor Trading is a group company and contracts the pricing engine for Retail

> Harbor Kitchens is end customer and Northwind contracting party of the yield deal

[Key R3/R5](../data/heldout/heldout_harbor_001/private/keys/heldout_harbor_001_t01.json#L88). An ownership/end-customer-only report satisfies **3/5** groups despite establishing the end-customer scope.

**Recommended resolution:** make each required alternative sufficient for the current objective, splitting these conjunctions and moving unnecessary counterpart facts into optional diagnostics. Retain both roles where the objective actually tests both, such as direct/indirect or on-behalf-of scope. Audit the remaining groups for the same relevance issue. This is a metric-semantics correction, not a request to change task difficulty or answer sets.

### F2 — P2: Ridgeway t03's oracle “sufficient” set omits the replacement fact needed to exclude an otherwise eligible document — classification (c), key annotation defect

The sole `oracle_sufficient_evidence_sets` entry contains every financial-record fact and only `oracle:rel_e001_owns_e003` among relationship facts. It omits `oracle:rel_d003_supersedes_d002`. [Key, lines 23–35](../data/heldout/heldout_ridgeway_001/private/keys/heldout_ridgeway_001_t03.json#L23).

The same key's exact rationale says:

> The original Fennel Freight order form was also signed pre-acquisition but was replaced on 2026-06-01.

[Key, line 36](../data/heldout/heldout_ridgeway_001/private/keys/heldout_ridgeway_001_t03.json#L36). The omitted edge does exist in the full [oracle, line 505](../data/heldout/heldout_ridgeway_001/oracle/oracle_facts.json#L505).

The financial facts alone mark D002 signed, pre-acquisition and within its service interval at reporting; they do not contain a `replaces` field. Without the edge, the stated subset cannot justify excluding its **12000000 cents**. A world in which D003 were incremental would satisfy the same listed subset and keep D002 active. Thus ID existence checks pass while semantic sufficiency fails.

**Recommended resolution:** include the existing supersedes fact in every claimed complete oracle route that depends on that exclusion, and review alternative evidence routes for semantic completeness. The full oracle contains the fact and the answer key matches the blind solve; this is not an incorrect selected-set/amount finding. I did not establish that a current runner/grader consumes this annotation in a particular way.

### F3 — P2: Harbor h01 and h08 require implicit billing/deployment roles — classification (b), genuine source ambiguity

Both records have empty `text` and only account, amount, stage and status fields:

- [h01, CRM line 8](../data/heldout/heldout_harbor_001/visible/crm.jsonl#L8): title **“Harbor Foods Retail - Store Replenishment AI”**, `"account": "crm:acct_hfr"`, `8000000` cents.
- [h08, CRM line 15](../data/heldout/heldout_harbor_001/visible/crm.jsonl#L15): title **“Harbor Foods Group - Group Finance Planning”**, `"account": "crm:acct_hfg"`, `5000000` cents.

No finance booking or Slack record explicitly states either record's bill-to and deployment pair. The objective defines the end customer as where deployed and contracting party as who is billed, but does not define generic `account` as both roles.

I chose both as ordinary self-contracted/self-deployed direct sales and flagged that assumption before opening keys. Their canonical facts agree with that interpretation. The account pattern is suggestive and a reasonable practitioner might infer a direct sale; it is not an explicit universal role convention. Other Harbor records demonstrate that the CRM account can name a distributor rather than the end customer.

**Recommended resolution:** provide a source statement of the intended buyer/deployment for each, or explicitly document the applicable source-field convention. The earlier Kestrel k01 clarification is a precedent for a clarification of this kind. Do not silently infer missing roles in a grader or change keys based on this review's successful guess.

### F4 — P3: Ridgeway's new date-alias sentence is overbroad for unsigned drafts — classification (b), wording inconsistency

The merged objectives now state:

> A document's creation date is its signed_date.

[Task t02, line 12](../data/heldout/heldout_ridgeway_001/visible/tasks/heldout_ridgeway_001_t02.json#L12); the sentence also appears in t01/t03. This resolves the important former mismatch between the oracle's `created_date` and raw signed dates for signed documents.

However, [finance:fd_rw_a1, finance line 11](../data/heldout/heldout_ridgeway_001/visible/finance.jsonl#L11) says **“Draft, not signed.”** and has `"signed_date": null`, while its [oracle D008](../data/heldout/heldout_ridgeway_001/oracle/oracle_facts.json#L152) has `"created_date": "2026-09-20"`. Seven signed records have equal raw signed dates and oracle creation dates; this unsigned draft does not.

**Recommended wording:** “For signed documents in this environment, created_date is the signature date.” Retain the draft exclusion. No chosen answer or total changes; this is a minor convention/realism clarification.

## Every wording issue, including merged resolutions

The following is the complete wording-issue inventory from this review. “Resolved” means the user-requested upstream merge supplied the clarification; I did not edit the data. Original quotes refer to the batch-1 baseline; current quotes were verified after merging.

| ID | Record/task and exact wording | Effect and current status |
| --- | --- | --- |
| W1 | Kestrel `crm:opp_k01`: originally empty text with only `account=crm:acct_khu`. Current: **“Kestrel Hotels UK will sign and be billed directly; deployment across its UK hotels.”** | Former implicit role pair affected t01/t02 interpretation. **Resolved upstream.** |
| W2 | Kestrel `crm:opp_k06`: originally **“Signed and paid by Brightwater directly.”** despite open/Discovery fields. Current: **“Brightwater will sign and pay for this one directly.”** | Former signature/status realism conflict; excluded by group scope regardless. **Resolved upstream.** |
| W3 | Tidewater `crm:opp_t07`: originally **“Contract signed centrally by group procurement; deployment at the offshore unit.”** despite open/Proposal. Current: **“Contract to be signed centrally by group procurement (Tidewater Energy); deployment at the offshore unit.”** | Former completed-signature versus pipeline wording conflict; I followed the explicit open field. **Resolved upstream.** |
| W4 | Ridgeway `finance:own_r1`: originally only a register **“at 2026-01-01”**, later than the Warehousing order's `signed_date=2025-12-01`. Current ownership text adds **“and has done so continuously since Ridgeway Warehousing was incorporated in 2019.”** | Former historical ownership gap affected signature/acquired attribution. **Resolved upstream.** A CRM record's creation timestamp alone was not reliable historical ownership evidence: Fennel's account was created before its acquisition but carried the current Ridgeway parent. |
| W5 | Ridgeway t02/t03 used **“on the document's signed_date”**, while the oracle exposed only `created_date`. Current tasks add **“A document's creation date is its signed_date.”** | Former missing date-field convention in C. **Resolved for signed documents upstream**; its draft overbreadth is separately W8/F4. |
| W6 | Harbor `crm:opp_h01`: **“Harbor Foods Retail - Store Replenishment AI”**, empty text, only generic account/amount/status/stage. | **Open; F3.** Explicit billing/deployment pair or source-field convention is missing. |
| W7 | Harbor `crm:opp_h08`: **“Harbor Foods Group - Group Finance Planning”**, empty text, only generic account/amount/status/stage. | **Open; F3.** Same role gap for a distinct 5000000-cent opportunity. |
| W8 | Ridgeway tasks: **“A document's creation date is its signed_date.”** versus draft **“Draft, not signed.”** / `signed_date=null`. | **Open; F4.** Scope the date-alias convention to signed documents. |

Current source locations: [Kestrel CRM](../data/heldout/heldout_kestrel_001/visible/crm.jsonl#L8), [Tidewater CRM](../data/heldout/heldout_tidewater_001/visible/crm.jsonl#L14), [Ridgeway ownership register](../data/heldout/heldout_ridgeway_001/visible/finance.jsonl#L18), [Ridgeway tasks](../data/heldout/heldout_ridgeway_001/visible/tasks/heldout_ridgeway_001_t02.json#L12), and Harbor links in F3.

For Marlin, Granite, Cobalt, Lumen, Helix, Orion and Quanta I found no additional outcome-changing wording ambiguity or specific unrealistic record requiring correction. Marlin explicitly states status, replacement target, bill-to and end customer. Granite expressly defines XOR reconciliation and inclusive transaction boundaries. Harbor's definition that an owned distributor counts as direct is unusual but explicit; it is not itself an ambiguity or a reason to change the task.

## Comparison: every task

There are **no disagreements** to classify as (a) reviewer error, (b) genuine ambiguity producing a different chosen answer, or (c) incorrect selected-set/amount key. The (b)/(c) findings above concern definitions or annotations despite chosen-answer agreement. No blind answer was revised after comparison.

The canonical set shown below is both the independently mapped blind set and the key set; the displayed amount is both the blind and key total.

| Task | Blind canonical set = key set | total_usd_cents | Agreement |
| --- | --- | ---: | --- |
| heldout_cobalt_001_t01 | D001, D004, D005, D008 | 19000000 | set + total |
| heldout_cobalt_001_t02 | D001, D002, D005, D008 | 15500000 | set + total |
| heldout_cobalt_001_t03 | D002 | 4500000 | set + total |
| heldout_granite_001_t01 | D001, D002, D003 | 17500000 | set + total |
| heldout_granite_001_t02 | D001, D003, D005 | 13500000 | set + total |
| heldout_granite_001_t03 | D002, D005 | 11000000 | set + total |
| heldout_harbor_001_t01 | D001, D002, D004, D008 | 20500000 | set + total |
| heldout_harbor_001_t02 | D001, D004, D008 | 16000000 | set + total |
| heldout_harbor_001_t03 | D002 | 4500000 | set + total |
| heldout_kestrel_001_t01 | D001, D002, D003, D007 | 19500000 | set + total |
| heldout_kestrel_001_t02 | D001, D002, D004, D007 | 21500000 | set + total |
| heldout_kestrel_001_t03 | D003 | 4000000 | set + total |
| heldout_lumen_001_t01 | D002, D003, D006 | 51500000 | set + total |
| heldout_lumen_001_t02 | D007 | 36000000 | set + total |
| heldout_lumen_001_t03 | D006 | 13500000 | set + total |
| heldout_marlin_001_t01 | D001, D002, D004 | 35500000 | set + total |
| heldout_marlin_001_t02 | D001, D002 | 25000000 | set + total |
| heldout_marlin_001_t03 | D004 | 10500000 | set + total |
| heldout_ridgeway_001_t01 | D001, D003, D004, D005 | 29500000 | set + total |
| heldout_ridgeway_001_t02 | D001, D003, D005 | 27000000 | set + total |
| heldout_ridgeway_001_t03 | D004 | 2500000 | set + total |
| heldout_tidewater_001_t01 | D001, D002, D003, D004, D007 | 27500000 | set + total |
| heldout_tidewater_001_t02 | D001, D004, D007 | 16000000 | set + total |
| heldout_tidewater_001_t03 | D002 | 6500000 | set + total |
| pilot_helix_001_t01 | D001, D002, D003 | 28000000 | set + total |
| pilot_helix_001_t02 | D001, D003 | 19000000 | set + total |
| pilot_helix_001_t03 | D002 | 9000000 | set + total |
| pilot_orion_001_t01 | D001, D002, D003 | 22500000 | set + total |
| pilot_orion_001_t02 | D001, D003, D004 | 21500000 | set + total |
| pilot_orion_001_t03 | D002 | 8000000 | set + total |
| pilot_quanta_001_t01 | D002, D003, D005 | 30500000 | set + total |
| pilot_quanta_001_t02 | D004, D006 | 31500000 | set + total |
| pilot_quanta_001_t03 | D002, D003 | 24500000 | set + total |

### Observable-to-canonical mapping for every chosen alias

Mappings come from each environment's private/id_map.json, opened only after its blind commit. Canonical IDs are scoped by environment and must not be joined across worlds.

- **heldout_cobalt_001**: `crm:opp_c01` → `D001`; `crm:opp_c02` → `D002`; `crm:opp_c04` → `D004`; `crm:opp_c05` → `D005`; `crm:opp_c08` → `D008`.
- **heldout_granite_001**: `crm:opp_g01` → `D001`; `crm:opp_g02` → `D002`; `crm:opp_g03` → `D003`; `crm:opp_g05` → `D005`.
- **heldout_harbor_001**: `crm:opp_h01` → `D001`; `crm:opp_h02` → `D002`; `crm:opp_h04` → `D004`; `crm:opp_h08` → `D008`.
- **heldout_kestrel_001**: `crm:opp_k01` → `D001`; `crm:opp_k02` → `D002`; `crm:opp_k03` → `D003`; `crm:opp_k04` → `D004`; `crm:opp_k07` → `D007`.
- **heldout_lumen_001**: `crm:opp_l101` → `D007`; `finance:am_l1_1` → `D003`; `finance:am_l1_2` → `D002`; `finance:of_l2_v2` → `D006`.
- **heldout_marlin_001**: `finance:doc_mh1_a1` → `D002`; `finance:doc_mh1_v1` → `D001`; `finance:doc_pv22_a1` → `D004`.
- **heldout_ridgeway_001**: `finance:fd_fcc_v2` → `D005`; `finance:fd_ff_a1` → `D004`; `finance:fd_ff_a2` → `D003`; `finance:fd_rw_v1` → `D001`.
- **heldout_tidewater_001**: `crm:opp_t01` → `D001`; `crm:opp_t02` → `D002`; `crm:opp_t03` → `D003`; `crm:opp_t04` → `D004`; `crm:opp_t07` → `D007`.
- **pilot_helix_001**: `crm:opp_2101` → `D001`; `crm:opp_2102` → `D002`; `crm:opp_2103` → `D003`.
- **pilot_orion_001**: `crm:opp_501` → `D001`; `crm:opp_502` → `D002`; `crm:opp_503` → `D003`; `crm:opp_504` → `D004`.
- **pilot_quanta_001**: `crm:opp_q2027` → `D004`; `crm:opp_qc2027` → `D006`; `finance:ctr_031_v1` → `D005`; `finance:ctr_118_a1` → `D002`; `finance:ctr_118_a2` → `D003`.

Quanta's unselected duplicate `crm:opp_q2027b` also maps to D004, matching the packet's explicit duplicate statement. It was counted once.

## Leakage and artifact checks

After both blind commits, I inspected all **11 worlds**, comprising **33 visible JSONL files, 316 source records, 33 public tasks and 11 oracle files**.

- Current packet IDs, types, titles, timestamps, text, fields and objective wording agree with the corresponding on-disk visible/task artifacts. Batch 1's frozen answers retain their original packet version; current packet parity is a separate post-merge check.
- No `[DE]\d{3}` canonical token was found in visible records or public tasks. No private selected-set, total, rule-spec, rationale, required-group, sufficient-evidence, eligible-universe or hand-check field was found in the checked model-visible JSON structures.
- I found no explicit task-specific answer-set/total annotation in the visible prose or oracle string content. Statements identifying actual subsidiaries, resellers, replacements or duplicate records are business evidence, not private answer leakage.
- Every oracle retains all financial records in its keys' predeclared eligible universe, including distractors. Oracle identity mappings equal private ID maps. Oracle fact IDs are unique, edge endpoints resolve, and names/amounts/statuses/dates/typed facts are factual content rather than task answer membership. Canonical IDs and correct relationships are intentionally visible in C.
- All 33 key totals and eligible-universe amounts equal sums of their factual oracle records. Every annotated visible/oracle evidence ID exists. All **150 required-assertion instances**, including alternative routes, have factual support under the contract's qualifier/transitive-ownership policy. This establishes existence/truth, **not task relevance or semantic sufficiency**; F1/F2 remain.
- The new Marlin, Granite and Harbor scopes, amounts, boundaries, status exclusions and aliases all agree with their keys. No new disagreement was hidden by a coincidentally matching total.

These checks are artifact-level. I did not inspect or execute condition builders, prompts, active search, providers or the grader implementation, so I do not claim runtime path isolation, search-budget discoverability, strict-success scores, relationship metric scores or an end-to-end leakage test. No pytest suite, paid evaluation call or external practitioner session was run.

## Recommended disposition and limits

Keep the blind answers and original versions for provenance. Alp and the relevant reviewer should adjudicate F1–F4 as semantic/annotation issues. The dataset-candidate decision record calls for documented, uniform, versioned incident handling after the pin; this report does not approve or apply a fix. Do not change held-out tasks because an agent answered correctly or incorrectly. No difficulty increase/decrease is proposed.

The current open wording items are **W6, W7 and W8**. The current key-annotation items are **F1 and F2**. There are zero selected-set/amount disagreements, no verified direct answer leak in the inspected artifacts, and no claim that this coding-agent review replaces practitioner validation.
