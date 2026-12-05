# RevenueScope V3.0

Parallel engineering and coding-agent playbook

Alp, Layla and Luc | Operational specification v1.0

## 0. How to use this document

This is the engineering companion to the final RevenueScope V3.0 research roadmap. The roadmap defines what we evaluate; this playbook defines how three humans and their Claude Code/Codex sessions implement it without incompatible assumptions. Use both as repository context.

Proposed assignments: Alp = domain/data and integration steward; Layla = environment/runner; Luc = grading/analysis. These are proposed rather than confirmed assignments; swap names before bootstrap if needed. Paths, commands and schemas below are specifications to implement, not assertions about existing code. All three must ratify the shared contract before feature development.

The central rule: agents communicate through committed interfaces, executable fixtures, issue tickets, decision records and reviewed changes. An agent's private conversation or uncommitted local work is not shared context. No one may silently invent a field, change a scientific definition, or overwrite a teammate's work.

## 1. Research invariants

Primary condition A: agents discover unknown task-relevant relationships through fictional CRM, Slack and finance records and select the correct atomic financial records for an unambiguous business objective. Three objectives share one underlying world; only the objective or intentionally controlled time basis changes. Each objective runs in an independent session.

Condition B supplies all raw records; C supplies correct identities, typed relationships, dates and financial facts, but not the selected records or totals. Optional B+ supplies identity mappings alone; D tests arithmetic with correct selections supplied; E tests equivalent paraphrases. A/C are core. B on a predeclared matched subset is strongly recommended to distinguish active search from discovery/matching. A perfect C is not failure if A/B show meaningful errors.

Preserve task-relevant relationship/evidence annotations, deterministic exact scope and strict success, changed-membership transitions, gross financial scope error, held-out worlds and reproducibility. Do not confuse observed relationship assertions with hidden reasoning or diagnostic controls with definitive causal attribution.

## 2. Parallel workflow and gates

### Phase 0 — Shared bootstrap

All three ratify roles, schemas, repository paths, framework, Python version, budget and one complete Atlas development fixture. Alp coordinates initial merge. Layla validates model-facing shapes; Luc independently verifies expected scores. Everyone checks out the same contract-tagged commit. No competing interface implementations.

### Phase 1 — Pilot, parallel

Alp creates three challenging development worlds, one per family, with three objectives each and private annotations. Layla implements a mock provider and B/C runner, then a thin A search wrapper. Luc builds a fixture-based exact-scope grader, hand-solves pilot tasks and grades completed batches. Publish one world at a time; Layla and Luc consume it immediately without waiting for all nine tasks.

Gate 1: review matched B/C and available A evidence, decide whether discovery, application or both warrant continued study. Record the decision rule before calls. If all conditions saturate, test a fresh realistically harder development world; do not tune held-out tasks to failures.

### Phase 2 — Core build, parallel

Alp authors five held-out worlds minimum, eight target, with three objectives each, renderer, reference solver and evidence keys. Layla implements production A/B/C, deterministic search, provider adapters, logs and budget enforcement. Luc completes grading/transition/relationship metrics, tests and analysis. Expert review and prior-art audit proceed concurrently. Use mocks and fixtures rather than blocking on unfinished components.

Gate 2: one development world, all three objectives, A/B/C mock end-to-end plus a budget-approved actual smoke test. Verify output consumption, evidence discoverability, no private leakage, independent sessions and correct grading.

### Phase 3 — Hardening and freeze, parallel

Alp resolves ambiguity and hand-checks keys; Layla verifies deterministic tools, configurations and manifests; Luc validates adversarial fixtures and artifact replay. Gate 3: all approve and freeze dataset, schema, prompts, model IDs/settings, tools, budgets, scorer and commit SHA. Hold-out tasks are not altered in response to model performance.

### Phase 4 — Final runs, parallel

Layla executes approved matched batches and releases immutable raw outputs incrementally. Luc grades completed batches and produces figures. Alp audits actual errors against frozen facts and writes business implications and related-work limitations. No one changes frozen configuration based on emerging scores. Gate 4: all review reproducibility, actual findings and submission; tag final commit.

## 3. Ownership and review

### Alp — domain, data, research and integration

Owns canonical graphs, task semantics, local mappings, visible application records, private answer keys, evidence and relationship annotations, reference solver, dataset manifests, expert review and task-level prior-art audit. Integration steward coordinates merges and decision records; cannot unilaterally change scoring or scientific definitions. Luc reviews keys independently; Layla reviews app schema and visibility.

### Layla — environment, tools, runner and execution

Owns model-facing condition builders, deterministic search, tools, framework/provider adapters, response transport, run orchestration, retry/resume, budgets, logs and raw artifacts. No business-rule solver or hidden answer access in model-facing code. Luc reviews raw output compatibility; Alp reviews source facts and leakage protections.

### Luc — independent grading and analysis

Owns canonicalization, validation, scope/strict grading, relationship/evidence metrics, transition scoring, financial errors, unit tests, aggregations and figures. Does not copy the reference solver or modify ground truth to fit outputs. Alp reviews metric semantics; Layla reviews runner compatibility. Helps independently solve scenarios early to balance Alp's workload.

Shared decisions: changes to contract, enums, task semantics, evidence policy, conditions, primary metrics, freeze or run budget require approval from all three in a decision record. Internal implementation changes require owner plus one relevant reviewer. No approval by silence. Cross-workstream edits require a scoped ticket and owner review.

## 4. Repository organization and ownership

Root shared: README.md; AGENTS.md; CLAUDE.md; pyproject.toml and agreed dependency lock; .gitignore; .env.example; .github/workflows/ci.yml.

