# RevenueScope — report and pitch (DATA-04 draft)

> Status: draft. Sections marked **PENDING** are filled in only from real grader output (Luc's score rows) and
> real raw runs (Layla's runner). Nothing in a PENDING cell may be estimated or invented.

## 1. The claim in one sentence
Which records belong to "the same customer" depends on the business question being asked. RevenueScope tests whether
AI agents pick the **exact right records**, not just a plausible total, when the same messy company data is asked
three different questions.

## 2. The problem, in one example (Atlas, the never-scored dev fixture)
Four open opportunities. Atlas Group owns Atlas US and Atlas Europe. Meridian is an outside distributor that resells
to Atlas Europe. "Atlas Consulting LLC" only *sounds* related; nobody owns it.

| record | end customer (deploys) | contracting party (signs, pays) | ACV |
|---|---|---|---:|
| D001 | Atlas US Inc. | Atlas US Inc. | $120,000 |
| D002 | Atlas Europe Ltd. | Meridian Distribution | $80,000 |
| D003 | Meridian Distribution | Meridian Distribution | $50,000 |
| D004 | Atlas Consulting LLC | Atlas Consulting LLC | $70,000 |

The same world, three objectives, three different correct answers:

| objective | correct records | total |
|---|---|---:|
| t01 end-customer pipeline (deployed at an Atlas company, any channel) | D001, D002 | $200,000 |
| t02 direct pipeline (Atlas end customer **and** Atlas signs) | D001 | $120,000 |
| t03 indirect pipeline (Atlas end customer, outside reseller signs) | D002 | $80,000 |

**Why totals alone are not enough:** for t02, the wrong set {D003, D004} (the distributor's own deal plus the
look-alike company) also sums to **exactly $120,000**. A grader that checks only the total marks that answer correct.

## 3. What we built
- **11 scored worlds, 33 tasks** (3 pilot worlds / 9 tasks; 8 held-out worlds / 24 tasks) + 1 dev fixture. Fictional data in three families:
  - commercial: who signs vs who deploys, resellers, captive distributors;
  - temporal: acquisitions, divestitures, intra-group transfers, records dated exactly on boundary days;
  - contracts: replacement vs incremental amendments, drafts, cancellations, duplicate renewals.
- Every world asks **three objectives over the same records**, and correct membership changes across them (the validator enforces this).
- Records are fragmented across **CRM, Slack and finance** exports with local IDs (`crm:opp_…`, `finance:…`). Ownership, aliases and reseller links must be inferred from text and fields.
- **Conditions:** **A** search tools over the fragmented records (the realistic agent setting); **B** all raw records in context; **C** a relationship oracle (every true fact, distractors kept, **no answers**). If C still fails, the error is in *applying the objective*, not in finding the facts.
- **Grading (Luc's independent grader):** exact scope (submitted set = correct set) and exact total, plus relationship requirements (ADR-0003/0004) and evidence. Gross scope error = ($ missed + $ wrongly included) ÷ $ eligible universe.
- **Answer keys:** hand-written per task, then reproduced by a deterministic reference solver from a formal rule. The build fails on any mismatch.

## 4. Why you can trust the keys (validity evidence, actual)
| check | result |
|---|---|
| Reference solver reproduces the hand-written answer | 36/36 tasks |
| Blind model review, Alp's Codex agent (answers committed before keys were opened) | **33/33** sets and totals |
| Blind model review, Luc's Codex agent | **18/18** (Atlas + pilot 12/12; Marlin + Harbor 6/6) |
| Defects those reviews found | 8 wording issues (Kestrel ×2, Tidewater, Ridgeway ×3, Harbor ×2); relationship requirements that asked for untested facts (18 groups narrowed); 5 oracle evidence sets that were not actually sufficient (generator fixed, now re-solved from the subset itself). **All fixed before any model run; no answer changed.** |
| Human verification | **None.** No human independently solved the tasks; key checks are the formal solver plus the two AI-agent reviews above |
| Practitioner (revenue-ops) review | **None available**: disclosed in §8 |
| Leakage guards | Validator rejects canonical IDs in model-visible text; model-facing loaders never read `private/`; the grader never imports the solver |
| Oracle integrity | Oracle values must equal the canonical world exactly (Layla's finding; tampering test) |
| Test suites | 28 data tests; Luc's 121 grader + runner tests; Layla's suite 197 tests |
| Change control | Dataset pinned (ADR-0002, all three approved); one post-pin key-annotation fix, made before any run and disclosed (v0.1.1) |

## 5. Findings that need no model run
- **Totals-only grading is unsafe on this data:** in **27/33 tasks** (6/9 pilot, 21/24 held-out), at least one *wrong* record set sums to exactly the correct total (`results/analysis/equal_dollar.md`).
- **Name matching fails:** a predeclared baseline that groups records by brand-name keywords gets exact scope on **2/33** tasks. On one of those, the scope is right but the total is wrong because it double-counts a duplicate renewal.

## 6. Model results
Model: `deepseek-ai/DeepSeek-V4.1-Flash` via Modal/Valkyrie, temperature 0, no retries, identical limits across
conditions. Decision rule and ceiling note were recorded before any run (ADR-0001, ADR-0002). Every number below comes
from Luc's frozen grader (6937432). Two operators (Alp's agent and the Codex grading agent) graded independently and got
byte-identical scores; replay passed `cmp`.

### 6.1 Pilot (9 tasks × B/C, one run each; prompt v1; Valkyrie run 9a204ac2; dataset v0.1.0)
| metric | B (all raw records) | C (facts-only oracle) |
|---|---:|---:|
| **record set exactly right** (nothing missing, nothing extra) | **7/9** | **2/9** |
| exact scope, strict (frozen grader: also requires every cited ID to be valid) | 7/9 | 0/9 † |
| total correct | 7/9 | 2/9 |
| right total, wrong records | 0 | 0 |
| mean gross scope error | $21,667 | $81,111 |
| mean normalized scope error | 5.2% | 14.1% |

† Instruction gap found in calibration, before the pilot: prompt v1 did not tell condition C to cite `oracle:` fact IDs
as evidence, and gave A/B no relation vocabulary. The 2 C runs with the right records failed strict exact scope only
on rejected citations. Relationship (A/B) and evidence (C) metrics are **not interpretable** for the pilot. Held-out
runs use prompt v2 (ADR-0005), which adds those two instructions identically in every condition.

**What went wrong (audit view).** In C, the model added a **look-alike company** in **6 of 9** runs: Helix Health
Partners ×2, Orionis Software ×2, Quantum Freightworks ×2. Each only *sounds* like the group, and none is owned by it.
In B it did this **0 times**. Both conditions made ownership-timing errors on Orion (Vantage Sensors, Keel Marine).
A plausible reading: the raw records state that these companies are unrelated, while the fact sheet simply contains no
ownership link, and the model does not treat a missing link as "not owned". **Caution:** 9 tasks, one run each, one
model. This is a pilot observation, not an estimate.

**Gate (ADR-0001 rule 2):** a reproducible C scope error. Helix t02 in C added Helix Health Partners in both the
calibration run and the pilot run under the same settings → PROCEED to held-out (B/C; condition A not verified in time,
so it was not run).

### 6.2 Held-out (24 tasks × B/C, one run each; prompt v2; Valkyrie run 544bb746; dataset v0.1.1)
| metric | B (all raw records) | C (facts-only oracle) |
|---|---:|---:|
| **record set exactly right** (= strict exact scope under prompt v2) | **12/24** | **11/24** |
| total correct (scorable runs) | 12/23 | 11/24 |
| right total, wrong records | 0 | 0 |
| mean gross scope error | $49,375 | $66,458 |
| mean normalized scope error | 9.7% | 15.5% |
| changed-record transition accuracy | 60.0% | 66.0% |
| required relationship recall | 84.7% | 90.3% |
| factual relationship precision | 96.5% | 100.0% |
| evidence valid | 23/23 | 24/24 |
| invalid outputs | 1 (Marlin t01: hit the output-token limit) | 0 |

| family | B | C |
|---|---:|---:|
| commercial (who signs vs who deploys, resellers) | 5/9 | 5/9 |
| **temporal** (acquisitions, transfers, boundary dates) | **3/9** | **1/9** |
| contracts (replacement vs incremental, drafts) | 4/6 | 5/6 |

Right in both conditions: 9/24 tasks. Wrong in both: 10/24.

**Findings (one model, one run per cell; read as descriptive):**
1. **Not saturated.** The model gets the exact record set right on about half the held-out tasks, and 10 of 24 tasks are wrong in both conditions.
2. **Handing over every true fact does not fix it.** In C the model's relationship claims are 100% factually precise and cover 90% of the required relationships, yet it picks the wrong record set in 13 of 24 tasks (B: 12 of 24). The failure is in applying the question to known facts, not in finding them.
3. **Timing is hardest.** Temporal tasks: 3/9 (B) and 1/9 (C). Typical errors: counting a clinic after it was transferred out of the division (Cobalt), counting QuarryTech deals outside the window when Granite owned it, and mis-dating the Fennel acquisition against contract signatures (Ridgeway).
4. **Who signs vs who deploys:** e.g. counting a non-owned franchisee because a group procurement company signs for it (Kestrel), or an outside customer because a group distributor resells to it (Harbor). Look-alike names still appear (Fennel & Co Brokerage, Kestrel Air Charter), less often than in the pilot.
5. **The pilot's large B-vs-C gap did not replicate.** Pilot 7/9 vs 2/9 used prompt v1; held-out 12/24 vs 11/24 used v2, which adds the relation vocabulary and the oracle citation format in every condition. The two batches are not directly comparable.
6. **No live run hit the equal-total trap** (right total, wrong records = 0). The trap exists structurally in 27/33 tasks, so totals-only grading *could* be fooled, but these runs did not show it.

### 6.3 Other models (held-out B only, different settings)
- **GPT-5 mini** (Vercel AI Gateway, 8,192-token cap, provider-default temperature; Valkyrie run 86f03816-61d2-4ebd-b9b0-b9fbd93dd465): exact record set **12/24**, total correct **23/24**. In the other 11 tasks it reported the right total but its answer cited IDs the grader cannot validate (account, legal-entity and ownership rows), so exact scope fails. A totals-only grader would have passed all 11. We have not yet separated wrong record lists from malformed citations.
- **GLM-5.4 and Kimi K3.1 Pro** at the matched 2,048-token cap: no usable submission on any of the 24 tasks (every response hit the output limit). This reflects our token cap, not their reasoning. With 8,192–16,384 tokens they returned valid JSON in a pilot diagnostic, which is excluded from results.


Every stored batch is listed with its category in [`results/README.md`](../results/README.md). The GLM-5.4 and Kimi K3.1 Pro held-out batches are *incomplete*: they are reported as run status, never as accuracy. The single-task 8,192- and 16,384-token runs are *diagnostics* and the GPT-5 mini Helix run is a *smoke* test; all three are excluded from every comparison above.

## 7. Real failures, explained
### Held-out: Kestrel t02 (B and C)
**Question:** Kestrel group *end-customer* open pipeline: deals **deployed at** a Kestrel group company, whoever signs.
**Correct:** 4 deals = **$215,000**. **Model:** also counted **Brightwater Inns** ($40,000), a franchisee Kestrel does
**not** own, because Kestrel Procurement (a group company) signs for it. B: $255,000. C, given every true fact: $280,000
(it also added Brightwater's own $25,000 deal). The question says "deployed at", and the model counted who *signed*.

### Pilot: Helix t02, condition C
**Question:** Helix Holdings group *direct-sales* open pipeline: the end customer **and** the contracting party must both
be Helix group companies; exclude deals through outside distributors.
**Correct:** D001 + D003 = **$190,000** (D003 counts because Brightpath is wholly owned even though the CRM shows no parent).
**Model (given every true fact):** D001 + D003 + **D004 Helix Health Partners LLC ($110,000)** = **$300,000**, a 58%
overstatement. Its submitted relationships named Helix Health Partners as D004's end customer and contracting party, and listed
exactly the three real Helix ownership links, none of which reaches Helix Health Partners. It counted the company anyway, apparently
because of the name. With raw records (B), the same model got this task exactly right. The identical error appeared in
the earlier calibration run.

## 8. Limitations (stated plainly)
- **Small and synthetic:** 33 scored tasks in 11 invented worlds written by one team. Confidence intervals are wide; differences of a few tasks are not meaningful.
- **No practitioner review.** Realism is supported only by two AI-agent reviews (realism ratings mostly 3–4/5), not by revenue-operations experts or any human reviewer. We claim the benchmark measures the errors we built in, not that it matches real company data.
- **No human verification:** no person independently solved the tasks against the keys. Key correctness rests on the formal solver and two independent AI-agent reviews.
- **Grading operator:** Luc wrote the grader independently of the data. After he left (~16:05) it was *operated* by an AI agent under the data steward's direction, with scoring code frozen at his commit (6937432). Grading and data authorship were therefore not run by independent people for the final batches.
- **One model family** (DeepSeek V4.1 Flash) unless more are added; results may not transfer to other models.
- **Possible ceiling:** a frontier coding agent solved all 33 tasks given full records and unlimited deliberation (≈ condition B for a strong model). If B or C saturates, we report that as a ceiling result. Tasks were not made harder in response.
- **Condition A (search) was not run:** its search tools were not verified in time. B and C say nothing about retrieval.
- **Pilot used prompt v1** with an instruction gap (no relation vocabulary in A/B; C not told to cite `oracle:` IDs). Pilot relationship and evidence metrics are not interpretable; held-out uses v2. Actual compute spend could not be verified from our session (sponsored Modal credit).
- **Prior work overlaps** (RevenueBench, CRMArena: entity disambiguation, account ownership, CRM queries; see `docs/RELATED_WORK.md`). Our contribution is narrower: *the same world asked contrasting objectives*, a *matched facts-only oracle condition*, and *exact-scope grading* that catches right-total/wrong-records answers.

## 9. Reproduce
```bash
python3 -m revenuescope.data.build                      # rebuild every world; fails if solver != hand answer
python3 -m revenuescope.data.validate                   # schema + semantic validation of all environments
uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data
python3 -m revenuescope.data.equal_dollar               # §5 equal-total analysis
python3 -m revenuescope.solver.baseline_name_match      # §5 baseline
python3 -m revenuescope.data.audit_runs <raw.jsonl>     # §7 failure traces (audit view, not the score)
```
Dataset: tag `dataset-candidate-v0.1.1` (data/manifest.json `dataset_hash`).

## 10. 90-second pitch (script)
1. "Ask 'how much pipeline does Atlas have?' The answer depends on what you mean: deployed at Atlas, sold directly to Atlas, or sold through a reseller. Same records, three different correct answers." *(show §2 table)*
2. "Agents get graded on totals. Here's a wrong answer that totals exactly $120,000, the distributor's own deal plus a look-alike company. On our data that trap exists in 27 of 33 tasks. So we grade the exact record set." *(show the trap)*
3. "RevenueScope: 33 tasks in 11 fictional companies, each asked three contrasting questions over messy CRM, Slack and finance records. Three conditions separate *finding* facts from *applying* the question; condition C hands the model every true fact and still checks whether it picks the right records."
4. "We checked our own answer keys hard: a formal solver, two blind agent reviews (33/33 and 18/18) that also caught 8 wording issues and two kinds of answer-key annotation defect, all fixed before any model run, and a pinned, versioned dataset."
5. "On 24 held-out tasks, DeepSeek V4.1 Flash picked exactly the right records only half the time: 12 of 24 with raw records, 11 of 24 even when we handed it every true fact. With those facts its relationship claims were 100% accurate, and it still chose the wrong records in 13 tasks. Example: asked for deals *deployed at* Kestrel companies, it counted a franchisee Kestrel doesn't own, because Kestrel's procurement arm signs for it. Timing is hardest: 1 of 9 temporal tasks with the facts in hand."
6. "Limits: synthetic, small, no practitioner review yet. Next: practitioner validation and more model families."
