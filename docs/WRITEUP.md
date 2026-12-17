# Submission write-up (paste into the form)

> Submitted to the Cornell Frontier AI Evals hackathon on 2026-12-05 (release `v0.1-hackathon`). Kept as submitted; later changes are listed in [RELEASES.md](RELEASES.md).

## Form fields
- **Project name:** RevenueScope
- **One-line summary:** Measures whether AI agents pick the *exact* financial records a revenue question requires, not just a plausible total, across messy CRM, Slack and finance data. A strong open model gets the exact record set right on only about half of held-out tasks, even when handed every true fact; it fails mostly on ownership timing and who-signs-vs-who-deploys.
- **Tracks:** *(choose: the finance / business-operations track, plus any general track)*
- **GitHub repository:** *(public URL)*
- **Demo video:** *(link)*
- **Models evaluated:** deepseek-ai/DeepSeek-V4.1-Flash
- **Number of tasks:** 33 scored (9 pilot + 24 held-out), plus 3 development tasks
- **Grader:** Deterministic code grader, no LLM judge. Submitted record IDs are mapped through a fixed alias table (no fuzzy repair) and must equal the correct record set exactly; the total must match to the cent. Typed relationship claims and evidence citations are checked against the world's facts. Re-grading is byte-identical.
- **Valkyrie org and run ID:** team16 / 544bb746-4924-47da-b3b5-0ea7a3b83aae (held-out); pilot 9a204ac2-3f2d-42f2-b7cd-805f418d8204

---

## What we measure
Revenue teams constantly answer questions like "how much open pipeline does this customer group have?" The right answer
depends on the question. Is a deal counted because the customer *deploys* the product, because a group company *signs*
for it, or because a reseller sells to it? Does a subsidiary acquired in June count for a deal created in March?
RevenueScope measures whether an AI agent selects **the exact set of atomic financial records** a precisely worded
objective requires, from fragmented CRM, Slack and finance exports with no shared customer IDs, and computes the right
total. Every fictional company world is asked **three contrasting objectives over the same records**, so the agent must
change *which records belong*, not restate a number. Three conditions separate failure modes: **A** search tools,
**B** all raw records, **C** a facts-only oracle that lists every true entity and relationship (no answers). If a model
fails in C, it found the facts but misapplied the question.