docs/ROADMAP_V3.md — exact final research roadmap. docs/PARALLEL_WORKFLOW.md — this playbook. docs/CONTRACT.md — ratified interfaces. docs/DECISIONS.md — numbered decisions. docs/STATUS.md — consolidated gate status (Alp maintains).

schemas/ — shared JSON Schemas; changes require joint approval. fixtures/atlas/visible/, fixtures/atlas/private/, fixtures/atlas/expected/, fixtures/atlas/runs/ — shared synthetic development fixtures, never held-out keys. tests/contract/ — executable shared checks.

data/dev/, data/pilot/, data/heldout/ — Alp; per-world visible/ and private/ directories. Separate oracle factual view from answer keys. revenuescope/data/ and revenuescope/solver/ — Alp. revenuescope/environment/ and revenuescope/runner/ — Layla. revenuescope/grading/ and revenuescope/analysis/ — Luc.

tests/data/ — Alp; tests/environment/ and tests/runner/ — Layla; tests/grading/ and tests/analysis/ — Luc; tests/integration/ — joint. configs/ — Layla manages; all approve frozen settings. results/pilot/, results/final/, results/analysis/ — immutable raw runs (Layla), derived scores and plots (Luc), domain audit notes (Alp). handoffs/ — each person writes their own ticket files. decisions/ — approved ADRs. Never store API credentials, .env, local caches, secrets or restricted data in Git.

## 5. Agent context and instructions

Source of truth: ratified V3 roadmap → approved amendments/decisions → contract and executable schemas/fixtures → this workflow → ticket/handoff. If the contract prose, schema and tests conflict, raise a contract issue and continue independent work using mocks. Do not weaken tests to conceal a mismatch. Commit both roadmap and this playbook in Markdown; do not assume CLI agents can see Google Docs.

### Copy into AGENTS.md

You are implementing RevenueScope V3.0. Read docs/ROADMAP_V3.md, docs/PARALLEL_WORKFLOW.md, docs/CONTRACT.md, docs/DECISIONS.md and the current ticket/handoff. Identify owner, branch, baseline commit, schema version and writable paths. Use the agreed interfaces and observed files; never invent a missing contract. Preserve matched conditions, deterministic grading and private/model-visible separation. Do not edit another workstream without authorization, change held-out tasks after freeze, add unnecessary dependencies, expose secrets, perform unapproved paid calls, or claim tests ran when they did not. Stop on contradictory shared contracts; record a blocker and use mocks for unrelated work. Write focused changes and tests. Human approval is required for pushing, merging, destructive Git operations, contract changes and paid evaluation. Report exact changed files, test results and unresolved issues.

### Copy into CLAUDE.md

Read AGENTS.md and its referenced project documents before making changes. The same repository contract governs Claude Code and Codex. Do not maintain a competing copy of the specifications.

### Every agent session

Start: inspect git status, branch, HEAD and current contract version; identify the ticket and allowed paths; read relevant implementation and tests; check for preexisting changes; report intended files and tests. Do not overwrite other work. End: inspect diff, execute relevant tests, report exact commands and results, document assumptions and blockers, write a handoff and suggest a focused commit. The human reviews before commit/push or merge.

Use Claude Code as implementer and Codex as reviewer (or reverse) on a given ticket. Parallel agents must have separate worktrees and disjoint write ownership. Review the diff against the contract; do not ask a second agent to rewrite an active branch.

## 6. Bootstrap specification

Confirm repo remote, submission framework (Inspect AI if required/compatible), exact Python minor version, lock strategy, API/model access, allowed costs, deadline and artifact storage. Choose a schema version (proposed 1.0.0); adopt ID, money, date, evidence and invalid-response conventions. Pin the decision rule before the pilot. Do not assume credentials exist.

Alp initializes context, ownership map, ADR-0001 and the Atlas fixture. Layla initializes packaging, schema validator, CI and mock runner. Luc independently solves the fixture and writes hand-labeled expected scores. Ratify and tag contract-v1.0.0 only after all can run contract tests and join fixture → raw mock output → score without ad hoc conversion.

Proposed commands after corresponding files exist: git clone \<approved-remote\>; cd \<repo\>; python -m venv .venv; activate using your shell; python -m pip install -e ".[dev]"; python -m pytest -q tests/contract. These are proposed interfaces, not already executed commands. Replace uniformly if another dependency manager is chosen.

## 7. Shared interface contract v1.0 (ratify before coding)

Use strict JSON Schema for shape, code checks for semantic invariants, UTF-8 JSON, snake_case keys and stable sorted serialization. Every versioned artifact carries schema_version. Reject unknown IDs; never map by fuzzy similarity in the grader. Canonical IDs are unique within an environment; cross-environment joins use (environment_id, canonical_id).

### 7.1 IDs, money, dates

environment_id: dev_atlas_001; task_id: dev_atlas_001_t01; pair_group_id: environment_id for core contrast groups. Canonical entity ID: E001; atomic financial record: D001. Observable local IDs: crm:opp_001, finance:contract_008, slack:msg_027. A source document ID may differ from an observable object ID. Keep allowlists for both. Money is nonnegative USD integer cents; booleans are not integers for this purpose. Dates YYYY-MM-DD; validity [valid_from, valid_to), null endpoint denotes unbounded only when explicitly declared. Timestamps UTC ISO 8601. Use explicit status/date semantics for every task.

### 7.2 Canonical world (private)

