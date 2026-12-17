# Phase 3: dataset expansion and validation plan (proposal for review)

- **Status:** **approved 2026-12-17.** The decisions are recorded in [ADR-0007](../../decisions/ADR-0007.md), which takes
  precedence where the two differ; semantics boundaries are in [docs/v02/SEMANTICS.md](../v02/SEMANTICS.md). No paid
  inference is authorized.
- **Based on:** `main` at `5bc8067`. The Valkyrie retry path (PR #12) is complete.
- **Evidence:** every number below comes from three scripts in `docs/design/phase3/`. All are analysis only: no model
  calls, nothing written to the dataset.
  - `coverage_audit.py` audits v0.1.1.
  - `scaling_probe.py` measures Condition A and token sizes in larger prototype worlds built from seeded background.
    Besides its main summary, its functions `compare_policies()` and `policy_experiments()` produce the §7 comparisons.
  - `cost_model.py` gives runs, calls, tokens and statistical precision.
- **Labels:** **[P-n]** marks a decision that needs your approval. All are listed in §10.

## 0. Summary

1. **v0.1.1 becomes the public legacy benchmark.** Its data, keys, solver, grader, results and conclusions stay frozen.
   The new dataset is a separately versioned extension, **v0.2**.
2. **The audit finds v0.1.1 deep but narrow and tiny.**
   - **Well covered:** group membership by ownership on the reporting date, look-alike name traps, created-date versus
     reporting-date attribution, and record-level traps where a wrong record set gives the right total.
   - **Thin:** the contracting-party role (2 of 33 tasks), channels (4 direct, 4 indirect), deep hierarchies (none deeper
     than 2), time-bounded channel relationships (none), franchises, renames and partial ownership (none), and control
     tasks (no level-1 tasks).
   - **Small and visible:** every world has 24–35 records, and the answer keys are public.
3. **Recommended size: 60 confidential evaluation tasks** (20 worlds × 3 contrasting objectives) in **five task
   families**, with about a third control or simpler tasks. Around them sit 12 calibration tasks and 12 public
   development tasks. Sixty tasks bring a single condition's 95% interval from ±25 to about ±16 points. Moving to 72
   buys only 1.4 more points for 20% more cost.
4. **Worlds of about 400–600 visible records** (median about 500): roughly 90% realistic background around a
   hand-authored relational core. This size is where Condition A starts to measure selective retrieval:

   | | v0.1.1 worlds | 500-record prototype |
   |---|---|---|
   | Key-blind sweep with 30 calls completes the task-relevant evidence | 33/33 tasks | 1/33 |
   | Share of the world that sweep retrieves | 88% | 35% |
   | Focused targeted route to the evidence | at most 16 calls | at most 19 calls |

5. **Condition A must change for large worlds, before any model output** [P-6, P-7].
   - Remove the search's 50-result truncation. It never binds in v0.1.1, so behavior there is identical, but in large
     worlds it can hide evidence behind common words.
   - Re-derive the cap for v0.2 with a simpler rule. The prototype points to **40 calls**.
6. **A confidential split with documented storage, backup, access control and hash commitments.** Model sandboxes
   receive only condition-specific visible inputs. Keys and seeds never leave the private store. Public CI keeps testing
   the full pipeline on the public development worlds.
7. **Validation:**
   - a deterministic solver and provenance-derived evidence;
   - shortcut detectors and contrast-consistency checks;
   - Condition A reachability;
   - AI blind review, disclosed as AI;
   - a **human revenue-operations or finance practitioner** review of a stratified sample. AI review is never presented
     as human validation.
8. **Cost per model at 60 tasks:** 612 runs; 3,300–8,800 inference calls; 35–178 million input tokens and 0.8–44
   million output tokens, depending on agent behavior and reasoning style (§8).

## 1. Coverage audit of v0.1.1 (33 scored tasks, 11 worlds; Atlas dev excluded)

### 1.1 What the dataset contains

| Dimension | v0.1.1 |
|---|---|
| Families | commercial 12, temporal 12, contracts 9 |
| Difficulty (1–4) | level 1: 0, level 2: 1, level 3: 11, level 4: 21 |
| Metric | open pipeline ACV 23, committed ACV 10 |
| Date basis | as of reporting date 29, at creation 4; `as_of: created_date` appears in 8 rules |
| Roles tested | end customer 32 tasks, **contracting party 2** |
| Channel | direct 4, indirect 4 |
| Contracts | `active_on` 10, `superseded_on` 10, `agreement_in` 2 |
| Required relation types | owns 30, end_customer_of 18, contracting_party_of 10, supersedes 7, **reseller_for 4**, **covered_by 2**; `assigned_to` unused |
| Dated requirements | 11 tasks; dated ownership edges in 4 worlds; **dated reseller edges: 0** |
| Ownership depth | at most 2 levels (7 worlds), 1 level (4 worlds) |
| Worlds where billing and deployment entities differ | 5 of 11 |
| World size | 24–35 visible records, 3–7 companies, 7–10 candidate records; answers of 1–5 records |
| Evidence spread | 8 tasks need 1 app, 19 need 2, 6 need 3; Slack needed in 6 |
| Look-alikes | in 30 of 33 tasks' annotated evidence; 13 distinct decoys (similar names, one branded franchisee) |
| Objective contrasts | each pair of a world's objectives changes 1–5 records; no world has two identical answers |
| Record-level traps | 27 of 33 tasks have a wrong record set with exactly the right total (report §5) |

### 1.2 Covered and underrepresented

**Sufficiently covered** for a first benchmark:
- group membership by ownership on the reporting date (end-customer role);
- acquisition and transfer timing with created-date versus reporting-date attribution;
- look-alike names;
- replacement versus incremental amendments, at a moderate level;
- record-level traps where a wrong set gives the right total.

**Underrepresented or missing:**

| Capability | Status |
|---|---|
| **Contracting-party and billing scopes** | 2 tasks |
| **Channels** (resellers, distributors, two-tier distribution, marketplaces) | 4 + 4 tasks; never time-bounded |
| **Franchises and brand licensing, versus ownership** | one textual instance; no task tests it directly |
| **Deep hierarchies** (3 or more levels), shared-service centers, intra-group billing entities | depth at most 2; shared services once |
| **Partial ownership and control thresholds** (majority control read from registers) | none |
| **Identity over time** (renames, rebrands, mergers of entities, trading names) | none |
| **Conflicting systems with a stated system of record** (for example a stale CRM parent versus an authoritative finance register) | none |
| **Renewals versus expansions, cancellations** | few |
| **Control tasks** (simple scopes that isolate tool use and basic application) | no level-1 task |
| **Realistic application volume** | 24–35 records |

### 1.3 Shortcut and leakage findings

| Check | Result | Consequence for v0.2 |
|---|---|---|
| Answer is exactly the first *k* candidate records by local ID number | 4 of 33 tasks (chance ≈ 1.7) | mild authoring-order signal; v0.2 uses random opaque IDs |
| Local ID numbers mirror canonical numbering (`opp_c02` ↔ `D002`) | 5 of 8 held-out worlds | generation artifact; v0.2 decorrelates IDs |
| Status-only baseline (every candidate with the required status) | 0/33 exact | no status shortcut |
| Status plus brand name | 2/33 exact | equals the published name baseline (2/33) |
| Cue words in record text ("exclude", "in scope", …) | none | keep the scanner |
| Visible text or tasks containing canonical IDs | none (the validator rejects them) | keep |
| Public answer keys | yes, by design | v0.2 evaluation keys stay confidential (§5) |

## 2. Proposed task families and difficulty

The core design is unchanged: **the business reality is constant, and contrasting objectives change which entities and
deals qualify**. Every world has three objectives, every objective is fully specified in its wording, and difficulty
never comes from ambiguity, missing information or tool restrictions.

| Family | Tests | Example contrast in one world |
|---|---|---|
| **F1 Hierarchy and roles** | deep ownership (3–4 levels), shared-service centers, billing versus deploying entity, contracting-party scopes | group pipeline by end customer / by contracting party / by end customer excluding intra-group service centers |
| **F2 Channel and distribution** | resellers, two-tier distributors, marketplaces, franchisees and brand licensees (branded but not owned), time-bounded channel agreements | direct / indirect through authorized resellers on the deal date / all brand-related including franchisees |
| **F3 Temporal ownership and control** | acquisitions, divestitures, intra-group transfers, effective dates, majority control from registers (with the threshold stated), created-date versus reporting-date attribution | current control / control on the deal's creation date / transferred-out pipeline |
| **F4 Contracts and commitments** | replacement versus incremental amendments, renewals versus expansions, cancellations, agreement scope, in-effect dates | committed ACV / renewal pipeline / expansion-only pipeline |
| **F5 Identity and records** | renames and rebrands, entity mergers, duplicate records across systems, trading names, conflicting systems with a stated system of record | pipeline of the merged entity / of the pre-merger brand / excluding duplicates |

**Difficulty**, using the existing 1–4 scale (60 tasks):

| Level | Share | Meaning |
|---|---|---|
| 1 (control) | 8 | Direct scope of a single named entity; little relationship reasoning. Separates tool-use failures from reasoning failures. |
| 2 | 12 | One relationship type, one hop, no dates |
| 3 | 20 | Multiple relationship types or hops, or one temporal condition |
| 4 | 20 | Selective traversal combining hierarchy, channel or contracts, dates and exclusions |

Within each family, every world gets one simpler objective and two harder ones. Families are balanced at **4 evaluation
worlds (12 tasks) each**, and every world also carries secondary features from other families, which is what realism
requires.

**Vocabulary and grading stay compatible [P-3].** The six relation types and the frozen grader are kept:
- franchises and brand licences are non-owned companies with their own records;
- partial ownership becomes an `owns` edge only when the stated control threshold is met;
- renames and mergers are identity aliases of one canonical entity.

No new relation type is required, so the prompt-v2 vocabulary, the grader and the A/B/C machinery apply unchanged.

## 3. Number and size of business environments

| Split | Worlds | Tasks | Size (visible records) | Visibility |
|---|---:|---:|---|---|
| **Public development** (`v0.2-dev`) | 4 | 12 | 2 at about 150 (fast CI), 2 at about 500 (infrastructure at scale) | public: records, keys, seeds |
| **Calibration** (`v0.2-cal`) | 4 | 12 | about 500 | confidential until the evaluation is reported [P-5] |
| **Confidential evaluation** (`v0.2-eval`) | 20 | 60 | 400–600 (median about 500) | confidential |
| **Legacy** (`v0.1.1`) | 11 (+ Atlas) | 33 (+ 3) | 22–35 | public; frozen |

**Composition of an evaluation world:**
- a hand-authored relational core of 10–25 network items (8–15 companies, 12–30 candidate records);
- 3–8 look-alike entities (similar names, trading names, branded franchisees);
- about 90% seeded background: other customers' accounts, opportunities, contracts and legal entities, and routine
  Slack traffic.

Evidence is deliberately spread across all three applications.

**Why about 500 records.** Measured on prototype worlds (the real v0.1.1 cores plus seeded background; `scaling_probe.py`):

| World size | B prompt (tokens) | C prompt (tokens) | Key-blind sweep at 30 calls: completes evidence / share of world | Focused targeted route (median / p90 / max calls) |
|---|---:|---:|---|---|
| v0.1.1 (about 30) | 3,100 | 3,000 | 33/33 · 88% | 6 / 14 / 16 |
| about 100 | 8,300 | 9,800 | 33/33 · 79% | n/a |
| about 200 | 15,600 | 18,900 | 16/33 · 69% | n/a |
| about 300 | 22,900 | 28,200 | 4/33 · 55% | 8 / 17 / 19 |
| about 500 | 37,400 | 46,300 | 1/33 · 35% | 13 / 18 / 19 |

- **Below about 200 records**, an agent with no idea what is relevant still gathers the evidence within the budget.
- **From about 300 records**, it mostly cannot, while focused agents still can.
- **About 500 records** keeps B and C well inside current context windows (under 50k tokens) and roughly triples
  today's B and C cost per call relative to 300 records.

## 4. Dataset generation architecture

```
authoring/v02/cores/<world>.py      hand-authored relational core: entities, ownership and channel graph with dates,
                                   candidate records, look-alikes, three objectives with rule_spec and hand answers
        │
        ▼
generator (public code, private seed per world)
  ├─ background: other customers, deals, contracts, legal entities, Slack traffic (seeded vocabularies, value and
  │  date distributions, configurable look-alike rate; never connected to the core's network)
  ├─ identity layer: opaque random local IDs, aliases, renames and duplicates across systems
  └─ renderer: canonical facts → CRM / Slack / finance records, with a provenance map (fact → records that state it)
        │
        ▼
canonical world + visible apps + oracle facts + keys
  ├─ answers: reference solver from rule_spec, required to equal the core's hand answer
  ├─ evidence sets: derived from provenance (task-relevant facts → their records), not hand-listed
  └─ eligible (candidate) universe [P-4]
        │
        ▼
validation suite (§6) ──► split assignment ──► private store (evaluation, calibration) / public repository (dev)
```

- **Builds on the existing toolchain.** The `rule_spec` operators, reference solver, validators, oracle format, schemas,
  runner, grader and diagnostics are reused. The renderer and the background generator are new.
- **Deterministic.** Given a core and a seed, the generator produces byte-identical output, and a world's manifest
  records the core hash, generator version and seed hash.
- **Opaque identifiers.** IDs are random tokens drawn from the seed: no sequential numbering, no correlation with answer
  membership, and record order is shuffled. The shortcut detectors (§6) check this.
- **Text.** Slack and notes text comes from templates with seeded variation [P-8]. If paraphrasing by a language model is
  approved later, its output is validated by the same checks and frozen.
- **Equal-dollar traps by construction.** Values are drawn so that most tasks have at least one wrong record set with
  exactly the correct total. The target is at least 80% of tasks, against 27/33 in v0.1.1.
- **Evidence sets from provenance [P-4].** Each task's sufficient evidence sets are the records stating the facts the rule
  needs: answer records, network membership and the rule-read edges. They are not the whole candidate universe, which
  would mean hundreds of records in a 500-record world. The legacy definition stays in force for v0.1.1.

## 5. Public and confidential split strategy

**What goes where:**

| Artifact | Public repository | Private store |
|---|---|---|
| Generator code, schemas, validators, runner, grader, diagnostics | yes | (from public) |
| Development worlds: records, keys, seeds | yes | — |
| Calibration and evaluation cores, seeds, keys, rendered worlds, oracle files | **no** | yes |
| Evaluation manifest hash (commitment) | yes, at freeze | yes |
| Evaluation run outputs (raw rows, transcripts with tool results), scores, diagnostics | aggregates only | yes |

**Storage, backup and access [P-5]:**
- **Primary:** a private repository (for example `AlpKincak/revenuescope-confidential`) with access for Alp only, branch
  protection, no CI secrets and no forks.
- **Backups:** encrypted `git bundle` archives (age or GPG, a key held only by Alp) on two separate media, refreshed at
  each freeze. Each backup's SHA-256 is recorded, and a restore test is run (the same procedure already used for the
  run-04 backup).
