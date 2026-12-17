# RevenueScope dataset cards

Two dataset versions, versioned separately (ADR-0007, P-1):
- **v0.2**: the current evaluation set, frozen 2026-12-17;
- **v0.1.1**: the public legacy benchmark, unchanged; its card follows.

---

# v0.2 (frozen 2026-12-17; ADR-0007 with amendments A1–A6)

**Status:** frozen. The commitment is in [`datasets/v0.2/COMMITMENT.md`](../datasets/v0.2/COMMITMENT.md) and
[`datasets/v0.2/freeze.json`](../datasets/v0.2/freeze.json). Any substantive change makes a new version.

**Composition:**

| Split | Worlds | Tasks | Records per world | Where |
|---|---:|---:|---|---|
| development (`dev`) | 4 | 12 | 211–954 | public: `datasets/v0.2/data/dev/` |
| calibration (`pilot`) | 4 | 12 | 1,151–1,178 | confidential store |
| evaluation (`heldout`) | 20 | 60 | 1,129–1,187 (median 1,163) | confidential store |

**Families and difficulty:**
- Families: F1 hierarchy and roles; F2 channel and distribution; F3 temporal ownership and control; F4 contracts and
  commitments; F5 identity and records.
- Evaluation: four worlds per family. Difficulty levels 1–4 cover 8 / 12 / 20 / 20 tasks.
- Every world has three objectives whose answers differ, one of them a control objective.
- Semantics: [docs/v02/SEMANTICS.md](v02/SEMANTICS.md).

**How it was built** ([docs/v02/GENERATOR.md](v02/GENERATOR.md)):
- **Cores:** each world has a small hand-authored core: companies, ownership and channel structure, financial
  records, decoys, three objectives with hand answers. A seeded background generator adds about 1,100 records that
  never connect to the core.
- **Text:** all record text comes from deterministic templates (P-8).
- **Authors:** the cores, objectives and hand answers were written by Claude models acting as authoring agents.
- **IDs:** canonical and visible IDs are random tokens, so their order says nothing.

**What models see:**
- the objective;
- in A, five tools over the visible records;
- in B, every visible record;
- in C, the resolved facts.

All three use the `tables-v1` rendering ([docs/v02/RECORD_FORMAT.md](v02/RECORD_FORMAT.md)). The largest B prompt is
88.7k tokens (o200k) to 114k (Mistral-Nemo). Execution limits: [docs/v02/BUDGETS.md](v02/BUDGETS.md).

**Provenance and contamination:**
- The confidential worlds were authored with Claude, and their contents passed through Anthropic's API during
  authoring.
- They are **not** claimed to be unseen by Anthropic. Contamination risk cannot be excluded, above all for Anthropic
  models, and every v0.2 result must carry this note.
- Public development worlds and the generator code are public, and later models may be trained on them.

**Validation status** (four kinds, reported separately; [docs/v02/REVIEW.md](v02/REVIEW.md)):

| Kind | Status |
|---|---|
| AI-authored answer keys | All 84. The authoring agents report writing each hand answer before the reference solver ran; this order cannot be verified independently. |
| Deterministic validation | The reference solver agrees with every key. The 8-check suite passes on 28/28 worlds: validator, sufficiency, contrast, misreadings with wording lint, equal-dollar traps (57/62 non-control evaluation and calibration tasks), shortcut baselines, ID-order test (combined z = −0.67), style parity, table parity. Every Condition A focused route is derivable in at most 23 calls. |
| Independent blind review | Not run. AI blind review of confidential worlds needs separate approval. |
| Human domain-expert review | **Pending.** A stratified 15-task sample and blind packets are prepared in the confidential store. |

Required wording until the human review is complete: "automatically validated, AI-authored; human expert review
pending". Never "expert-validated".

**Known limitations:**
- Fictional, English-only, USD, one company's applications per world; the rules are those of SEMANTICS.md.
- In 13 of 24 confidential worlds, the hand-authored group's ownership registers are longer than background ones
  (about 690 against 190 characters; a style warning, not a failure).
  - This marks the group, but the objective already names that group.
  - It does not separate the group's members from the decoys inside it.
- The key-blind sweep completes the relevant evidence on 23 of 72 tasks at the 50-call cap (the one-third target is
  a heuristic).
- Models with a context window that cannot hold B plus their output limit cannot take part in the matched design.

**Access and release:**
- Confidential worlds, keys and seeds are kept in a local store with an access log and encrypted backups
  ([docs/v02/CONFIDENTIALITY.md](v02/CONFIDENTIALITY.md)).
- They stay private until the first v0.2 report is published and either 12 months have passed or a successor set
  exists ([docs/RELEASES.md](RELEASES.md)).
- On release they must hash to the commitment.

---

# v0.1.1 dataset card (pinned candidate: tag dataset-candidate-v0.1.1, ADR-0002)

**Scale and status.** A small, public test set: 12 fictional worlds of 22–35 visible records each, 36 tasks, with the
answer keys published. It is not a large-scale or sparse retrieval benchmark (ADR-0006).