world.json: {schema_version, environment_id, split, entities, financial_records, relationships}. Entity: {id, name, entity_type}. Financial record: {id, record_type, end_customer_id, contracting_party_id, value_usd_cents, status, created_date, agreement_id, valid_from, valid_to}. Nullability and allowed types documented in schema; initial record types opportunity, contract_version, renewal, amendment. Relationship: {source_id, relation_type, target_id, valid_from, valid_to}. Proposed directed types: owns (parent→subsidiary), reseller_for (reseller→customer), end_customer_of (company→financial record), contracting_party_of (company→record), assigned_to (record→person), covered_by (record→agreement), supersedes (new→old). Validate any duplicate facts stored in record fields and graph. Explicitly define inverse/transitive inference and qualifiers. C may receive factual graph, never answer key.

### 7.3 Visible records and identity mappings

One JSONL file per app. Source: {record_id, app, record_type, title, text, fields, created_at}. app in crm/slack/finance; record_id prefix matches app. fields holds documented source-local facts and IDs; text is natural communication. Search only these fields. No canonical answer membership, required-edge labels or private keys. Private mapping: {local_id, canonical_id, kind}; kind entity or financial_record. Multiple aliases can map to the same canonical record, but one alias cannot map ambiguously. Source-only evidence IDs need not map to atomic records.

### 7.4 Public task

{schema_version, environment_id, task_id, pair_group_id, family, difficulty, objective, metric, reporting_date, date_basis, currency, allowed_record_types}. family commercial/temporal/contracts; difficulty 1–4; metric open_pipeline_acv or committed_acv (extend only by ADR); date_basis current_as_of or at_creation. Objective explicitly states target, scope, exclusions, status, metric and time convention. No private answer fields. Metadata need not be model-visible. Same objective across matched conditions.

### 7.5 Private task key

{schema_version, environment_id, task_id, included_canonical_ids, total_usd_cents, required_relationship_groups, sufficient_evidence_sets, rationale, rule_spec}. Sorted unique selected IDs. Required group: {requirement_id, alternatives}, where alternatives is a list of complete acceptable sets of canonical typed assertions with qualifiers. Group satisfied if any complete alternative matches; keep essential groups small. Sufficient_evidence_sets lists alternative complete source-ID sets; retrieval completeness = any set fully retrieved. Annotate alternative paths and audit unexpected plausible alternatives rather than inventing equivalences after freeze. Oracle uses its own visible evidence namespace. rule_spec is private machine-readable inclusion rules; reference solver evaluates facts/rules independently of stored selected IDs.

### 7.6 Model submission

Exactly one final accepted submission. {included_record_ids:[observable financial IDs], total_usd_cents:integer, evidence_record_ids:[observable source IDs], task_relevant_relationships: [{source_id, relation_type, target_id, valid_from, valid_to, supporting_record_ids}]}. Canonical IDs permitted only when visible (e.g., C). Missing fields, wrong types, malformed output or unknown IDs fail validation. No fuzzy ID repair or amount correction. Decode transport wrappers only. Deduplicate accepted aliases for set scoring; log duplicates separately. Schema-only rejection feedback, never correctness feedback. First accepted submission terminates run.

### 7.7 Read-only tools and condition builders

search_crm(query,cursor=null), search_slack(query,cursor=null), search_finance(query,cursor=null) → {records,next_cursor,error}. Nonempty query; fixed case-insensitive token matching over visible text/title/approved fields, rank by matched tokens, tie-break by record_id. Default page size 10 proposed; fixed max results, cursor bound to query/app. No answer-dependent ranking. Empty results valid. get_record(app,record_id) → {record,error}; reject wrong app or unknown ID. submit_answer(answer) → accepted/rejected schema feedback only.

condition_builder(task, visible_world, oracle_facts?) → messages, tools, observable object/source ID allowlists. A: task/search/get/submit. B: all raw records in stable order; no active search. C: factual graph + dates/values/status/distractors; no answer key or derived task scope. B+: raw+identity mappings only. D: separate arithmetic-only builder with approved selected set. E: equivalent wording with unchanged facts. A/B/C builders cannot import/read answer.json. Test by dependency isolation and prompt/tool snapshots.

### 7.8 Run manifest and raw output

manifest.json: {schema_version,batch_id,git_commit,dataset_version,dataset_hash,config_hash,model_ids,conditions,task_ids,seed,limits,created_at,split}. Include exact model/provider IDs, settings, max tokens/calls/time, retry policy and budget. Stable logical run ID from batch/task/model/condition/repetition. Hash canonicalized configuration and sorted file contents; never hash secrets into public artifacts.

Raw run row: {schema_version,run_id,attempt_index,batch_id,environment_id,task_id,pair_group_id,condition,model_id,repeat_index,status,started_at,finished_at,submission_raw,submission_parsed,tool_trace,usage,error}. Status completed/invalid_output/timeout/provider_error/budget_exhausted/harness_error. Trace entry {index,tool_name,arguments,result_record_ids,result_digest,error}; retain sanitized results or immutable source references. Usage {input_tokens,output_tokens,tool_calls,elapsed_ms,cost_usd}; unavailable = null. Never overwrite attempts; document selected terminal attempt and retry policy.

### 7.9 Score output

grade(run,key,id_map,graph,condition_visibility) returns new score row, not mutation. Required fields: schema_version,run_id,environment_id,task_id,pair_group_id,model_id,condition,repeat_index,status,exact_scope,strict_success,precision,recall,f1,numerical_correct,gross_scope_error_cents,normalized_scope_error,included_canonical_ids,missing_ids,extra_ids,invalid_ids,duplicate_ids,evidence_valid,evidence_complete,required_relationship_recall,factual_relationship_precision,irrelevant_assertion_count,failure_tags. Preserve nulls for unscorable diagnostics. Exact scope requires valid prediction set P=G. Strict also requires amount and frozen evidence validity policy. Relationship correctness reported separately unless all agree otherwise. Invalid IDs/malformed outputs fail exact and strict; do not invent a P for F1 or gross error. Distinguish infrastructure missingness from attempted model failure. Define denominator policy before freeze