- **Access log:** who accessed confidential artifacts, and when, recorded in the private repository.
- **Commit-then-reveal:** at freeze, the public repository records the SHA-256 of the evaluation manifest, which itself
  lists the hash of every world file. A later release can be verified against it.
- **Release policy:** undecided [P-5]. Options are to release after the evaluation is reported, after N months, or when
  a successor version exists.
- **Canary:** an optional per-file canary GUID in confidential files, to detect training contamination if leaked [P-5].

**Isolation during runs:**
- The bundle builder reads a private data root, and the existing runner already takes any root.
- It writes only condition-specific model-visible inputs: A gets visible records, B its prompt, C the oracle prompt.
- Keys, rules, evidence sets, solver output and seeds are never bundled. The existing bundle-content test extends to
  confidential bundles.
- Grading, attribution and reachability run on Alp's machine against the private root.

**Disclosed limits:**
- Evaluation inputs necessarily reach Valkyrie and the model providers when runs execute. Providers with zero-retention
  options are preferred where available [P-5].
- Confidentiality protects the keys and the item pool, not the visible inputs of a run.

**Public testability.** CI runs the full pipeline on the public development worlds:
- generation determinism, the validators and shortcut detectors;
- reachability;
- the 54-cell simulated A/B/C gate (moved to a 500-record development world);
- retry, collection, grading and registry verification.

