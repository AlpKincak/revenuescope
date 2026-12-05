# RevenueScope

Evaluating Task-Conditioned Entity Reasoning in Revenue Agents

Research and implementation plan | Version 3.0 | Revenue track | Proposed design

## Executive summary

RevenueScope asks whether AI revenue agents can discover previously unknown business relationships across fragmented applications, determine which relationships are relevant to a specific business objective, and use them to select the correct financial records. The same business world supports multiple questions with different correct scopes. We hold the facts constant, change the objective, and measure whether the agent changes its search, relationship selection and final answer appropriately.

The primary evaluation is end-to-end: the agent sees realistic records, not a resolved graph. A matched oracle condition supplies correct identities and underlying relationships, but never the answer. Comparing these conditions helps diagnose whether errors arise from missing evidence, identity matching, relationship discovery or application. It is not necessary for oracle models to fail for the benchmark to be valuable.

Hackathon recommendation: validate the capability gap with a small paired pilot, build a deterministic grader and a minimal read-only environment, then complete a held-out model comparison. Prioritize evidence over infrastructure. All numerical targets below are proposed, not completed results.

## 1. Research objective and hypotheses

Primary question: Can AI revenue agents discover task-relevant relationships across fragmented business applications and correctly adapt their entity and financial-record selection when the business objective changes?

Diagnostic question: When agents fail, how much can we explain through evidence retrieval, entity resolution, relationship discovery, task-conditioned scope selection and arithmetic?

H1 — Discovery: agents will sometimes miss or misidentify task-relevant relationships even when the source records contain sufficient evidence.

H2 — Application: correct entity identification and relationship discovery may not be sufficient for correct scope selection. Some agents may still apply a valid relationship to the wrong objective.

H3 — Adaptation: agents may reuse an inappropriate entity grouping across different objectives or change answers unnecessarily under meaning-preserving paraphrases.

These are hypotheses, not assumptions. The oracle can reveal a discovery bottleneck even if oracle accuracy is perfect. If both conditions saturate, report the ceiling effect and revise only fresh development tasks; do not tune the held-out set to produce failures.

## 2. What is actually being evaluated?

Entity resolution asks who is who: whether two records refer to the same underlying company, contract or opportunity. Relationship discovery asks how distinct entities are connected: ownership, reseller arrangements, contracting parties, effective dates or amendments. Task-conditioned reasoning asks which of these connections matter for a specific business decision.

Unknown means unknown to the agent at the start, not unknowable. Every required relationship must be supported by accessible records or defensible inference from them. The underlying business facts are fixed; a relationship's relevance, and sometimes the derived grouping or attribution, changes with the objective. The benchmark does not test ambiguous intent or missing information that makes an answer impossible.

A successful agent retrieves sufficient evidence, resolves relevant records, discovers the relationships needed for the task, applies the correct business inclusion rules, and returns the right atomic record set and value. It need not reconstruct every relationship in the business.

## 3. Signature experimental design

Create groups of three objectives over an identical fictional business environment. Keep the target entity, reporting date and metric constant where possible, while varying the relationship or inclusion rule. For temporal tasks, intentionally vary the attribution date or time basis while keeping other factors fixed. Test each objective in a fresh session with identical tool access; pair outcomes afterward by environment ID. This measures sensitivity to objective changes, not in-session memory or task switching.

### Illustrative example: Atlas Group

Private ground truth: Atlas Group owns Atlas US and Atlas Europe. Meridian distributes to Atlas Europe. Atlas Consulting is unrelated despite its similar name. All opportunities are open. ACV is annual contract value in the open sales pipeline, not recognized accounting revenue.

- D001: Atlas US is end customer and contracting party; $120,000.

- D002: Atlas Europe is end customer; Meridian is contracting party; $80,000.

- D003: Meridian is end customer and contracting party; $50,000.

- D004: Atlas Consulting is end customer and contracting party; $70,000.

What the agent sees: CRM lists an $80,000 Meridian opportunity with a local ID. Slack refers to a purchase for “Atlas EU” through Meridian. Finance records identify Meridian as the contracting party and Atlas Europe Ltd. as the deployment customer. Account records establish Atlas Europe's parent. No single source provides the full canonical graph; the agent must link the evidence.

- Objective 1 — Atlas Group end-customer pipeline, including distributor-mediated sales: D001 + D002 = $200,000.

- Objective 2 — Atlas Group direct-sales pipeline, excluding distributor-mediated sales: D001 = $120,000.

