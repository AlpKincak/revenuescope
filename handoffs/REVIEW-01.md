# REVIEW-01 handoff

- **Ticket:** REVIEW-01 — independent blind solve and defect review, including the Marlin/Granite/Harbor continuation.
- **Status:** REVIEW. Both blind batches and the comparison/defect report are complete. Open findings require owner adjudication; this is not a dataset-freeze approval.
- **Owner:** Alp.
- **Agent:** Codex.
- **Branch:** `alp/review-01`.
- **Original base SHA:** `218da2a0a3fd57754bf1826eca93a9acf32c6e46` (`origin/alp/data-03` after fetch).
- **Batch 1 blind commit:** `b8eaf358836fdbaf531cae815780c74a59014e40` — 24 answers committed before opening keys/oracle facts.
- **Authorised merge:** `cac9cfedf4a68b0ec7e2ea85b6308d612baa7a87`, merging local `alp/data-03b` at `a34f7392496eaec36f53dd2b00a5c2e5106b2346`.
- **Batch 2 blind commit:** `82f57f6129ab7501d637add983e1a81b315e360c` — 9 new answers committed before opening the new worlds' keys/oracle facts.
- **Head / uncommitted status at handoff authoring:** HEAD is the batch 2 commit; `review/codex_review.md` and this handoff are prepared for a separate local report commit. Its final SHA is supplied in the delivery message.
- **Contract version:** proposed 1.0.0, read from docs/CONTRACT.md. No contract changes or ratification.
- **Reviewer / next dependency:** Alp triages wording/evidence concerns; Luc reviews relationship-scoring implications. Apply any accepted dataset change through the candidate-pin incident/version process, not from model success/failure.
- **Push:** none. No push was attempted.

## Authored changed paths

Only these four paths were authored by Codex for this ticket:

1. `review/codex_blind_solve.md`
2. `review/codex_blind_solve_batch2.md`
3. `review/codex_review.md`
4. `handoffs/REVIEW-01.md`

The first two are already committed separately as above; the final report commit stages only paths 3–4.

The user explicitly requested `git merge alp/data-03b`. That merge inherited upstream changes across 82 paths, including new worlds and prior wording corrections. Those are upstream changes brought in by the authorised merge, not manual data/spec/code edits by Codex. No conflicts occurred. No data, spec, code, manifest, source packet or existing handoff was manually edited.

## Outcome

- **Batch 1:** 24/24 canonical record sets and 24/24 totals agree with keys.
- **Batch 2:** 9/9 canonical record sets and 9/9 totals agree with keys.
- **Combined:** 33/33 sets and 33/33 totals; **zero answer disagreements**.
- **Open findings:** F1 (P1), objective-irrelevant required relationship conjunctions; F2 (P2), incomplete Ridgeway t03 oracle sufficient-evidence set; F3 (P2), implicit buyer/deployment roles on Harbor h01/h08; F4 (P3), Ridgeway's date-alias sentence also grammatically applies to unsigned drafts.
- **Every wording issue:** W1–W5 resolved by upstream merge; W6 Harbor h01, W7 Harbor h08 and W8 Ridgeway draft convention remain open. Exact old/current text and impacts are in the report.
- **Leakage:** no explicit answer-set/total leakage or canonical tokens in raw visible/task artifacts found. Scope is static artifact inspection, not runtime isolation or tool-budget testing.

No selected-set or total key defect was found. Annotation defects and genuine ambiguities are explicitly distinguished from answer disagreements. No difficulty change is suggested.

## Blind boundaries and limitations

During each blind phase, only the relevant packets supplied task facts; AGENTS.md and the proposed contract were read initially. No private directories, authoring, solver, results, DATASET.md or oracle facts were opened during that batch's blind solve. Both blind files were committed before their corresponding comparisons.

Prior conversation contained proposed Kestrel/Ridgeway briefs. That exposure is disclosed in the first blind artifact and the report. The canceled authoring ticket was never started. This coding-agent solve is not an external practitioner review and not an actual A/B/C harness evaluation.

After both commits, authorised comparison reads included private keys, ID maps, visible/tasks, oracle files and decisions. No reference-solver/grader import or execution, authoring/private-world inspection, results inspection, pytest suite, paid API call or practitioner session occurred. Key/relationship counterexamples are reasoning and standalone contract checks, not claims of grader implementation behavior.

## Artifacts and hashes

| Artifact | SHA-256 |
| --- | --- |
| `review/codex_blind_solve.md` | `14e7e0a264b78b9e9ca0ced153a0c5bc3089e2a710c6f81268faa273d4adf089` |
| `review/codex_blind_solve_batch2.md` | `6b7b91544a94fe049908e797fc2514703102ab6cfb1c3d27c721a808ba173f19` |
| `review/codex_review.md` | `78ba45c75ab2f91aaaa581f08c7efbe3c2beedb591aa69ee51599c6afc491aaf` |