Fictional data only. All companies, people and documents are invented. Built from hand-authored specs in
`authoring/specs/` (contains the hand-written answers; never shown to models) by `python3 -m revenuescope.data.build`. The build fails unless
the reference solver (`revenuescope/solver/rules.py`), evaluating each task's `rule_spec` over the canonical
facts, reproduces the independently hand-written answer exactly.

> **The answer keys are public.** Every task in this release, including the held-out split, ships with its answer key
> (`data/*/*/private/keys/`), and the hand-written answers in `authoring/specs/` are public too, so that anyone can
> re-grade the stored results. The `private/` directory name means
> "not shown to the model", not "secret". Treat v0.1.x as a **public test set**: it should no longer be considered a
> permanently private held-out set, and models trained after its release may have seen it. A private held-out split
> would need new worlds whose keys are never published.

## Splits
| split | environment | family | tasks | traps / relational complexity |
|---|---|---|---|---|
| dev | `dev_atlas_001` (`fixtures/atlas/`) | commercial | 3 | playbook §8 integration fixture; never in results |
| pilot | `pilot_helix_001` | commercial | 3 | 2-hop ownership; group shared-service centre signs for a subsidiary (no CRM parent); outside distributor; similar name (Helix Health Partners); distributor's own and third-party deals; closed-lost |
| pilot | `pilot_orion_001` | temporal | 3 | acquisition (2026-06-15) and divestiture (2026-04-01) with records created exactly on both boundaries; current vs at-creation vs acquired pipeline; similar name (Orionis) |
| pilot | `pilot_quanta_001` | contracts | 3 | replacement vs incremental amendments; signed-but-future replacement amendment; duplicate CRM renewal; subsidiary agreement; similar name (Quantum Freightworks) |
| heldout | `heldout_cobalt_001` | temporal | 3 | division-level target; intra-group transfer out (2026-05-01) and acquisition in (2026-07-01) with boundary records; transferred-out pipeline |
| heldout | `heldout_kestrel_001` | commercial | 3 | contracting-party vs end-customer attribution; procurement subsidiary buying for a NON-owned franchisee; distributor; 2-hop resort; similar name |
| heldout | `heldout_lumen_001` | contracts | 3 | replacement amendment effective ON the reporting date; order form expiring ON the reporting date + successor; draft amendment; closed-won renewal; similar name |
| heldout | `heldout_ridgeway_001` | temporal | 3 | acquisition applied to committed contracts; add-on signed pre-acquisition; boundary signature on completion date; 2-hop subsidiary; replacement amendment |
| heldout | `heldout_tidewater_001` | commercial | 3 | parent signs for subsidiary (direct); authorised distributor (indirect); non-reseller EPC contractor (neither) so direct + indirect != total; 2-hop; similar name |
| heldout | `heldout_marlin_001` | contracts | 3 | committed ACV split by direct vs reseller paper; parent signs for subsidiary; replacement amendment on reseller paper; cancelled amendment; similar-name company sharing the reseller |
| heldout | `heldout_granite_001` | temporal | 3 | 2-hop acquisition with later sale of the sub-subsidiary (ownership window); boundary records on both dates; reconciliation objective (attributed under exactly one basis) |
| heldout | `heldout_harbor_001` | commercial | 3 | captive (group-owned) distributor = direct; captive distributor resale to an outside customer; outside authorised distributor; 2-hop; similar name |

Totals: 3 pilot worlds / 9 tasks; 8 held-out worlds / 24 tasks (the roadmap target). Every pair group
changes membership across its three objectives (validator-enforced).

## Per-task artifacts
Public task (objective, metric, reporting date, date basis, allowed record types), private key (canonical set,
total cents, required relationship groups with alternatives, optional relationships, sufficient evidence sets in
the visible namespace and the oracle namespace, eligible universe, rationale, rule_spec, hand-check status).

## Validation performed (actual)
- `python3 -m revenuescope.data.build` → OK for all 12 environments (solver == hand answer for all 36 tasks).
- `uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data` → all pass (43 tests on 2026-12-16; 28 at `v0.1-hackathon`) (schema shape, oracle values == canonical facts, unique IDs, no dangling references, record fields = graph edges, integer cents, date formats, acyclic ownership, id_map completeness, no canonical IDs in visible files/tasks, oracle contains all facts and no answers, required assertions are world facts, manifest hashes).

## Heuristic baseline (predeclared)
`python3 -m revenuescope.solver.baseline_name_match` (name matching + naive group aggregation, same answer for all objectives of a world): see its printed sanity line; official scores come from the grader.

## NOT yet done (honest status)
- Independent answer agreement (Luc hand-solve from `review/packets/`) — pending.
- Practitioner review (DATA-02) — pending; disclose if unavailable.
- Search discoverability under the tool budget (Layla RUN-02) — pending.
- Freeze (FREEZE-01) — not frozen; dataset_version 0.1.0 is a candidate.
