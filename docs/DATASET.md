# RevenueScope dataset card — v0.1.1 (pinned candidate: tag dataset-candidate-v0.1.1, ADR-0002)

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