The confidential worlds go through the same code, run privately, with the hashes of the reports recorded.

## 6. Validation and independent review

Deterministic checks run on every split before freeze. None uses model outputs.

1. **Solver agreement:** the reference solver reproduces each core's hand answer from `rule_spec`.
2. **Integrity:** the existing validators (schemas, IDs, money, dates, acyclic ownership, oracle equals canonical, no
   canonical IDs in visible text), extended to aliases and renames.
3. **Determinability:**
   - the provenance-derived evidence must be sufficient: the solver, run on that evidence alone, reproduces the answer;
   - each objective is checked against a list of plausible misreadings (contracting party versus end customer, created
     versus reporting date, inclusive versus exclusive boundaries, franchise versus ownership, control threshold);
   - each misreading must give a different answer, so it is detectable as an error rather than ambiguity, and the
     objective text must state the disambiguating rule explicitly (a wording lint).
4. **Contrast consistency:**
   - a world's three objectives produce pairwise different answers, each pair changing at least one record;
   - every changed record is explained by the rule that varies (evaluated record by record);
   - at least one control objective per world.
5. **Aggregate versus selection:** each task reports how many wrong record sets give the right total (target: at least
   80% of tasks have at least one), with normalized scope-error diagnostics.
6. **Shortcut detectors** (each with a pre-set threshold):
   - ID order predicting membership (AUC, first-*k*);
   - simple baselines: status-only, brand-name, largest values, single app;
   - record order;
   - wording that repeats across worlds and predicts answers;
   - cue words;
   - canonical-number alignment.

   A world that fails is regenerated with a new seed or a revised core, before any model has seen it.