## 8. Shared Atlas fixture — executable integration contract

This development fixture is deliberately simple and must never be included in final results. Every agent should be able to run it without paying for a model call. It tests the data→runner→grader join, not frontier-model difficulty.

### 8.1 Canonical facts and expected tasks

Entities: E001 Atlas Group, E002 Atlas US, E003 Atlas Europe, E004 Meridian distributor, E005 Atlas Consulting (unrelated). E001 owns E002 and E003. E004 resells to E003. D001: end and contracting E002, 12000000 cents; D002: end E003, contracting E004, 8000000; D003: both E004, 5000000; D004: both E005, 7000000. All are open and valid on artificial reporting date 2026-10-01. Canonical end_customer_of/contracting_party_of edges must agree with these fields.

dev_atlas_001_t01: Atlas Group end-customer open pipeline including distributor-mediated sales. G={D001,D002}; 20000000 cents.

dev_atlas_001_t02: Same target/date/metric, direct sales only: in-scope end customer is also contracting party; exclude distributor-mediated deals. G={D001}; 12000000 cents.

dev_atlas_001_t03: Same target/date/metric, indirect sales only: in-scope end customer, outside distributor contracting party and supported reseller relationship. G={D002}; 8000000 cents.

### 8.2 Visible record examples and mappings

CRM: crm:opp_001 Atlas US 12000000 open; crm:opp_002 Meridian 8000000 open; crm:opp_003 Meridian 5000000 open; crm:opp_004 Atlas Consulting 7000000 open. CRM account objects expose crm:acct_group, crm:acct_us, crm:acct_eu, crm:acct_mer, crm:acct_cons; map privately to E001–E005. CRM opportunity IDs map to D001–D004 respectively.

Slack: slack:msg_027 describes crm:opp_002 as deployment for “Atlas EU” through Meridian; slack:msg_028 establishes that Atlas EU means Atlas Europe Ltd. and Meridian resells to it; slack:msg_029 distinguishes Meridian's own internal purchase crm:opp_003. Natural messages, not answer annotations.

Finance: finance:acct_001–005 map to E001–E005. finance:ownership_001 establishes parent/subsidiaries with cross-references. finance:contract_007–010 map to D001–D004 respectively only if defined as aliases/reference documents for the same pipeline opportunities. Each supplies end-customer and contracting party facts; finance:contract_008 links crm:opp_002 to Meridian and Atlas Europe. Do not count a finance reference as a new pipeline deal. Slack messages/ownership source documents are evidence IDs, not atomic financial IDs.

C exposes canonical IDs and factual graph with oracle source IDs, never the expected sets. A/B only expose local IDs. For each task, annotate essential relationships and at least one complete evidence set, with independent reviewer approval. Example sufficient set: all four CRM opportunities, finance:ownership_001, four finance references and slack:msg_028; confirm it establishes the complete relevant universe and necessary relationships. Allow alternative complete routes where justified.

### 8.3 Example submission for T03

```json
{
  "included_record_ids": [
    "crm:opp_002"
  ],
  "total_usd_cents": 8000000,
  "evidence_record_ids": [
    "crm:opp_002",
    "finance:ownership_001",
    "finance:contract_008",
    "slack:msg_028"
  ],
  "task_relevant_relationships": [
    {
      "source_id": "finance:acct_001",
      "relation_type": "owns",
      "target_id": "finance:acct_003",
      "valid_from": null,
      "valid_to": null,
      "supporting_record_ids": [
        "finance:ownership_001"
      ]
    },
    {
      "source_id": "finance:acct_003",
      "relation_type": "end_customer_of",
      "target_id": "crm:opp_002",
      "valid_from": null,
      "valid_to": null,
      "supporting_record_ids": [
        "finance:contract_008"
      ]
    },
    {
      "source_id": "finance:acct_004",
      "relation_type": "contracting_party_of",
      "target_id": "crm:opp_002",
      "valid_from": null,
      "valid_to": null,
      "supporting_record_ids": [
        "finance:contract_008"
      ]
    },
    {
      "source_id": "finance:acct_004",
      "relation_type": "reseller_for",
      "target_id": "finance:acct_003",
      "valid_from": null,
      "valid_to": null,
      "supporting_record_ids": [
        "slack:msg_028"
      ]
    }
  ]
}
```

Under the proposed strict validity-only evidence policy, the submission passes scope and amount if cited IDs are valid and retrieved. Coverage of a complete evidence set is separate and must be calculated from the observed retrieval trace, not assumed from the four citations. Luc independently validates expected edge assertions and date semantics.

### 8.4 Frozen expected scores

All three correct predictions: exact_scope=true, strict_success=true (assuming valid evidence), F1=1, numerical_correct=true, gross_scope_error_cents=0.

T02 wrong but equal total: P={D003,D004}, amount=12000000. exact_scope=false; strict=false; numerical=true; F1=0; missing D001; extras D003,D004; gross_scope_error=24000000 cents. All four eligible open opportunities sum to 32000000; normalized error=0.75. T02 P={D001,D002}, amount=20000000: F1=2/3; gross error=8000000; numerical=false. Correct set with 11999999 cents: scope true, strict/numerical false.

Transition T01→T02: D001 stay-in, D002 exit, D003/D004 stay-out. T02→T03: D001 exit, D002 enter, D003/D004 stay-out. T01→T03: D001 exit, D002 stay-in, D003/D004 stay-out. A correct transition requires both predicted states correct, not merely matching the difference. Report changed records separately from stable distractors.

Additional fixtures: valid alias finance:contract_007 for D001; reordered sets; duplicates; fabricated crm:opp_999; malformed JSON; absent required field; wrong edge direction; date mismatch; unretrieved evidence; unsupported citation; true empty scope in a separate fictional fixture. Write expected scores by hand before implementing scorer.