- Objective 3 — Atlas Group indirect-sales pipeline, including only distributor-mediated sales: D002 = $80,000.

D002 remains the same opportunity, but its correct membership changes. D004 stays excluded throughout. A separate Meridian contracting-customer query (D002 + D003 = $130,000) is useful as an extension, not the core fixed-target contrast. This simple scenario explains the idea; held-out tasks must contain meaningful, realistic relational complexity.

### Additional contrast types

Add meaning-preserving paraphrases to a preselected subset: correct scope should remain unchanged. If time permits, construct matched counterfactual business worlds in which one evidence-supported fact changes, such as an acquisition closing date or contracting party. Hold the question constant and check that the correct answer changes. Keep this secondary to the core same-world objective contrasts.

## 4. Task families and difficulty

Family I — Overlapping legal and commercial relationships. Corporate hierarchies, contracting parties, end customers, distributors and shared services. Ask for different attribution scopes for the same target. Include similarly named unrelated firms and plausible but irrelevant links.

Family II — Temporal relationships. Acquisitions, divestitures and account ownership changes. Compare attribution under current ownership with ownership on the opportunity creation date. Specify effective dates, inclusive boundaries, reporting cutoff and the ownership rule.

Family III — Contract and opportunity relationships. Renewals, amendments, superseded versions, duplicate references and distinct opportunities with similar names. Compare current committed ACV, renewal pipeline and agreement scope. Define replacement versus incremental amendments, active status, date rules and the exact atomic financial record to sum.

Difficulty progression: Level 1 uses direct relationships and few distractors. Level 2 adds aliases, fragmented records and multiple edge types. Level 3 introduces multi-hop paths, overlapping structures or temporal changes. Level 4 combines selective traversal, exclusions, effective dates and deduplication. Do not create difficulty by making instructions unclear or adding irrelevant volume.

Each task specification must define its target, objective, financial unit, date basis, inclusion and exclusion rules, canonical answer set, expected amount, task-relevant relationships, sufficient evidence and business rationale. Explicitly distinguish genuine negative evidence from absent evidence. If multiple reasonable answers remain, revise or exclude the task.

## 5. Pilot before building the full benchmark

Construct three challenging development environments, one per family, with three matched objectives each. Manually check the underlying graphs, expected memberships, required evidence and totals. Start with three separate application record files plus a resolved graph version; a lightweight deterministic search wrapper can be added immediately if practical.

Pilot design: run the same nine tasks on three model families under complete fragmented-record information (B) and the relationship oracle (C). This is 54 planned runs. If constrained, begin with two models (36 runs). Add tool-mediated A on the same tasks as soon as the search wrapper works. B alone cannot establish retrieval performance.

Inspect the record selections and relationship assertions before the totals. Classify observed errors as missing evidence, identity mismatch, missed or false relationship, misapplied relationship, temporal or deduplication error, arithmetic error, invalid output or flawed task. Re-run representative failures under fixed settings; do not infer the model's internal reasoning from its explanation alone.

### Decision gate

- If B or A has reproducible scope errors and C improves, proceed: relationship discovery and/or retrieval and matching are meaningful bottlenecks. Use additional controls or traces to refine the attribution.

- If C also shows reproducible scope errors, proceed: there is evidence of a separate task-conditioned application weakness even with correct facts supplied.

- If both B and C are near-perfect, test a fresh, realistically harder development scenario and examine A. If all conditions remain near-perfect, report a ceiling effect or pivot the task family rather than manufacturing difficulty.

Deliverables: three checked graphs, nine task specs, raw outputs, paired scores, concrete failure examples and a documented decision. Keep all pilot environments separate from final test environments. Do not define a numerical go/no-go threshold after observing results; record the pilot decision rule before running.

## 6. Dataset and agent environment

Build canonical business reality first, then render it into fictional CRM, Slack and finance/contract records. Maintain a private mapping between local IDs and canonical entities/atomic financial records. Store typed relationships, effective dates, statuses and amounts in integer cents. A deterministic reference solver evaluates each task's explicit inclusion rule. Independently hand-check its outputs; the solver must not simply read a hard-coded answer.

- CRM: local account and opportunity IDs, aliases, pipeline status, amounts, representatives and references.

- Slack: realistic communications that reveal changes, indirect relationships and context. Avoid relying on ambiguous chatter as sole evidence when it cannot support a unique answer.

- Finance/contracts: billing and contracting entities, contract versions, effective dates, renewals and cross-reference identifiers.