7. **Condition A reachability:** the route-based acceptance (ADR-0006, D2) with the focused route finder and the v0.2 cap
   rule (§7). Every task must have derivable targeted and shortest routes within half the cap.

**Independent review:**
- **AI blind review**, always disclosed as AI. Agents (for example Codex or Claude) solve tasks blind before seeing the
  keys:
  - all development tasks;
  - on calibration and evaluation tasks, only through zero-data-retention endpoints, or not at all [P-9].

  Disagreements are adjudicated against the rules. **AI review is never reported as human or expert validation.**
- **Human revenue-operations or finance practitioner review** [P-9]:
  - one or two practitioners review a stratified sample of 12–15 evaluation tasks (all five families and every novel
    rule type) plus the definitions;
  - for each task they solve blind from the facts, then rate realism, wording clarity and whether the "correct" scope
    matches professional judgment;
  - effort is about 15–25 practitioner hours;
  - reviewers' roles and experience are recorded; their names only with consent.

  Elements that most need an expert:

  | Area | Points |
  |---|---|
  | Revenue definitions | committed ACV versus open pipeline, renewals versus expansions, treatment of cancellations and replacement amendments |
  | Ownership and control | majority-control thresholds, franchise and brand licensing versus ownership, shared-service centers and intra-group billing |
  | Channels | reseller and distributor attribution conventions, effective-date and booking-date conventions |
  | Realism | of the records and corporate structures |