## 9. Alp: detailed work instructions

### DATA-00 — Contract and development fixture

Read V3 and contract; build Atlas visible records, canonical facts, local mappings, three public tasks, private keys, C factual view and solver inputs. Create schema validators for references, typed edges and monetary units. Do not implement scorer. Publish a contract-valid fixture and request independent review from Luc and Layla.

Exit: all three tasks hand-solved, schema/semantic checks pass, all IDs resolve, no answer data in visible files, mock runner/scorer join works. Deliver fixture hash and unresolved decisions, not just “done.”

### DATA-01 — Three pilot worlds

Build one challenging development world per family, three objectives each. Author objective and atomic unit first, then canonical facts, then source records; solve by hand and reference solver. Commercial: multi-hop ownership, distributors, similarly named unrelated company, same-target direct/indirect/total attribution. Temporal: acquisition/divestiture date, exact boundary records, current vs creation-date ownership. Contracts: overlapping agreements, renewal pipeline, superseded amendments and distinct similar opportunities; explicit replacement/incremental rule.

For each task: write public objective with date/status/metric/inclusions/exclusions; identify canonical record set and cents; annotate essential directed edges and qualifiers; identify at least one sufficient evidence set and alternative complete paths; explain business impact; confirm all facts are accessible and no ambiguity remains. Release worlds individually once validated. Revised pilot worlds receive new version/IDs; never silently replace a launched run's inputs.

Exit: nine checked tasks, three worlds, at least one actual membership change in each contrast group, independent answer agreement, evidence coverage annotated, reproducible data version. Hand keys to Luc, visible files/oracle facts to Layla. No hidden keys in model-facing artifacts.

### DATA-02 — Expert and related-work validation

Ask a revenue practitioner or mentor to solve 3–5 representative tasks from source facts without keys; record selected IDs, totals, relationship interpretation, realism and impact. Resolve discrepancies through explicit rules and revalidation or remove tasks. If no expert is available, document that limitation; team cross-review is not external validation.

Audit closest task examples in FinInteract, RevenueBench, CRMArena-Pro and Contrast Sets as identified in V3. Compare tasks, scoring and controls, not only abstracts. Record overlap and precise contribution: same-world objective contrasts, relationship/evidence scoring and matched oracle intervention. Never claim originality is verified merely because a benchmark has a different title.

### DATA-03 — Held-out dataset and reference solver

After pilot gate, author five fresh worlds minimum, eight target, three objectives each. Cover three families with variation rather than renaming one template. Use small, realistic worlds with interacting facts, not needless record volume. Maintain separate development/pilot/heldout splits. Build solver functions over typed facts and explicit rules (ownership traversal, channel, effective dates, agreement/version selection). Solver must not read expected selected IDs.

Validate unique IDs, no dangling references, consistency of graph and fields, date boundaries, integer money, renderer completeness and nontrivial contrasts. Independently compare solver against hand answers with Luc. Layla checks known evidence paths within budget. Save manifest and hash. If resources tighten, reduce number of worlds before reducing validity.

Exit: task specs and private keys complete, one defensible answer per task, evidence and relationship groups verified, solver agrees with manual solutions, expert feedback or limitation logged. Deliver frozen-ready dataset candidate.

### DATA-04 — Audit and presentation

During final runs, audit trace excerpts and failure tags with Luc. Distinguish absent facts from missed facts and wrong use of known relationships. Record potential task defects through incident process, not by editing keys. Write concrete business implications (gross misattribution, not realized loss), prior-art comparisons and limitations. Prepare one actual compelling failure and one counterexample where model succeeds.

## 10. Layla: detailed work instructions

### RUN-00 — Bootstrap and mock execution

Confirm framework rules, package and lock dependencies, JSON Schema validation, CI and provider abstraction. Implement a mock provider returning known Atlas correct, equal-dollar wrong, malformed and simulated provider-error responses. Produce raw run artifacts in agreed shape. No API calls needed. Luc must consume them without custom conversion.

Exit: mock run files validate, trace IDs and statuses are stable, scorer joins, CI executes contract tests. Record exact setup and test commands in README.

### RUN-01 — Pilot B and C

B builder concatenates same visible app records in stable order; C builder receives canonical factual graph, identities, dates, values/statuses and distractors with observable oracle source IDs. Both use identical objective and submission schema. Separate private-key loader from prompt builders by interface and test; condition C must never receive task membership or derived answers. No active search in B/C.

Proposed CLI: python -m revenuescope.runner --config configs/pilot.json --split pilot --conditions B,C --dry-run. Dry-run prints model IDs, tasks, logical run count, caps and artifact path; never calls APIs. Actual run requires explicit human approval and available credentials. First smoke test one task/model in B/C; inspect cost, latency, schema and logging. Pilot target 54 runs (9×3×2), fallback 36 with two models. Publish raw batches as they finish.

Exit: B/C mock and approved live smoke runs, exact model identifiers and settings, no private leakage, independent sessions, scorer-readable artifacts. Add lightweight A wrapper as soon as feasible. Never claim B-only results measure active search.

### RUN-02 — Deterministic A environment

Implement search/get/submit independently of provider SDK. Fixed tokenization, stable ranking/ties, deterministic cursors, pagination and result limits. Index only public visible facts. Test empty results, malformed queries/cursors, app mismatch and attempts to access private paths. No hidden mappings in ranking. Log every returned record, not only cited records.

Set bounded max tool calls, tokens, timeout and submission attempts. Structured error feedback reveals schema issues only; never answer correctness. Test discoverability by known evidence paths for every final task; do not add task-specific retrieval hints to tools. Use clean independent sessions and no hidden shared memory.