Use deterministic, read-only search_crm(query), search_slack(query), search_finance(query), get_record(app, record_id) and submit_answer(answer) tools. Document search matching, ranking, pagination and limits; log every returned record. Ensure required evidence can be retrieved under the documented budget. Use fictional data only; real integrations and credentials are unnecessary.

Each task's private answer key should contain canonical included record IDs, total in cents, task-relevant relationship assertions (including required temporal qualifiers), accepted local-ID mappings, and one or more sufficient evidence sets. Annotate alternative valid evidence paths rather than requiring a single arbitrary derivation. Distinguish facts the agent must establish from optional supporting facts.

### Agent response contract

Require included_record_ids, total_usd_cents, evidence_record_ids and task_relevant_relationships. The latter should be structured as source ID, relationship type, target ID, optional effective dates, and supporting record IDs. The model uses observable IDs only; canonical IDs are permitted only when visible in that condition. A small fixed relationship vocabulary and explicit date convention simplify grading.

Example: the agent might submit a CRM opportunity ID, a total of 8000000 cents and a supported contracting-party assertion linking Meridian's observable account ID to that opportunity. The grader privately maps aliases to canonical IDs. Excluded records are optional diagnostics, not an enumeration requirement.

Keep the structured relationship request concise and consistent across matched conditions. It is an observable reporting requirement and may itself influence behavior; do not present it as access to the agent's hidden reasoning. In the oracle, relationship assertions are supplied facts used or selected for the task, not independently discovered.

## 7. Experimental conditions

A — End-to-end cross-platform (PRIMARY). The agent receives only the objective and read-only search tools over fragmented records. Tests retrieval, identity matching, relationship discovery and scope application jointly.

B — All raw records. Supply the same application records directly, without the canonical graph. Removes active search while retaining matching, discovery and application.

C — Relationship oracle (CORE CONTROL). Supply correct identity mappings, typed underlying relationships, validity dates, statuses and financial facts. Preserve distractors and do not supply task-specific selections, derived answer membership or totals. Tests application of supplied relationships.

B+ — Identity-only control (OPTIONAL). Supply canonical identity mappings alongside the same raw records but leave relationships for the agent to infer. Helps distinguish identity matching from relationship discovery. Keep fact content matched and avoid leaking hidden links.

D — Arithmetic control (OPTIONAL). Supply the correct selected records and values, but not their total; score arithmetic only. Do not compare its scope score with independently solved tasks.

E — Paraphrase robustness (OPTIONAL). Repeat a preselected subset with independently reviewed equivalent objective wording. Measure correctness and agreement; consistent wrong answers are not success.

Prioritize A and C on all held-out tasks, with B on a matched subset or all tasks if feasible. Hold prompts, output semantics, model versions, temperature, budgets and financial facts constant as far as possible. Randomize run order, isolate sessions and record actual token and tool usage. Controls change information presentation and available context, so differences diagnose likely bottlenecks rather than proving a pure causal decomposition.

## 8. Metrics and deterministic grading

Primary metric — exact entity-scope accuracy. For predicted canonical financial-record set P and ground truth G, a task passes scope scoring when P = G. Report strict task success separately: exact scope, correct total, valid required output and the frozen evidence validity policy. Invalid or fabricated IDs fail; report invalid-response rates separately.

Scope diagnostics — precision, recall and F1 = 2|P ∩ G| / (|P| + |G|). Both sets empty scores 1; only one empty scores 0. Deduplicate accepted local aliases before set scoring and separately record duplicates. Duplicate overcounting fails strict scoring; declare harmless-alias policy before runs.

Signature metric — objective-conditioned transitions. For each matched pair, label every atomic record stay-in, stay-out, enter or exit. A transition is correct only when both predicted membership states are correct. Report accuracy on genuinely changed records, per-class transition accuracy, and paired exact-scope success. Average within each environment, then across environments to avoid treating correlated tasks as independent.

Relationship discovery diagnostics — compare asserted typed edges and qualifiers against private ground truth, separately checking task relevance. Report recall of required task-relevant relationships, precision of factual assertions, false relationship rate and evidence-supported relationship accuracy on an audited subset. Accept alternative sufficient relationship/evidence paths defined before testing; do not penalize a true but unnecessary assertion as a false fact. Report irrelevant assertions separately. Measure retrieval coverage of sufficient evidence sets in A. Report scope accuracy conditional on correct reported relationship discovery, including sample sizes; these are diagnostics, not proof of causation.