## 7. Condition A budget and reachability for larger worlds

The 30-call cap was derived from v0.1.1 and is not assumed for v0.2. The deterministic prototype analysis
(`scaling_probe.py`; no model output) shows two things:

1. **The search's 50-result truncation becomes binding.** In 500-record worlds with look-alikes, a brand word can match
   more than 50 records in one app. Records reachable only through that word then fall past the cap. A greedy route
   finder that relied on brand words produced 50–70-call routes, and in 3 tasks no precise route at all. That is a tool
   restriction, not task difficulty. **[P-6]** Adopt `strict-and-v2` for v0.2:

   | Aspect | `strict-and-v2` |
   |---|---|
   | Matching, indexing, ID order, page size | identical to `strict-and-v1` |
   | Total number of results | no limit (agents page through) |
   | Behavior on v0.1.1 | identical to v1, since no v0.1.1 app has more than 20 records; verified in the probe |

   The alternative is to keep v1 and require the generator to give every evidence record a precise path, which the
   reachability check enforces.
2. **A competent agent still needs few calls.** A relevance-aware route finder (gold-aware feasibility) reaches every
   task's relevant evidence in a median of 13 calls, at most 19, at about 500 records, under either policy.
3. **Indiscriminate retrieval mostly fails at the caps under consideration** (500 records):

   | Cap | 30 | 40 | 50 |
   |---|---|---|---|
   | `strict-and-v1`: sweep completes the evidence on | 1/33 | 8/33 | 9/33 |
   | no truncation: sweep completes the evidence on | 10/33 | 10/33 | 10/33 |

   Removing truncation makes indiscriminate sweeps somewhat more effective at small caps (10/33 against 1/33 at 30
   calls), because broad words page through everything. That is the honest cost of not hiding evidence. The selectivity
   margin still stays within one third of tasks at the caps considered.