Exit: A can run three Atlas objectives end-to-end with mock, all visibility and determinism tests pass, each relevant evidence path reachable under cap.

### RUN-03 — Orchestration and final configuration

Create manifest, stable logical IDs, deterministic shuffled run order, per-attempt logs and resumable state. Allow only predeclared transient provider/transport retries (suggest max two with bounded backoff); preserve every attempt. Never retry wrong/malformed answers to improve score except an explicitly planned independent repetition. No duplicate terminal records. Use atomic writes or per-attempt files and consolidate; avoid unsafe concurrent JSONL writes.

Use bounded concurrency under actual provider rate limits and approved budgets. Record exact model IDs, unsupported settings, token/time/cost usage and errors. Stop at budget cap; never hide missing runs. Sanitize logs and credentials. Keep immutable original responses; transport normalization must not change IDs, values or semantic content.

Final minimum A+C is 90 runs (15×3×2); target 144 (24×3×2). Recommended B subset: one environment per family, nine tasks×3 models =27 additional runs. Minimum + B =117 final runs; full A– C target =216. Pilot/repeats optional controls additional. Predeclare B subset and final budgets before seeing results. D/E/B+ only if core coverage preserved. If B is cut, limit claims about search vs discovery.

Exit: approved dry-run plan and manifest; model/config hashes and dataset/commit IDs fixed; end-to-end smoke passed; explicit handling of failures/retries; raw outputs consumable by Luc. Freeze before actual final runs.

### RUN-04 — Execution and recovery

Run final batches from frozen commit/configuration. Hand completed immutable artifacts to Luc as soon as they finish; share batch ID, path, counts and any failures. Do not wait for the entire sweep. Stop affected cells when a harness defect appears; preserve originals and follow approved incident policy. No setting changes in response to scores. Reproduce selected runs from the recorded manifest when budget allows.

## 11. Luc: detailed work instructions

### GRD-00 — Independent fixture tests

Hand-solve Atlas from facts, not Alp's solver. Write expected scores for correct, wrong, equal-dollar, invalid and alias submissions. Implement shape validation, observable ID validation and canonicalization first. Distinguish source IDs from financial-record IDs; C can accept visible canonical IDs. A/B cannot accept hidden canonical IDs. Never infer unknown IDs from similar strings.

Exit: scorer consumes Layla's mock artifact without adapter hacks; correct fixture expected scores verified by hand; invalid output handled predictably.

### GRD-01 — Primary and financial scoring

Exact scope = valid P equals G. Strict = exact scope AND correct cents AND required shape/IDs/evidence policy. F1=2|P∩G|/(|P|+|G|); both empty =1, one empty =0. Define precision and recall empties explicitly (proposed empty prediction precision=1 and empty truth recall=1; report F1 separately). Deduplicate valid aliases for set scoring; log duplicates; overcount fails strict. Booleans not valid monetary integers.

Gross financial error = sum of absolute task-relevant values over P△G. Normalize by predeclared eligible gross universe when nonzero. Invalid predictions: exact/strict false; F1 and gross error null when P cannot be validly constructed. Do not substitute zero. For missing provider/harness records, separate operational coverage from model failures; freeze denominator policy. Compare predictions to private key, not duplicate the reference solver.

### GRD-02 — Relationship and evidence metrics

Canonicalize typed assertions, direction and temporal qualifiers. Required relationship group satisfied if any complete approved alternative set matches; recall=fulfilled groups/required groups. Factual precision=true factual assertions/all distinct submitted assertions; invalid assertions count separately and cannot be counted as true. Freeze empty and invalid-output conventions. A correct but irrelevant edge is not false; track irrelevant assertions separately. Qualifier matching must be exact according to declared date semantics, not guessed.

Evidence validity: cited source IDs and supporting IDs exist and in A were retrieved. Evidence coverage: at least one sufficient annotated source set fully retrieved. Optional partial coverage = maximum fraction of an approved set retrieved. Human-audit semantic support on a predeclared subset; distinguish cited, retrieved and genuinely supporting evidence. Do not claim hidden reasoning is known. In C these are reported/selected supplied relationships, not independently discovered facts.

### GRD-03 — Transition scoring and aggregation

Use fixed ordered pairs T01→T02, T01→T03, T02→T03 unless another list is ratified. Pair only same model, condition, environment and repeat index. Use a common atomic universe (if task record types differ, define union and eligibility explicitly). Labels: 00 stay-out, 11 stay-in, 01 enter, 10 exit. Both predicted states must be correct. Report changed-only accuracy, each transition class, paired exact and paired strict. Never inflate headline accuracy with stable irrelevant records.

Compute per-environment metrics then macro-average environments. Also report task-level counts and denominators, partial/missing pairs and invalid outputs. No unplanned pooling of correlated tasks as independent. Five to eight worlds support descriptive findings; optional exploratory intervals resample whole environments.

### GRD-04 — Adversarial tests and replay

Test: correct; wrong set/same total; correct set/wrong amount; missing/extra ID; unknown ID; malformed JSON; missing field; wrong types; bool-as-int; alias/reorder/duplicate; true empty; wrong edge direction/type/date; wrong/inapplicable edge; valid alternative group; irrelevant true edge; missing required edge; unretrieved and unsupported citations; changed transitions; partial pairs; provider missingness; immutable replay. Unit tests must have hand-written expectations, not derive them from code under test.

Same raw output+key+grader version yields identical deterministic score content; exclude generated metadata from hash. Keep score artifacts separate from raw. Save test logs and concrete grader demonstration.

### ANA-01 — Analysis and judge evidence

