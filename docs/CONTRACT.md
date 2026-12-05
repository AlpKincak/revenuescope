# RevenueScope shared interface contract — v1.0.0 (PROPOSED, awaiting ratification by Alp, Layla, Luc)

This is the concrete form of playbook §7. Executable versions: `schemas/*.schema.json` (shape) and
`revenuescope/data/validate.py` (semantics). If prose, schema and tests disagree, raise a contract issue
in `docs/DECISIONS.md`; do not silently diverge. Items marked **(proposed addition)** go beyond the
playbook text and need explicit ratification.

## 1. Conventions
- UTF-8 JSON, snake_case keys, stable sorted serialization (`revenuescope.data.io.dumps`). Every versioned artifact carries `schema_version: "1.0.0"`.
- `environment_id`: `<split>_<name>_<nnn>` e.g. `dev_atlas_001`, `pilot_helix_001`, `heldout_cobalt_001`. `task_id`: `<environment_id>_tNN`. `pair_group_id` = `environment_id`.
- Canonical IDs (PRIVATE except in condition C): entities `E001`…, atomic financial records `D001`…, unique within an environment. Cross-environment joins use `(environment_id, canonical_id)`.
- Observable local IDs: `<app>:<local>` with app ∈ {crm, slack, finance}, e.g. `crm:opp_002`, `finance:contract_008`, `slack:msg_027`. Validator rejects any `[DE]\d{3}` token in visible records or public tasks.
- Money: nonnegative USD integer cents. Booleans are never money.
- Dates `YYYY-MM-DD`. Validity is half-open `[valid_from, valid_to)`; `null` = unbounded. Timestamps `YYYY-MM-DDTHH:MM:SSZ` (UTC).

## 2. Canonical world — `private/world.json` (schema `world.schema.json`)
`{schema_version, environment_id, split, title, description, entities, financial_records, relationships}`
- Entity `{id, name, entity_type}`; entity_type ∈ {company, person, agreement}. Agreements are entities.
- Financial record `{id, record_type, end_customer_id, contracting_party_id, value_usd_cents, status, created_date, agreement_id, valid_from, valid_to}`.
  - record_type ∈ {opportunity, contract_version, renewal, amendment}.
  - status ∈ {open, closed_won, closed_lost, signed, draft, cancelled}. Opportunities/renewals use open/closed_*; contract versions/amendments use signed/draft/cancelled.
  - `agreement_id` nullable (entity of type agreement). `valid_from/valid_to` nullable (opportunities usually null; contracts give the service period).
- Relationship `{source_id, relation_type, target_id, valid_from, valid_to}`. Directed vocabulary (fixed):

| relation_type | direction |
|---|---|
| owns | parent company → subsidiary company |
| reseller_for | reseller/distributor company → customer company |
| end_customer_of | company → financial record |
| contracting_party_of | company → financial record |
| covered_by | financial record → agreement |
| supersedes | newer record → older record it replaces; edge `valid_from` = effective date of replacement |
| assigned_to | financial record → person (unused in v1 data) |

- `end_customer_of`, `contracting_party_of`, `covered_by` edges are generated from record fields; the validator requires exact agreement.
- **Inference rules:** no inverse types (wrong direction = false). `owns` is transitive for scope (a group = anchor + all companies reachable via `owns` edges valid on the date). An *incremental* amendment has no `supersedes` edge and adds value; a *replacement* amendment has a `supersedes` edge to what it replaces.

## 3. Visible records — `visible/{crm,slack,finance}.jsonl` (schema `visible_record.schema.json`)
`{record_id, app, record_type, title, text, fields, created_at}`; one app per file; `record_id` prefix = app.
`fields` holds source-local facts and local IDs (e.g. `account`, `acv_usd_cents`, `status`, `parent_account`, `references`).
No canonical IDs, answer membership, edge labels or private keys. Search tools index only `title`, `text`, `fields`.

## 4. Environment directory layout
```
<env_dir>/manifest.json                 file -> sha256, task_ids, split, dataset_version
<env_dir>/visible/{crm,slack,finance}.jsonl
<env_dir>/visible/tasks/<task_id>.json  public task (MODEL-VISIBLE)
<env_dir>/oracle/oracle_facts.json      condition C factual view (no answers)
<env_dir>/private/world.json            canonical facts
<env_dir>/private/id_map.json           {schema_version, environment_id, mappings:[{local_id, canonical_id, kind}]}
<env_dir>/private/keys/<task_id>.json   answer keys
```
Locations: `fixtures/atlas/` (dev fixture, never in results), `data/pilot/<env>/`, `data/heldout/<env>/`. `data/manifest.json` lists every env and a dataset hash.
Model-facing code may read only `visible/` and `oracle/` (loaders `load_visible`, `load_public_tasks`, `load_oracle_facts`). Condition builders A/B/C must never open `private/`.

## 5. id_map
`kind` ∈ {entity, financial_record}. Many local aliases may map to one canonical ID (e.g. `crm:opp_001` and `finance:contract_007` → `D001`); a local ID maps to at most one canonical. Slack messages, ownership registers etc. are evidence-only and unmapped. Every financial record has ≥1 observable alias.

