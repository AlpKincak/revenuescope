# v0.2 generator and validation suite (ADR-0007)

`revenuescope/datagen` builds v0.2 worlds from a **hand-authored relational core** plus a **seeded background**. The
output is the standard environment layout (docs/CONTRACT.md §4), so the existing validator, solver, runner (A/B/C),
grader and diagnostics apply unchanged. Semantics are limited to docs/v02/SEMANTICS.md.

## Layout

| Path | Content | Visibility |
|---|---|---|
| `authoring/v02/cores/dev_*.py` | development cores (DSL) | public |
| `datasets/v0.2/dev-worlds.json` | development build plan: core, seed, split, rejected seeds | public |
| `datasets/v0.2/data/dev/<world>/` | built development worlds (records, tasks, keys, oracle, private generation data) | public |
| `datasets/v0.2/index.json` | built worlds, sizes, families, difficulties, manifest hashes, dataset hash | public |
| `datasets/v0.2/protocol.json` | Condition A protocol for v0.2 (`strict-and-v2`, cap) | public |
| private store: `cores/`, `worlds.json`, `data/pilot/`, `data/heldout/`, `index.json` | calibration and evaluation | **confidential** |

Commands (the same for the private store, with its own `--plan` and `--root`):

```
python -m revenuescope.datagen.build  --plan datasets/v0.2/dev-worlds.json --root datasets/v0.2
python -m revenuescope.datagen.checks --root datasets/v0.2
python -m revenuescope.diagnostics.reachability --dataset v0.2 --root datasets/v0.2 --cap-splits dev
```

## Authoring a core (`revenuescope/datagen/core.py`)

- **Companies:** legal name; CRM account names (several means duplicate accounts); former names (renames); an explicit
  CRM parent where the CRM hierarchy is stale.
- **Facts:**
  - `Owns`: majority control (more than 50%) with dates; mergers are acquisitions;
  - `Stake`: minority, visible-only decoy;
  - `Resells`: single-hop, time-bounded;
  - `Franchise`: independently owned, visible-only decoy.
- **Records:**
  - `Opp`: optional `bill_to` contracting party, optional duplicate CRM entry;
  - `Renewal`, `OrderForm`, `Amendment` (incremental or replacement) under an `Agreement`.
- **Notes:** Slack notes with `{key}` (name) and `{key:id}` (visible ID) placeholders. `states=` declares which facts a
  note fully states, so it becomes an alternative provenance source.
- **Core lint (`lint.py`):** a core is executed by the build, so `load_core` first refuses any module that does more
  than declare DSL data. It rejects other imports, attribute or dunder access, `open`, `exec`, lambdas, classes and
  loops other than `for`.
- **Tasks:** exactly three per world. Each has a `rule_spec` over author keys and a hand-written expected answer.
  - The public `date_basis` is derived from the rule: `at_creation` when every scope test uses the creation date,
    else `current_as_of`, which is the v0.1.1 convention for mixed rules.
  - The build fails unless the reference solver reproduces every hand answer.
  - Hand answers are written by the authoring agent (Claude) before the solver runs. This is recorded in every key's
    `hand_check` as *not* human review.

## Background, identity and rendering

**Background** (`background.py`): unrelated business activity drawn from fixed vocabularies and templates (P-8):
- customers, groups (registers, acquisitions, mergers, incorporations, transfers, sales between groups,
  divestitures);
- partners with reseller agreements, franchise brands, minority stakes, renames, duplicate accounts and deals;
- contracts (order forms, incremental and replacement amendments, renewals), booking drafts, look-alikes named with
  the core's brand words, and routine Slack traffic.

It never connects to the core: there is no ownership, channel or billing relation across, and a test enforces this.
A **style quota** gives every world's background every record style a core can use. This is checked by the suite's
style-parity test, so record type, fields or text style cannot separate core from background.