Financial scope error — sum the absolute task-relevant value of every wrongly included or excluded atomic record (the symmetric difference of P and G). Report dollars and normalized gross error relative to total eligible gross value where nonzero. This measures potential financial misattribution, not realized losses. Use nonnegative ACV values for the MVP and integer cents for arithmetic.

Equal-dollar trap: Atlas direct pipeline is D001 ($120,000). An agent selecting D003 + D004 also reports $120,000, but its scope F1 is 0, strict success fails and gross scope error is $240,000: $120,000 omitted and $120,000 incorrectly included.

Other diagnostics: numerical accuracy, paraphrase consistency and correctness, evidence support, tool calls, tokens and latency. Do not collapse these into an arbitrary weighted composite. A cited ID must exist and, in A, have been retrieved; existence alone does not establish support. Use explicit evidence rules or human audit to evaluate support.

## 9. Proving the grader and tasks are trustworthy

Implement the scorer independently of rendering and validate against hand-labeled fixtures. Use a symbolic reference solver over explicit business rules to verify solvability and expected scope; do not call the answer-generating solver an independent model baseline. If adding a separate heuristic baseline, define it before evaluation, such as name matching plus naïve group aggregation.

- Correct scope and amount pass; coincidentally correct total with incorrect scope fails; correct scope with wrong amount passes scope only.

- Wrong, malformed or fabricated IDs fail; valid alias and order changes follow declared policy; duplicate overcount fails; true empty scope with zero passes.

- Wrong edge direction, wrong relationship type, incorrect temporal qualifier and missed required relationship are detected. Valid alternative evidence routes are accepted; unsupported or unretrieved citations are flagged.

- Test enter/exit transitions, equal-dollar swaps, acquisition date boundaries, superseded amendments, multi-hop relationships, and intentionally irrelevant but valid connections.

Validate the solver, renderer completeness, canonical mapping, search discoverability, schema parser, evidence checks and scorer separately. Save test output and manually solve a sample of final scenarios independently. Freeze grader policy before the final run.

### Independent practitioner review

Ask a revenue-track mentor or revenue operations practitioner to independently solve three to five representative challenging tasks from the source facts, without the answer key. Record their role, task IDs, selected records, totals, relationship interpretations, realism assessment and why errors matter. Resolve disagreements through explicit task definitions and revalidation, or remove the task. Team cross-review is valuable but is not independent expert validation; disclose if an external reviewer is unavailable.

## 10. Held-out experiment and analysis

Target eight distinct held-out business environments, three objectives each (24 tasks), three applications and three accessible model families. Minimum viable final set: five distinct held-out environments, three objectives each (15 tasks). Keep pilot and development environments separate. Build varied worlds rather than simple renamings of the same template.

A+C requires 144 final runs at the target (24 × 3 × 2), or 90 at the minimum (15 × 3 × 2). Full A– C requires 216 target runs. Pilot, repetitions and optional controls are additional. Estimate costs after a small smoke test, select a predeclared matched subset for optional conditions, and report missing runs and comparable denominators.

Freeze dataset, task specs, prompts, tools, model IDs/settings, seeds, budgets and grading policy before final runs. Log raw outputs, tool traces, errors, tokens and costs. Repeat a representative set of tasks to examine stability if budget permits. With five to eight independent environments, treat findings as descriptive pilot evidence, not broad claims of statistical significance. If using exploratory uncertainty intervals, resample entire environments.

### Results to present

- Grouped exact-scope and strict-success bars by model and matched condition; show actual model versions and denominators.

- Task-relevant discovery recall, changed-entity transition accuracy and paired exact-scope success; show where agents fail to adapt.

- Gross scope error and a real trace demonstrating how wrong attribution can be hidden by a correct numerical total.

- Representative actual failures and counterexamples with correct vs predicted relationships, selected IDs, totals and evidence. Include an oracle comparison to illustrate the likely bottleneck.

If oracle errors persist, highlight relationship application; if oracle performance rises sharply, investigate discovery and matching; if A is much worse than B, investigate search. If models do not separate, explain observed ceiling effects, shared failure modes or uncertainty. Never invent results or claim the pilot proved a hypothesis before it was run.

## 11. Originality and positioning

The proposed contribution is a revenue-specific controlled diagnostic of task-conditioned relationship discovery and application: the same world, paired objectives, explicitly graded task-relevant relationships and financial records, and matched resolved-graph controls. Cross-app retrieval, entity matching, graph reasoning, deterministic grading and contrastive tests individually have precedents; do not claim they are new.

