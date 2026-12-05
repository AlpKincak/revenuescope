# Independent data and contract review — Luc to Alp

- Status: REVIEW for GRD-00/01 and 12 independent scope/total checks; relationship-policy decision pending.
- Owner Luc; agent Codex; reviewer Alp. Branch `luc/grading`, worktree `/home/riverpoet/personal/hack-luc-grading`; HEAD/base `59340b321e463d10da3c8ccf008a12a438bc0bdf`; all Luc changes uncommitted/unpushed.
- Data reviewed read-only at `218da2a0a3fd57754bf1826eca93a9acf32c6e46` (`origin/alp/data-03`), checkout `/home/riverpoet/personal/hack-alp-review`.
- Contract 1.0.0 PROPOSED. No approval or ratification is inferred from this coding review.
- Changed paths and runner compatibility details: `GRD-00-LAYLA.md`.

## Blind scope/amount check

Read Atlas visible CRM/Slack/finance records and `review/packets/pilot_{helix,orion,quanta}_001.md`; saved all selections, arithmetic, relied-on facts, source IDs and ambiguity notes **before opening keys or authoring specs**.
The saved review file's initial SHA256 was `d3626a96d5612f852969da1218e043e0444699f5f7c81cb33768af0783777443`, observed at 2026-12-05T20:10:10Z before key reads.

| World | T01 cents | T02 cents | T03 cents | Set and amount agreement |
|---|---|---|---|---|
| Atlas | 20000000 | 12000000 | 8000000 | 3/3 |
| Helix | 28000000 | 19000000 | 9000000 | 3/3 |
| Orion | 22500000 | 21500000 | 8000000 | 3/3 |
| Quanta | 30500000 | 31500000 | 24500000 | 3/3 |

**12/12 exact sets and totals agree.** No scope or amount defect found in these four worlds. No held-out worlds independently solved in this review. This is an independent team-agent check, not independent practitioner validation; it does not certify all relationship requirements or evidence annotations.

Specific checks: Helix shared-service contracting counts as direct; Labs is included through two ownership hops. Orion acquisition day is inclusive and sale day exclusive. Quanta A1 replaces the original, A2 is incremental, A3 is future-dated, and the duplicate renewal is counted once.

## Key fields / ADR-0001 review

- `eligible_record_ids` and `eligible_universe_usd_cents` are consumed directly. The grader validates unique known IDs, truth subset, nonnegative integer money, and equality of declared gross universe to summed eligible record values. No hidden universe guessing.
- `oracle_sufficient_evidence_sets` is used directly for C with oracle source IDs; A/B retain raw source IDs. Oracle object and financial allowlists include only explicitly exposed canonical/local IDs.
- `optional_relationships` and `hand_check` are sensible additions. Keep structural truth, relevance and independent-review provenance separate. No teammate-owned keys or review flags were edited.
- Harmless-alias proposal is implemented locally: deduplicate for scope, log duplicates, fail strict when the submitted amount is wrong. This remains a shared decision for humans.

## §7.10 — decision needed before relationship metric acceptance

Current scorer's development-only relationship policy uses exact typed directed edges and exact temporal qualifiers. The broader policy remains unratified; use **`--scope-only`** on Alp data to defer relationship metrics, explicitly null, without blocking exact-scope/total checks.

Review concerns / requested clarifications:
1. The proposed key `null` is a wildcard, while a graph `null` denotes an unbounded endpoint. Declare these two meanings explicitly, and test that an overqualified false submitted assertion cannot satisfy a requirement merely because the key endpoint is null. Required matching must also require factual truth.
2. An unqualified transitive ownership assertion true "on some date" does not establish ownership at the task's attribution date. Distinguish factual precision from task-relevant temporal sufficiency. A dated requirement must not be satisfied by an undated assertion.
3. Transitive ownership must have a nonempty common validity interval along the entire path; edges that existed at different, nonoverlapping times cannot establish ownership. Define what submitted dates mean for a derived edge (e.g. path interval intersection) and how multiple paths are represented. No fuzzy or post-hoc inference.
4. Annotated complete edge-chain alternatives are sufficient for the MVP and already fit the alternative-group interface. Consider requiring those until derived-edge temporal semantics are ratified. Do not call every true unnecessary edge false.

These are specific review requests, not unilateral changes to CONTRACT/ADR or Alp's solver. Relationship tests currently demonstrate only the local exact policy; they are not acceptance of §7.10.

## Reproduction and evidence

```bash
uv run --locked python -m revenuescope.grading.review \
  --review fixtures/atlas/expected/independent-review.json \
  --environment /home/riverpoet/personal/hack-alp-review/fixtures/atlas \
  --environment /home/riverpoet/personal/hack-alp-review/data/pilot/pilot_helix_001 \
  --environment /home/riverpoet/personal/hack-alp-review/data/pilot/pilot_orion_001 \
  --environment /home/riverpoet/personal/hack-alp-review/data/pilot/pilot_quanta_001 \
  --output /tmp/luc-independent-review.json
```

Actual output: `Compared 12 tasks; all_agree=True`.
Full suite with explicit data checkout: **115 passed in 0.97s**. Layla's unmodified four mock rows also grade against Alp's actual Atlas key and id map; replay is byte-identical. Grader never imports the reference solver.

Artifacts: `fixtures/atlas/expected/independent-review.json`, `results/analysis/atlas-compatibility/independent-review-comparison.json`, `scores-alp.jsonl`, replay and MOCK report. All hand-authored expected selections are separate from the implementation and data solver.

Next: Alp reviews the blind results and metric inputs; all three settle qualifier/inference and evidence/missingness policy before GRD-02 acceptance/freeze. Scope-and-total code is ready now for teammate review; ANA-01 final findings wait for immutable actual model batches. No paid calls, commits, pushes, merges, schema edits or held-out edits occurred.