## Why existing evals miss it
Revenue and CRM agent benchmarks (RevenueBench by Snorkel AI/Rox; Salesforce's CRMArena) already test entity
disambiguation, account ownership and CRM queries, and we overlap with them ([related-work audit](https://github.com/AlpKincak/revenuescope/blob/main/docs/RELATED_WORK.md)). Three things they
do not isolate:
1. **Objective-conditioned scope.** The same records, asked three questions, have three different correct memberships. We score whether records move in and out correctly across objectives, not one answer per world.
2. **Totals hide wrong answers.** In **27 of our 33 tasks**, at least one *wrong* record set sums to exactly the correct total, so outcome-only grading would pass it. We grade the exact record set.
3. **Finding vs applying.** The matched facts-only oracle condition (C) separates "could not find the relationship" from "had the relationship and still applied the objective wrongly".

## Tasks
- **33 scored tasks in 11 fictional worlds** (3 pilot, 8 held-out) in three families. **Commercial:** end customer vs contracting party, resellers, captive distributors, procurement subsidiaries. **Temporal:** acquisitions, divestitures, intra-group transfers, records dated exactly on boundary days. **Contracts:** replacement vs incremental amendments, drafts, cancellations, duplicate renewals. Every world includes look-alike company names.
- Each task is a public JSON spec (objective, reporting date, metric, allowed record types) over `visible/` CRM, Slack and finance JSONL with local IDs. Answer keys are private: the correct record set, the total in integer cents, required relationship claims, and sufficient evidence sets.
- **Keys are double-derived.** Each key is hand-written, and a deterministic reference solver reproduces it from a formal rule; the build fails on any mismatch. A blind AI-agent review matched all 33 keys before any model run, and a second matched the 18 it checked. These reviews found 8 wording issues and 2 kinds of annotation defect, all fixed before any run, with no answer changed. The dataset is pinned and versioned (`dataset-candidate-v0.1.1`).
- **Why it matters:** pipeline and contract value feed forecasts, quotas and board reporting. In our pilot, one look-alike company inflated a group's direct pipeline from $190,000 to $300,000 (+58%).
- **Honest gaps:** no revenue-operations practitioner and no human reviewer has validated the tasks yet.

## Grader
Code only, no model judge. Written by a teammate independently of the data, and it never imports the reference solver.
- **Exact scope:** submitted IDs are mapped through the alias table (several source IDs can name one deal; duplicates are de-duplicated, never fuzzily repaired) and must equal the correct record set. Strict exact scope also requires every cited ID to be valid.
- **Total:** must equal the key to the cent. We also report gross scope error: dollars missed plus dollars wrongly included, over the eligible universe.
- **Relationships and evidence:** typed claims (owns, reseller_for, end_customer_of, …) are checked under written date and transitivity rules (ADR-0003/0004). Evidence must cite real source records.
- **Trust:** 224 tests (data, grader, runner, integration). Two independent operators graded the pilot with byte-identical results. `bash scripts/reproduce.sh` reruns validation and tests, and re-grades every committed batch byte-identically, in one command with no credentials. Invalid model outputs and infrastructure failures are kept separate.

## Results
DeepSeek V4.1 Flash on Modal via Valkyrie; temperature 0, no retries, identical limits across conditions.

**Pilot (9 tasks × B/C):**
| | B: all raw records | C: facts-only oracle |
|---|---:|---:|
| Record set exactly right | 7/9 | 2/9 |
| Total correct | 7/9 | 2/9 |
| Mean gross scope error | $21,667 | $81,111 |

Given a clean list of every true fact, the model counted a **look-alike company** (Helix Health Partners, Orionis Software, Quantum Freightworks) in **6 of 9** runs. With the raw records it never did. The raw records say these companies are unrelated; the fact sheet just lacks an ownership link, and the model does not treat a missing link as "not owned". Both conditions mis-timed an acquisition and a divestiture on the Orion world.

**Held-out (24 tasks × B/C; Valkyrie run 544bb746):**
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

- **Not saturated:** the exact record set is right on about half the tasks; 10 of 24 are wrong in both conditions.
- **Facts are not the bottleneck:** in C the model's relationship claims are 100% factually precise with 90% recall of required relationships, yet 13 of 24 record sets are wrong. It knows who owns whom and still misapplies the question.
- **Timing is hardest** (temporal 3/9 and 1/9). Example (Kestrel t02): asked for deals *deployed at* Kestrel companies, the model counted a franchisee Kestrel doesn't own because Kestrel's procurement arm signs for it: $255,000–$280,000 instead of $215,000.
- The pilot's B-vs-C gap (7/9 vs 2/9) used an earlier prompt and did not replicate on held-out. No live run had the right total with wrong records; the trap is structural (27/33 tasks) but did not occur here.

**Other models (held-out, condition B only; different settings, so not a matched comparison):**
- **GPT-5 mini** (Vercel AI Gateway, 8,192-token cap, provider-default temperature; Valkyrie run 86f03816-61d2-4ebd-b9b0-b9fbd93dd465): exact record set **12/24**, total correct **23/24**. In the other 11 tasks it reported the right total but its answer cited IDs the grader cannot validate (account, legal-entity and ownership rows), so exact scope fails. A totals-only grader would have passed all 11. We have not yet separated wrong record lists from malformed citations.
- **GLM-5.4 and Kimi K3.1 Pro** at the matched 2,048-token cap: no usable submission on any of the 24 tasks (every response hit the output limit). This reflects our token cap, not their reasoning. With 8,192–16,384 tokens they returned valid JSON in a pilot diagnostic, which is excluded from results.

**Limitations:** one fully matched model (others ran B only or under different caps); small, synthetic data; one run per cell; condition A (search) not run; the pilot prompt omitted the relation vocabulary and the oracle citation format (fixed for held-out); no practitioner or human validation.

**Repo (one-command rerun):** https://github.com/AlpKincak/revenuescope · **Full report:** https://github.com/AlpKincak/revenuescope/blob/main/docs/REPORT.md