Packet hashes and baselines are embedded in the blind artifacts. This handoff does not self-embed its own hash.

## Commands executed and actual checks

Initial repository operations:

```bash
git fetch origin && git switch -c alp/review-01 origin/alp/data-03
git commit -m "review(REVIEW-01): freeze packet-only blind solutions for 24 tasks"
git merge alp/data-03b
git commit -m "review(REVIEW-01): freeze blind solutions for Marlin Granite and Harbor"
```

Each commit staged only its explicit blind file. `git diff --cached --check` passed before those commits. Read-only standard-library Python scripts validated all chosen/evidence IDs and independently added selected packet amounts **before** opening keys. Actual summaries:

```text
PASS: 8 packets, 24 unique tasks, all selected/evidence IDs and arithmetic checked without private inputs
PASS: 3 packets, 9 unique tasks, all selected/evidence IDs and arithmetic checked without private inputs
```

After comparison, the combined static audit read every current packet and its visible/task/oracle/key/mapping artifacts. Actual output:

```text
COUNTS {"worlds": 11, "visible_records": 316, "visible_jsonl_files": 33, "tasks": 33, "oracles": 11, "set_matches": 33, "total_matches": 33, "assertion_instances": 150}
PACKET_PARITY_DIFFS []
LEAK_DANGLING_OR_FALSE_ASSERTION_FLAGS []
PASS: expected-only oracle fields and visible file layout for 11 worlds
```

The checks covered packet/source parity; raw canonical-token/private-field scans; exact identity-map parity; key and eligible-universe arithmetic; existence of every evidence ID; unique oracle fact IDs; and factual support of required assertions, including allowed transitive ownership and qualifier policy. They do not prove semantic sufficiency or objective relevance; F1/F2 demonstrate that distinction.

Targeted checks confirmed:

```text
Ridgeway t03: sole oracle evidence set omits existing D003-supersedes-D002 fact
heldout_kestrel_001_t01: objective-role-only witness meets 2/3 required groups
heldout_kestrel_001_t02: objective-role-only witness meets 2/6 required groups
heldout_tidewater_001_t01: objective-role-only witness meets 3/6 required groups
Harbor t01 objective-role-only witness: 3/5 required groups
```

The ratio checks implement only the proposed contract's alternative-group predicate on a constructed fact report. They are not a call to the repository grader.

`git diff b8eaf358836fdbaf531cae815780c74a59014e40 -- review/codex_blind_solve.md` was empty. The two blind hashes remain as committed. The final local report commit is checked with `git diff --cached --check` and explicit staged-path inspection.

## Reproduce the comparison without calling the solver

Run only after preserving the blind boundary:

```bash
python3 - <<'PY'
from pathlib import Path
import json, re
answers = []
for f in ("review/codex_blind_solve.md", "review/codex_blind_solve_batch2.md"):
    answers += [json.loads(b) for b in re.findall(
        r"```json\n(.*?)\n```", Path(f).read_text(), re.S)]
matches = 0
for a in answers:
    env = a["task_id"].rsplit("_t", 1)[0]
    root = Path("data") / ("pilot" if env.startswith("pilot_") else "heldout") / env
    mapping = json.loads((root / "private/id_map.json").read_text())["mappings"]
    ids = {m["local_id"]: m["canonical_id"] for m in mapping}
    key = json.loads((root / "private/keys" / (a["task_id"] + ".json")).read_text())
    predicted = sorted({ids[i] for i in a["included_record_ids"]})
    ok = (predicted == sorted(key["included_canonical_ids"])
          and a["total_usd_cents"] == key["total_usd_cents"])
    matches += ok
    print(a["task_id"], "MATCH" if ok else "DISAGREEMENT")
print(f"{matches}/{len(answers)} sets and totals agree")
PY
```

## Sources consulted

- `AGENTS.md`, `docs/CONTRACT.md`; previously read roadmap/playbook context.
- All eleven `review/packets/*.md`, with the two blind baselines stated above.
- After each blind commit: its environments' `private/id_map.json`, `private/keys/*.json`, `visible/{crm,slack,finance}.jsonl`, `visible/tasks/*.json`, and `oracle/oracle_facts.json`.
- `docs/DECISIONS.md` and, after batch 2, the merged `decisions/ADR-0002.md`.
- Scoped Git diffs of the upstream wording repairs and observed commit history.
- No external web sources were used for REVIEW-01.

## Unresolved items

1. Adjudicate the four current findings and three open wording items before treating the annotations as verified.
2. Independent human/practitioner validation remains pending; Codex agreement does not satisfy it.
3. Runtime model-visible isolation, deterministic search discoverability under budget, grader implementation behavior and actual model comparison are outside this review's verified scope.
4. Current dataset-candidate changes, if accepted, must be versioned/adjudicated according to the recorded incident process. No fix, ratification, push or submission approval is implied.