Prior-art audit leads from V2.0: FinInteract (financial ambiguity and intent clarification); RevenueBench (end-to-end revenue workflows); CRMArena-Pro (CRM tasks); and Contrast Sets (controlled input changes). Inspect the nearest released task examples, scoring and conditions, not just abstracts. In the README, document overlap and exactly what our matched objectives, discovery annotations and controls add. These are candidate comparison directions; task-level novelty is not yet established.

For judges: our objective is already clear, and the underlying relationship structure is initially hidden. We test whether an agent discovers the right links for that objective and selects the right scope, then use an oracle to determine whether giving it the links helps. A model can find the right companies but still attribute the wrong financial records.

## 12. Implementation and team plan

Use Python and JSON, with Inspect AI if it matches the hackathon's submission requirements; confirm the required evaluation framework before building. Prefer manually authored, validated scenarios over a large procedural generator. NetworkX is optional. An elaborate dashboard is not needed.

Repository layout: data/{ground_truth,crm,slack,finance,tasks}; environment/{tools,search}; evaluation/{runner,oracle,grader,metrics}; tests/; results/; README.md. Add a generator only after scenario semantics are stable. Provide pinned dependencies, a secret-free configuration template, run/test commands, model and condition manifests, metric definitions, sanitized raw traces and dataset version.

### Workstreams

Person 1 — Domain and data: author the three pilot graphs and held-out worlds, define relationship and scope rules, annotate evidence and answer keys, lead practitioner validation and implement the reference solver.

Person 2 — Environment and execution: implement deterministic tools, runner, conditions A/B/C, model configuration and trace logging. Verify tool discoverability and framework requirements.

Person 3 — Grading and analysis: implement independent scorer, relationship and transition metrics, adversarial tests, matched-run analysis and judge-ready figures.

All three: independently solve pilot tasks, cross-check definitions and scope answers, review one another's artifacts and agree on the freeze criteria. No one should be blocked waiting for a large simulator.

### Execution gates, in order

1. Pilot first: author the three graphs and run B/C on matched objectives. Add a minimal A wrapper. Gate: meaningful evidence of a bottleneck or a documented ceiling/pivot decision.

2. Expert review and related-work audit: validate the hardest tasks, confirm framework rules and document overlap. Gate: unique defensible answers and a precise contribution.

3. Build core benchmark: held-out scenarios, app records, tools, A/C runner, scorer and evidence annotations. Gate: end-to-end smoke test on development data.

4. Verify and freeze: adversarial tests pass, independent answers agree, relevant evidence is discoverable, and final specs/configuration are pinned.

5. Run matched final evaluations: retain failures and trace logs; complete A+C first, then B and optional controls as resources allow.

6. Present: actual results, a compelling failure trace, limitations, expert validation and reproducible code. Add polish only after these exist.

## 13. What the judges need to see

Better than what exists: task-level prior-art audit, controlled objective contrasts, relationship-discovery metrics and a matched oracle comparison revealing a meaningful capability gap or informative negative result.

Expert-quality tasks: realistic revenue scenarios with unambiguous definitions, independent practitioner answers where possible, and a concrete business rationale.

A grader you can trust: deterministic exact-set scoring, relationship and evidence checks, independently verified answer keys, adversarial tests and the equal-dollar trap demonstration.

Results that separate models: matched runs, actual model IDs, per-condition and per-environment scores, transition and discovery breakdowns, and an explanation if models perform similarly.

Built the way good evals are: standard framework or documented equivalent, frozen held-out dataset, reproducible commands, pinned settings, logs and clean separation between model-visible evidence and ground truth.

## 14. Final pitch and non-negotiables

Revenue agents often have to piece together business relationships from disconnected records. Knowing who a customer is does not tell an agent which deals belong to that customer for every business decision. RevenueScope keeps the business reality fixed, changes the objective, and tests whether the agent finds and applies the appropriate relationships. By grading the underlying records and comparing end-to-end performance with a resolved-relationship control, we expose and diagnose errors that correct-looking dollar totals can hide.

Non-negotiables: unknown relationships in the primary evaluation; same-world objective contrasts; task-relevant relationship/evidence annotations; deterministic scope and amount grading; a matched oracle control; independent answer verification; actual held-out results; and honest reporting. Extra task families, large generators, paraphrases, counterfactuals and dashboards are secondary.

Status and limitations: this is a proposed plan derived from RevenueScope V2.0 and the team's clarified research vision. No model runs, practitioner reviews, grader tests or task-level novelty audit are claimed complete. Exact submission rules, available models, costs and time budget must be confirmed. The proposed sample size supports a focused hackathon demonstration, not population-level claims.