4. **Route length grows with the core:** about 0.9 calls per network item in v0.1.1. The larger v0.2 cores (10–25 items)
   can push the longest routes to about 25 calls.

**[P-7] Budget rule for v0.2.** Computed on the final calibration and evaluation worlds, before any model output:
- **cap** = the smallest multiple of 5 that is at least 2 × the longest focused targeted route;
- **world-design constraint:** every task's focused route must be at most 25 calls, otherwise the world is revised
  structurally;
- **reported selectivity margin:** the key-blind sweep's completion rate at the cap (target at most one third of tasks).
  If it is exceeded, background volume is raised; the cap is never cut.

The prototype gives **40** (2 × 19, rounded). The legacy 30-call cap and v0.1.1 results stay unchanged.

Other Condition A elements carry over: the tools, accounting, reminder, 3 submission attempts, native tool calling,
replay, attribution and retry path. The environment card lists v0.2's record types, so its hash differs per dataset
version.

**Effect on A/B/C:** none on the definitions. A still sees records only through tools; B gets every record (about 37k
tokens); C gets every fact, distractors and background included (about 46k tokens).

## 8. Experimental cost: runs and tokens (per model)

**Assumptions:**

| Item | Value |
|---|---|
| Design | 3 conditions × 3 repetitions on evaluation tasks |
| Qualification | 6 public development tasks × 3 conditions × 1 repetition |
| Calibration | 12 calibration tasks × 3 conditions × 1 repetition |
| Infrastructure retries | +3% |
| Token contingency | +15% |
| Prompt sizes at about 500 records | B 37k; C 46k; A first request 1.7k; about 700 tokens per returned page |

A's input grows with the square of its turn count, because every turn resends the conversation. Cumulative A input per
run is about **65k** (13 calls), **239k** (25 calls) or **676k** (40 calls).

| Evaluation tasks | Runs per model | A behavior | Inference calls | Input tokens (M) | Output tokens (M): non-reasoning / moderate / heavy reasoning |
|---:|---:|---|---:|---:|---|
| 48 | 501 | targeted (13 calls) | 2,672 | 28.4 | 0.6 / 5.6 / 15.4 |
| 48 | 501 | exploratory (25) | 4,676 | 61.9 | 1.0 / 9.0 / 24.6 |
| 48 | 501 | budget spent (40) | 7,181 | 145.9 | 1.4 / 13.4 / 36.1 |
| **60** | **612** | targeted | 3,264 | 34.7 | 0.8 / 6.8 / 18.8 |
| **60** | **612** | exploratory | 5,712 | 75.6 | 1.2 / 11.0 / 30.0 |
| **60** | **612** | budget spent | 8,772 | 178.2 | 1.7 / 16.3 / 44.1 |
| 72 | 724 | targeted | 3,861 | 41.0 | 0.9 / 8.1 / 22.2 |
| 72 | 724 | exploratory | 6,757 | 89.4 | 1.4 / 13.0 / 35.5 |
| 72 | 724 | budget spent | 10,377 | 210.8 | 2.0 / 19.3 / 52.2 |

**Output profiles:**

| Profile | Tokens per B/C answer | Tokens per A turn |
|---|---:|---:|
| Non-reasoning | 600 | 150 |
| Moderate reasoning | 4,000 | 1,500 |
| Heavy reasoning (like the Kimi diagnostic) | 12,000 | 4,000 |