Grade each completed batch from frozen key/config. Plot grouped exact-scope and strict-success by model/condition; changed-entity accuracy and paired success; relationship recall/precision; gross scope error; coverage. Include counts, model IDs, settings, environment counts and missing runs. Show actual failure traces with predicted/true sets, dollars, evidence and oracle comparison. Failure tags can overlap: retrieval coverage, identity mismatch, missing/false relationship, misapplication, temporal/dedup, arithmetic, invalid output, possible task defect. Do not assert a unique causal explanation from a model's explanation.

If C improves, discuss matching/discovery and presentation confounds; compare A/B to assess retrieval. If C fails, identify observed application errors; if no model separation, report ceiling/shared failures. Never manufacture hypothetical plots as actual results. Deliver reproducible analysis command, score files, figures and limitations.

## 12. Ticket graph and work allocation

Every ticket has one accountable human, one reviewer, a versioned input/output, writable paths, dependencies, tests and exit criterion. Use GitHub issues or committed ticket Markdown; one coding-agent session implements a bounded ticket, not an entire workstream. Status: READY , IN_PROGRESS, REVIEW, BLOCKED, DONE. Only DONE after verified acceptance.

BOOT-01 (Alp; all review): roadmap/playbook/context, ownership, ADR-0001. BOOT-02 (Layla; Luc review): packaging, CI, schema validation, mock provider. BOOT-03 (Alp+Luc+Layla): full Atlas contract fixture, mock run and score. All three can begin bootstrap independently once basic interfaces agreed; contract tag requires all.

Parallel pilot tickets: DATA-01 (Alp; Luc review), RUN-01 (Layla; Alp review), GRD-00/01 (Luc; Layla review). PILOT-01 depends on validated world + runner + minimum scorer; release each world independently. GATE-01 all three.

Parallel build tickets: DATA-02/03 (Alp; Luc review), RUN-02/03 (Layla; Alp review), GRD-02/03/04 (Luc; Layla and Alp review respective interfaces). Expert/prior-art work can start early. INTEG-01 requires shared contracts and development fixtures across all components. VERIFY-01 requires data, runner, scorer tests and no leakage. FREEZE-01 all three.

Execution tickets: RUN-04 (Layla; approved configuration), ANA-01 (Luc; completed raw batches), DATA-04 (Alp; actual traces and frozen facts). These are streaming dependencies, not whole-workstream blockers. SUBMIT-01 requires verified results, reproducibility and team approval.

### Parallel dependency rules

Data → runner: public task, visible records, approved oracle facts, manifest. Data → grader: private key, graph, mapping, relationship/evidence groups. Runner → grader: versioned raw artifact, visibility/observed IDs and manifest. Grader → analysis: deterministic score rows and metric definitions. Runner never consumes key for A/B/C; grader never mutates raw or facts. Each dependency gets a fixture substitute during development.

A blocked ticket must identify the exact missing field/file/version, owner and proposed temporary mock; continue unrelated tickets. Do not change a public interface to avoid waiting for a teammate. Do not use hidden keys as mock model prompts.

## 13. Git and agent concurrency protocol

Use main as integration branch and one short-lived branch per ticket, e.g. alp/data-01, layla/run-02, luc/grd-03. Each agent uses a separate checkout/worktree for concurrent tickets. Never share a writable worktree across two agents. Branch from latest agreed main or explicitly pinned dependency commit; record baseline in handoff. No direct commits to main after bootstrap except approved emergency policy; no force push, destructive reset or deleting another branch.

Proposed commands: git fetch origin; git switch main; git pull --ff-only; git switch -c alp/data-01 (replace owner/ticket). Inspect git status --short and git diff before committing. For concurrent local work: git worktree add -b \<owner/ticket\> \<separate-directory\> \<approved-base\>. Human checks paths, then authorizes git add \<specific-files\>, git commit and git push -u origin \<branch\>. Agents propose commands rather than assuming access/credentials.

Open PR with scope, contract version, baseline, tests, changed paths and dependent tickets. Request relevant owner review; shared changes require all three. Run CI and cross-contract fixture tests. Rebase/merge latest main only with clean tree and owner approval. Resolve conflicts with affected owner, never choose “ours/theirs” blindly. Prefer small PRs; merge contract updates before dependent features. Integration steward merges approved PRs; record merge SHA and handoff. Fetch new main before starting the next ticket.

Use explicit version compatibility: additive optional field may be minor version; required-field/semantics change is breaking and requires new major or agreed pre-freeze version bump. Update docs, schemas, fixtures, producer and consumer tests together. Never allow one branch to silently accept a different contract. Frozen runs keep their exact version.

## 14. Async communications and handoffs

No need to attend every agent session. Each completed ticket writes handoffs/\<ticket\>.md. Required fields: ticket ID/status, owner, agent used, branch, base SHA, head SHA or uncommitted status, contract version, changed paths, produced artifact paths/hashes, commands executed, actual test outputs, schema/semantic decisions, blockers, reviewer, next dependent ticket. Distinguish a proposed change from a merged result. Link PR/commit where available. Keep handoffs concise but operational.

Example: RUN-01 | REVIEW | Layla | branch layla/run-01 | baseline \<sha\> | schema 1.0.0 | files runner/conditions.py, tests/runner/test_conditions.py | artifact fixtures/atlas/runs/mock_b.jsonl | tests python -m pytest -q tests/runner → actual output | blocker none or explicit | reviewer Alp | next PILOT-01 after merge. Placeholders must be replaced by observed values before claiming completion.

Contract-change request: ADR number, proposer, problem, old/new schema or semantics, affected producer/consumers, migration and tests, research impact, approval from all three, effective commit and version. Until approved, old contract remains. Agents may suggest but not ratify.

