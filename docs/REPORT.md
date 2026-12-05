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

## 6. Model results — PENDING
Model: `deepseek-ai/DeepSeek-V4.1-Flash` via Modal, temperature 0, identical limits across conditions (Layla's
manifest). Decision rule and ceiling note recorded before any run (ADR-0001, ADR-0002).

Table generated from Luc's grader output (no numbers typed by hand):
`python3 -m revenuescope.data.report_table <environment-metrics.csv> --metrics exact_scope,...`
Every cell shows n (runs with a value) next to observed runs, so invalid outputs stay visible. Charts:
Luc's analysis `--plots` (scope and strict success, transitions, relationships, financial error, evidence).
Headline "right total, wrong records" count: from Luc's metrics if exported, otherwise the audit cross-check
summary at the top of `audit_runs` output (labeled unofficial).

Smoke (calibration, not a result): Helix t02 B and C both stopped normally (6.6 s / 4.2 s) but wrapped JSON in
Markdown fences → recorded `invalid_output` by the strict runner. Structured-output calibration (ADR-0005,
proposed) is decided before any smoke content is graded; the two original rows stay in the log.

| split | condition | observed runs | exact scope | … |
|---|---|---:|---:|---|
| pilot | B / C | PENDING | | |
| held-out | A / B / C | PENDING | | |

Per-family breakdown (commercial / temporal / contracts): PENDING.
Objective-conditioned transitions (did the model move records in and out correctly across t01/t02/t03): PENDING,
from `python3 -m revenuescope.data.audit_runs`.

## 7. One real failure, explained — PENDING
Chosen from real runs with `python3 -m revenuescope.data.audit_runs <raw.jsonl> --out results/analysis/audit_<batch>.md`:
the task, what the model included and missed (company names and dollars), whether its total still matched, and the
business rule it broke. Prefer a held-out run in condition C (facts given, objective misapplied).

## 8. Limitations (stated plainly)
- **Small and synthetic:** 33 scored tasks in 11 invented worlds written by one team. Confidence intervals are wide; differences of a few tasks are not meaningful.
- **No practitioner review.** Realism is supported only by two AI-agent reviews (realism ratings mostly 3–4/5), not by revenue-operations experts or any human reviewer. We claim the benchmark measures the errors we built in, not that it matches real company data.
- **No human verification:** no person independently solved the tasks against the keys. Key correctness rests on the formal solver and two independent AI-agent reviews.
- **Grading operator:** Luc wrote the grader independently of the data. After he left (~16:05) it was *operated* by an AI agent under the data steward's direction, with scoring code frozen at his commit (6937432). Grading and data authorship were therefore not run by independent people for the final batches.
- **One model family** (DeepSeek V4.1 Flash) unless more are added; results may not transfer to other models.
- **Possible ceiling:** a frontier coding agent solved all 33 tasks given full records and unlimited deliberation (≈ condition B for a strong model). If B or C saturates, we report that as a ceiling result. Tasks were not made harder in response.
- **Retrieval is measured only in condition A.** If A is not run, B and C cannot say anything about search.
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
5. *(results slide: §6 headline + §7 failure trace, or, if no live runs, "live runs were blocked by compute access; here is the pipeline end to end on mock runs")*
6. "Limits: synthetic, small, no practitioner review yet. Next: practitioner validation and more model families."