**Identity** (`render.py`):
- canonical IDs (E###, D###) and visible IDs (`crm:acct_<random>`, `finance:txn_<random>` and so on) are drawn from the
  seed in shuffled order;
- record order in files is ID order, which is therefore random with respect to answers.

**Provenance and evidence (P-4):** the renderer records which visible records state each fact:
- a record;
- a billing role;
- an ownership edge (register, transactions or a note);
- a channel edge;
- a replacement;
- an identity link (legal entity record, name-change notice or note).

A task's sufficient evidence sets are the records stating:
- the answer and related candidate records (records of companies the rule's anchors can reach on some date);
- billing roles when the rule reads them;
- the tested ownership, channel and replacement edges;
- identity links.

Up to two alternatives are given, from the first and the last provenance source of each fact.

Ownership and channel edges count only when they touch the rule's reach; replacement edges only when they touch a
related candidate record. Unrelated background edges never enter a key. Keys keep the v0.1.1 schema. Required
relationship groups are the rule-read edges whose removal changes the solver's answer; the other tested edges are
optional.

## Validation suite (`checks.py`; deterministic, gold-aware, no model)

| Check | Rule (pre-set) |
|---|---|
| validator | the existing environment validator passes |
| sufficiency | each evidence set, reduced to the facts it states, re-derives the answer |
| contrast | the three answers differ pairwise; at least one control objective (difficulty 1–2) |
| misreadings and wording | rule variants (role swap, date basis swap, traversal toggle, channel drop or swap, replacement or effectiveness ignored, status widened) and world perturbations (boundary off by one day, minority stakes or franchises as control, stale CRM hierarchy as truth); every misreading that changes the answer must have its disambiguating rule stated in the objective |
| traps | wrong record sets among related candidates with exactly the correct total (target: at least 80% of non-control tasks) |
| shortcuts | status-only, brand-name, largest-k, first-k by visible ID, canonical ID or creation time must not reproduce an answer; visible-ID order (random token, within the rule's record types) must not predict membership: per task \|z\| ≤ 3.5, combined over worlds \|z\| ≤ 3 |
| style parity | every core record type appears in the background with the same field sets; text-length ratio reported |
| table parity (`tables-v1`) | every table of the v0.2 record format (application, record type, set of keys) that holds a core record also holds background records, so grouping singles out nothing (ADR-0007, A1) |
| reachability (P-7) | focused, derivable routes of at most 25 calls; cap = ceil5(2 × longest route) over calibration and evaluation tasks; key-blind sweep completion reported |

**Regeneration rule:** a world that fails is regenerated with the next seed (or a revised core) before any model sees
it. Rejected seeds and the failed check are recorded in the build plan. Two development worlds were regenerated this
way: a chance first-k match on a one-record control answer, and one on two of five open renewals.

## World size, selectivity margin and context (measured; a decision is open)

Under `strict-and-v2`, paging through a whole world costs about N/10 calls, so a relevance-blind sweep's success at the
cap depends on world size. The table is measured on the development cores at cap 40, three seeds each, 36 tasks.
Focused routes reach at most 17–18 calls at every size, so the cap stays 40.

| Visible records | Key-blind sweep completes | Sweep sees | B prompt (chars/4) | C prompt (chars/4) |
|---:|---:|---:|---:|---:|
| about 500 | 58% | 51% | about 50k | about 40k |
| about 730 | 47% | 48% | about 75k | about 60k |
| about 950 | 22% | 42% | about 97k | about 77k |
| about 1,170 | 11% | 34% | about 120k | about 95k |

- **The rule.** P-7 sets the target at most one third of tasks and says to raise background volume rather than cut the
  cap. That points to about 900–1,000 records.
- **The cost.** B at about 97k tokens (an estimate; real tokenizers on JSON may count more) excludes models with a
  context window under about 128k from B, and roughly doubles B and C input cost.
- **Fragility.** The sweep is a fixed answer-unaware strategy that pages through the date token of the objective. Its
  success moves with rendering details: removing one dated sentence from account text raised completion from 7/12 to
  9/12 on the development worlds.

**Applied to the freeze candidate** (24 confidential worlds; aggregates only):

| Background | Records per world | Key-blind sweep at cap 50 | Outcome |
|---|---|---:|---|
| 950 | about 1,000 | 25/72 (34.7%) | above one third, so volume is raised |
| 1,100 | 1,129–1,187 | 23/72 (31.9%) | meets the target |

At 1,100: longest focused route 23 calls, cap 50, all 24 worlds pass the suite. B is 112k–120k tokens and C 90k–98k
(characters ÷ 4).

The rule is satisfied, but B now exceeds a 128k context window once tokenizer overhead is counted. The size question
stays open for decision, and the public commitment is held until it is settled. The generator takes the size per
world from the build plan (`background_records`), so the cores do not depend on the choice.
