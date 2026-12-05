# REVIEW-01 handoff

- **Ticket:** REVIEW-01 — blind solve and defect review, including batch 2 and the final ADR-0004 verification.
- **Status:** REVIEW. F2–F4 are resolved. F1's original role bundles are fixed, but Cobalt t03/R4 still requires an untested outside-owner fact. A minor private-description wording cleanup remains.
- **Owner:** Alp.
- **Agent:** Codex.
- **Branch:** `alp/review-01`.
- **Latest source reviewed:** `alp/data-03b` at `d9da2a6ddf5a37134be490134a01e53abffeeab9`.
- **Latest authorised merge:** `de244a7883fbd6dde7bc06a0a7facb78e486317b`.
- **Head / uncommitted status at handoff authoring:** HEAD is the latest merge; only the review report and this handoff are being updated for a local follow-up commit. The final SHA is reported in the delivery message.
- **Contract:** proposed v1.0.0, including ADR-0003 qualifier policy and ADR-0004 relevance/evidence policy. No ratification or schema change by Codex.
- **Next dependency:** Alp/Luc adjudicate Cobalt t03/R4 and, if accepted, version any annotation correction under the recorded incident process. No data/spec/code fix was made.
- **Push:** none.

## Current result

| Finding | Final verification |
| --- | --- |
| F1 | **Partially resolved.** All original billing/deployment bundles were narrowed. One residual required group: `heldout_cobalt_001_t03 / R4`, “Cobalt Labs owns Northside from 2026-05-01”. Both scope predicates query Imaging (E002); Labs (E003) is never reachable from that anchor. R3 already gives Imaging's ownership end date. Move the extra owner identity to optional if adjudicated; do not alter answers/difficulty. |
| F2 | **Resolved.** Ridgeway t03's oracle evidence now includes `oracle:rel_d003_supersedes_d002` and the ownership chain. No inspected set omits eligible record facts or stored rule-read ownership/reseller/replacement edge categories. |
| F3 | **Resolved.** Harbor h01 and h08 now explicitly state who signs/is billed and where the product is used. Packet and visible record text agree. |
| F4 | **Resolved.** Ridgeway now says “A signed document's creation date is its signed_date.” in all three objectives. The unsigned draft is no longer covered by that convention. |

No remaining model-facing wording issue was found in the targeted Harbor/Ridgeway text. Some private group labels still mention old counterpart facts despite their narrowed assertion lists; the ADR suffix explicitly explains this. The report gives examples and lists the 17 groups carrying that suffix; not every label needs revision.

The follow-up did **not re-solve any task**. It compared key versions, read rule/annotation dependencies and factual ownership edges, checked the changed wording, and verified the blind artifacts were unchanged. No reference solver, grader, model/API run or pytest suite was invoked.

## Blind provenance and previous review

| Event | SHA |
| --- | --- |
| Original fetched base from origin/alp/data-03 | `218da2a0a3fd57754bf1826eca93a9acf32c6e46` |
| Batch 1: 24 answers committed before private/oracle reads | `b8eaf358836fdbaf531cae815780c74a59014e40` |
| First user-authorised data-03b merge | `cac9cfedf4a68b0ec7e2ea85b6308d612baa7a87`, source `a34f7392496eaec36f53dd2b00a5c2e5106b2346` |
| Batch 2: nine answers committed before new-world private/oracle reads | `82f57f6129ab7501d637add983e1a81b315e360c` |
| Original full review report/handoff commit | `25ee50539033cafd49b64aa82f5e70e827f0804f` |

Original agreement: **33/33 canonical sets and 33/33 totals**, with **zero answer disagreements** (24 + 9). All 36 stored sets/totals, including Atlas's three fixture tasks, are unchanged in the final source relative to the original report snapshot. This is a version comparison, not another blind solve or model result.

Prior Kestrel/Ridgeway design-brief exposure is disclosed in the blind artifact. No specs were read or authored for the canceled authoring ticket. Codex review is not external practitioner validation.

## Authored paths and scope

Only these four paths were authored for REVIEW-01:

- `review/codex_blind_solve.md`
- `review/codex_blind_solve_batch2.md`
- `review/codex_review.md`
- `handoffs/REVIEW-01.md`

This final check edits only the last two. Both blind files remain byte-identical to their pre-key commits. The user-requested merges inherited upstream data/spec/code changes; Codex made no manual edits to those paths. No source packet, manifest, key, code, schema, decision record or dataset documentation was edited by Codex.

## Artifacts and hashes

| Artifact | SHA-256 |
| --- | --- |
| `review/codex_blind_solve.md` | `14e7e0a264b78b9e9ca0ced153a0c5bc3089e2a710c6f81268faa273d4adf089` |
| `review/codex_blind_solve_batch2.md` | `6b7b91544a94fe049908e797fc2514703102ab6cfb1c3d27c721a808ba173f19` |
| `review/codex_review.md` | `908d048d5cfee1411e7a2f6e16cee37cdc29a7e98434604d2a88bd80487d57ca` |

Packet hashes are preserved in the two blind files. The report's latest verification supersedes its preserved historical findings.

## Commands and actual verification

Latest repository action: `git merge alp/data-03b`, explicitly requested by the user. It merged without conflicts.

Read-only standard-library checks inspected all 36 current keys, their required alternatives and rule specs, plus factual oracle edges. They did not calculate task selections or call the solver. Actual output:

```text
COUNTS {"keys": 36, "groups": 115, "assertion_instances": 144, "narrowed_groups": 17}
UNTESTED_RELATION_TYPE_FLAGS []
OUTSIDE_ANCHOR_REQUIRED_OWNERSHIP [{"task": "heldout_cobalt_001_t03", "group": "R4", "assertion": {"relation_type": "owns", "source_id": "E003", "target_id": "E004", "valid_from": "2026-05-01", "valid_to": null}, "anchors": ["E002"], "possible_descendants_ignoring_dates": ["E002", "E004", "E005", "E006"], "description": "Cobalt Labs owns Northside from 2026-05-01"}]
MISSING_RULE_EDGE_CATEGORY_FACTS []
Answer sets/totals unchanged for all 36 keys; no tasks re-solved
```

The anchor check over-approximated reachability by ignoring validity dates. Even then E003 was not reachable from E002; no selected records or amounts were derived. This check catches a dependency issue not covered by a relation-type/target-role check alone.

Targeted text checks verified both Harbor buyer/deployment sentences, all three signed-only Ridgeway date sentences and packet parity. Byte comparison to the two pre-key commits confirmed both blind files unchanged.

Earlier checks (recorded in commit 25ee505) covered 11 worlds, 316 visible records, 33 public tasks and 11 oracles. They found no explicit answer-set/total leakage, raw canonical tokens, dangling evidence IDs or packet/source mismatch. The original replay comparison yielded 33/33 matches. That replay was **not rerun** for this follow-up.

Final document checks verify hashes, links, Markdown whitespace/fences and explicit staged paths; `git diff --cached --check` must pass before the local commit.

## Sources and limits

Latest reads: AGENTS.md, docs/CONTRACT.md, ADR-0003/0004, changed keys (plus the unchanged companion keys for a complete annotation pass), oracle factual ownership/evidence IDs, Harbor CRM and packet text, Ridgeway task and packet wording, and scoped Git diffs. No external web source was used.

No runtime grader/runner, active search or paid evaluation was tested. The original blind review and this annotation check do not replace practitioner/human validation or joint approval. All further edits remain with the data/scoring owners.