**Precision** (one condition's exact-scope rate, p = 0.5, intraclass correlation 0.3 within a world, 95% half-width):

| Tasks | 24 (today) | 48 | 60 | 72 |
|---|---|---|---|---|
| Half-width | ±25 points | ±18 | ±16 | ±15 |

Paired within-model comparisons (A versus B versus C on the same tasks) are tighter than these intervals.

**Cost levers** [P-10]:
- **Prompt caching** of repeated prefixes: A resends its history every turn, so cached-input pricing can cut A's input
  cost severalfold where providers support it.
- **Putting the data before the objective** in B/C prompts would let a world's nine B (or C) runs share a cached prefix.
  This is a v0.2 prompt-layout change.
- **Fewer models,** or a two-stage design: all models on the 60 tasks with one repetition, then three repetitions for
  finalists. That is a protocol change from the approved three repetitions, so it needs your decision.

Converting tokens to money needs each model's prices (input, cached input, output, reasoning billing), gateway and
Valkyrie charges, and the spending cap.

## 9. Sequential implementation roadmap

Each step has acceptance tests, and paid steps need explicit approval.

| Step | Work | Acceptance |
|---|---|---|
| **P3.0 Gate** | approve this design; record it as ADR-0007 | approved |
| **P3.1** | v0.2 schema additions (aliases, renames, control percentages in visible records; dataset-version-scoped card) with no change to relation types or grader; `strict-and-v2` if approved | legacy tests and reproduction byte-identical; v1 and v2 identical on v0.1.1 |
| **P3.2** | generator: background, identity layer, renderer with provenance; deterministic seeds; opaque IDs | byte-identical regeneration; determinism tests in CI |
| **P3.3** | validation suite (§6): sufficiency, misreading lint, contrast consistency, trap counts, shortcut detectors with thresholds, focused route finder and v0.2 reachability | each detector shown to catch a planted defect |
| **P3.4** | public development worlds (4); CI on them; move the 54-cell gate to a 500-record development world | CI green; reachability and shortcut reports published |
| **P3.5** | private store, encrypted backups with restore test, access log, commitment procedure; private grading workflow | restore verified; dry-run commitment |
| **P3.6** | author the 4 calibration and 20 evaluation cores; generate; validate privately | every check passes; budget rule computed |
| **P3.7** | AI blind review (dev; calibration and evaluation only as approved); human practitioner review of the sample; adjudication; uniform fixes | review records; no change after any model output |
| **P3.8** | freeze: hashes, commitment in the public repository, cap and profiles pre-registered (ADR) | tag and commitment published |
| **P3.9 (paid; approval)** | qualification on development worlds, then calibration (usage only) | inference profiles fixed |
| **P3.10 (paid; approval)** | evaluation of 60 tasks × A/B/C × 3 repetitions per model | registered privately; aggregates published |

## 10. Decisions requiring your approval

| # | Decision | Recommendation |
|---|---|---|
| P-1 | v0.2 as a separately versioned extension; v0.1.1 frozen as the public legacy benchmark | approve |
| P-2 | Size: 60 confidential evaluation tasks (20 worlds), 12 calibration, 12 public development | approve 60 (48 cheapest; 72 only +1.4 points of precision) |
| P-3 | Five families (F1–F5) and the difficulty mix (8/12/20/20); keep the six relation types and the frozen grader | approve |
| P-4 | Evidence sets derived from provenance (task-relevant), and an eligible "candidate universe" (network-related records plus documented look-alikes) for v0.2 metrics | approve; the legacy definitions stay for v0.1.1 |
| P-5 | Confidential storage (private repository, encrypted backups, access log, commitments); release policy; canaries; preference for zero-retention providers | approve storage; choose a release policy; canaries optional |
| P-6 | Search policy `strict-and-v2` for v0.2 (no result truncation; otherwise identical) | approve |
| P-7 | v0.2 budget rule (2 × longest focused route, rounded up to 5; routes at most 25; selectivity margin reported); expected cap 40 | approve the rule; the value is fixed at freeze |
| P-8 | Text generation: templates with seeded variation (language-model paraphrase only if approved and validated) | templates only, initially |
| P-9 | Independent review: AI blind review scope on confidential splits (zero-retention or none); human practitioner review (12–15 tasks, about 15–25 hours) | approve both; recruiting needs your decision |
| P-10 | Cost levers: B/C prompt layout for caching, and any two-stage repetition design | decide after models and prices are known |
| P-11 | Models, providers and the spending cap for qualification, calibration and evaluation | open; no paid inference is authorized |