## 6. Public task — `visible/tasks/<task_id>.json` (schema `public_task.schema.json`)
`{schema_version, environment_id, task_id, pair_group_id, family, difficulty, objective, metric, reporting_date, date_basis, currency, allowed_record_types}`
family ∈ {commercial, temporal, contracts}; difficulty 1–4; metric ∈ {open_pipeline_acv, committed_acv}; date_basis ∈ {current_as_of, at_creation}; currency `USD`.
The objective states target, scope, inclusions/exclusions, status, metric and time convention. Identical wording across conditions.

## 7. Private key — `private/keys/<task_id>.json` (schema `private_key.schema.json`)
Playbook fields: `{schema_version, environment_id, task_id, included_canonical_ids, total_usd_cents, required_relationship_groups, sufficient_evidence_sets, rationale, rule_spec}`.
- `included_canonical_ids` sorted unique D-IDs = hand-derived answer (G). The build fails unless the reference solver reproduces it from `rule_spec`.
- `required_relationship_groups`: `[{requirement_id, description, alternatives:[[assertion,...],...]}]`. Group satisfied if any complete alternative matches. Assertions are canonical.
- `sufficient_evidence_sets`: alternative complete sets of visible source IDs (A/B namespace).
- **(proposed addition)** `optional_relationships`: true supporting facts that are not required.
- **(proposed addition)** `oracle_sufficient_evidence_sets`: same, in the oracle namespace (`oracle:*`), for condition C.
- **(proposed addition)** `eligible_record_ids` + `eligible_universe_usd_cents`: the predeclared atomic universe (all world records whose type ∈ `allowed_record_types`; identical across a pair group). Use for normalized gross scope error and the transition universe.
- **(proposed addition)** `hand_check`: author, solver agreement, independent review status.

### 7.10 Relationship qualifier policy (ADR-0003, PROPOSED — resolves Luc's three review points)
Three meanings of `null`, kept separate:
| where | `null` endpoint means |
|---|---|
| world graph / oracle facts | unbounded validity |
| key required/optional assertion | wildcard: that endpoint is not required |
| model submission | wildcard: that endpoint is not claimed (a submission cannot claim "unbounded") |

Truth of an assertion, evaluated against the world with the task's `reporting_date`:
1. **Undated** (both endpoints null) = the claim that the relationship holds **on the reporting date**. `owns` may be transitive, but every edge on the path must be valid on that date (overlapping validity). Other types need a stored edge with the same direction that is valid on that date. Example: in an Orion current-ownership task, an undated "Orion owns Keel" is FALSE because Keel was sold on 2026-04-01.
2. **Dated** (≥1 endpoint non-null) = a claim about one stored **direct** edge: each non-null endpoint must equal that edge's endpoint exactly; a null endpoint is a wildcard. Dated transitive ownership is not accepted (assert each hop).
3. A key requirement is satisfied by a submitted assertion with the same source/type/target whose endpoints equal every non-null key endpoint. A key endpoint that is null accepts any submitted endpoint value, but the submission must still be true under rules 1–2.
4. Temporal tasks put the boundary date in the key (e.g. `valid_from: 2026-06-15`), so an undated claim cannot satisfy a requirement that depends on a date.
Reference implementation used by the validator: `revenuescope.solver.rules.assertion_is_true(world, assertion, reporting_date)`. The grader implements this independently and must not import it.

## 8. Oracle facts (condition C) — `oracle/oracle_facts.json` (schema `oracle_facts.schema.json`)
`{schema_version, environment_id, completeness_note, relation_vocabulary, entities, financial_records, relationships, identity_mappings}`; every fact carries `oracle_fact_id` (`oracle:ent_e001`, `oracle:rec_d002`, `oracle:rel_e004_reseller_for_e003`). Contains ALL entities, records and edges (distractors preserved) and the full identity map; never selections, totals or rule specs. In C, models may submit canonical IDs and cite `oracle:*` IDs as evidence.

## 9. Model submission (schema `submission.schema.json`) — owned jointly by Layla/Luc
`{included_record_ids, total_usd_cents, evidence_record_ids, task_relevant_relationships:[{source_id, relation_type, target_id, valid_from, valid_to, supporting_record_ids}]}`. Observable IDs only (canonical allowed only in C). Grader maps aliases via id_map; no fuzzy repair. See playbook §7.6.

## 10. Tools, runs, scores
Unchanged from playbook §7.7–7.9 (Layla: tools/manifests/raw rows; Luc: score rows). Not restated here to avoid a competing copy.

## 11. Reference solver `rule_spec`
Documented in `revenuescope/solver/rules.py`: `{record_types, status_in, predicate}` with operators `all/any/not`, `in_scope{anchor, role, as_of}`, `channel{kind: direct|indirect, anchor, as_of}`, `active_on`, `superseded_on`, `agreement_in`, `created_on_or_before`, `created_after`. `as_of` ∈ {reporting_date, created_date, literal date}. Direct = contracting party inside the anchor's group; indirect = contracting party outside the group with a `reseller_for` edge to the end customer valid on the date. The grader must NOT import the solver (independence).

## Commands
```bash
python3 -m revenuescope.data.build             # rebuild all envs from authoring/specs (fails on solver/hand mismatch)
python3 -m revenuescope.data.validate          # validate every env on disk
uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data
```