Recommended asynchronous cadence: post handoff at ticket completion or blocker; check shared decisions and main before each new session; short team sync only at gates. If a teammate is unavailable, mock their versioned interface and continue. The steward consolidates docs/STATUS.md at gates to avoid three agents editing one file.

## 15. Copy-paste prompts for Claude Code and Codex

### Implementer prompt

You are the coding agent for [Alp/Layla/Luc], implementing ticket [ID] only. Read AGENTS.md, ROADMAP_V3, PARALLEL_WORKFLOW, CONTRACT, DECISIONS, current handoff and relevant tests. Verify git branch, clean/dirty state, HEAD and schema version. State writable files and dependencies. Implement the smallest complete solution to this ticket; use shared fixtures or mocks for unavailable components. Do not change interfaces, another workstream, held-out tasks, budget, model settings or secrets without approved ADR. Do not push/merge or call paid models without human approval. Add focused tests and run them. At end inspect diff and report exact files, tests/results, blockers, artifacts and next dependency; write handoff. If contract is missing or contradictory, stop that portion and propose a precise decision rather than guessing.

### Independent review prompt

Review ticket [ID], branch [branch], base [SHA] against the ratified research roadmap, contract and fixtures. Do not modify implementation unless the human explicitly assigns a fix. Inspect changed files, dependency interfaces, tests and actual logs. Check for hidden answer leakage, changes to business semantics, invalid ID handling, schema drift, test weakening, reproducibility and unexpected out-of-scope edits. Identify defects by file/line, severity, concrete counterexample and recommended fix. Independently run appropriate tests if available; distinguish verified results from reasoning. Return PASS only when acceptance criteria are actually met; otherwise REVIEW/BLOCKED with precise reasons. Do not infer approval from another agent's report.

### Integration prompt

You are coordinating integration, not redesigning. Verify that all required PRs are approved, merged SHAs are recorded and contract versions match. Run full shared fixture end-to-end with mock provider in A/B/C, then approved smoke test if requested. Check expected sets/totals, tool visibility, no answer leakage, scorer replay and trace joins. Do not change public schemas to make integration pass. Report blockers with the responsible owner. No final evaluation until FREEZE-01 is approved by all three.

## 16. Verification, freeze and incidents

Before Gate 2: run contract, data, runner, grader and integration suites; validate every emitted artifact against schema; compare manual Atlas expectations; check model-visible prompt snapshots; ensure isolated sessions and discoverable evidence. Record actual command outputs. Run python -m pytest -q tests/contract tests/data tests/environment tests/runner tests/grading tests/analysis tests/integration once those directories exist. If test paths differ, document actual equivalents.

Freeze checklist: all task IDs and splits; private key and renderer versions; solver/hand agreement; relationship/evidence policy; stable task wording; atomic units/dates; model IDs/settings; conditions and B subset; retry and denominator policy; budgets; code/lockfile/config hashes; actual CI output; no secret leakage; independent review status; three human approvals. Tag approved commit (proposed eval-freeze-v1). Save freeze manifest and tag SHA. Only then run final models.

Missingness proposal to ratify: model completes but emits invalid response → failed task; model exhausts its agreed tool/token budget or times out under model-run limits → failed task if that was part of protocol; transient provider outage or harness defect → mark infrastructure missing, report separately, optionally rerun under predeclared policy. Report attempted, valid, failed and missing counts. For matched comparisons, report common valid/attempted task universe and missing pairs transparently.

Incident record: incident ID/time, run/task IDs, commit/config hashes, observed symptom, scope, evidence, immediate action and owner. Preserve raw artifacts. If actual harness defect affects comparability, all three approve correction and affected rerun plan; create new version, preserve prior runs and report exclusions. A suspected ground-truth defect after freeze must not be corrected selectively based on model performance; document and adjudicate blind to model identity where feasible, then apply uniformly and disclose. Do not conceal negative results.

## 17. Priority and time allocation

Suggested relative time budget (adjust to actual deadline): first 10% bootstrap and fixture; next 20% pilot plus decision; next 35% parallel build and expert/prior-art work; next 10% integration/verification/freeze; final 25% runs, rolling analysis and submission. These are planning proportions, not promised execution times. Reserve adequate real time for provider calls and retries, measured by smoke test.

Minimum final submission: five independent held-out worlds, three objectives each, three accessible model families if feasible, A+C matched core, predeclared B subset if budget permits, validated grader, reproducible manifests, real trace and findings. If model access is limited, reduce families transparently and retain matched tasks. Cut optional B+/D/E, generator, dashboards and extra task families first. Never cut ground-truth verification or core control just to increase task count.

## 18. Final submission checklist

Alp delivers dataset/version, reference solver and independent answer checks, practitioner review or limitation, related-work audit, business rationale and audited failure examples. Layla delivers framework-compatible executable runner, deterministic tools, manifest/configuration, sanitized immutable logs, actual model IDs, costs and run counts. Luc delivers deterministic scorer, test evidence, scores, analysis scripts, charts, transition/relationship diagnostics and real equal-total wrong-scope evidence if observed (otherwise label fixture illustration).

All three verify a new checkout can reproduce mock tests and regrade stored runs without credentials; real model execution requires approved credentials and costs. README explains installation, commands, datasets, conditions, metrics, artifact locations, limitations and how to reproduce results. Include exact final commit SHA and no invented results. Judges must see the same-world objective contrast, actual A/C comparison, scope-vs-total grading example, credible task validation and transparent model comparisons.

Final decision: approve submission only after these deliverables are present or omissions are clearly reported. This playbook is a proposed operating contract; the V3 roadmap remains the scientific source. The immediate next action is to ratify roles and schema, commit the context pack, and build the Atlas fixture before parallel implementation..
