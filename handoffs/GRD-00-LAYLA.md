# GRD-00 / GRD-01 — runner compatibility handoff

- Status: REVIEW; owner Luc; agent Codex; reviewers Layla (transport), Alp (metric semantics).
- Branch: `luc/grading`; worktree `/home/riverpoet/personal/hack-luc-grading`.
- Baseline: Layla `59340b321e463d10da3c8ccf008a12a438bc0bdf` (`origin/layla/run-00`). HEAD remains this baseline; all Luc changes are **uncommitted and unpushed**.
- Contract: `1.0.0` DRAFT; local policy `luc-draft-validity-only-v1`; grader `0.1.0-draft`. No shared schema or runner changes.
- Writable/changed paths: `revenuescope/grading/`, `revenuescope/analysis/`, `tests/grading/`, `tests/analysis/`, `fixtures/grading/`, `fixtures/atlas/expected/`, `results/analysis/atlas-compatibility/`, these handoffs.

## Verified compatibility

The grader consumes the runner's original JSONL directly. No raw-row adapter, correctness repair, raw mutation or paid calls.

| Mock row | exact_scope | numerical_correct | strict_success | gross_scope_error_cents |
|---|---|---|---|---|
| correct | true | true | true | 0 |
| equal-total-wrong-scope | false | true | false | 24000000 |
| malformed | false | null | false | null |
| provider-error | null | null | null | null |

The equal-total row has missing D001, extra D003/D004, F1=0, normalized error=0.75 (eligible universe 32000000 cents).
Provider errors are infrastructure missingness; invalid model output is an attempted failure. Exact/strict denominators report this distinction.
Harmless aliases are deduplicated and logged; wrong/double-counted totals fail strict. Unknown/hidden IDs fail; unconstructible prediction sets have null F1 and gross error. Boolean/float money is invalid.

## Reproduce

From Luc's worktree, with Alp's checkout available at the path shown:

```bash
uv run --locked python -m revenuescope.runner --mock > /tmp/atlas-mock-luc-review.jsonl
uv run --locked python -m revenuescope.grading \
  --runs /tmp/atlas-mock-luc-review.jsonl \
  --environment /home/riverpoet/personal/hack-alp-review/fixtures/atlas \
  --scope-only --output /tmp/atlas-scores-luc-review.jsonl
REVENUESCOPE_DATA_ROOT=/home/riverpoet/personal/hack-alp-review \
  uv run --locked python -m pytest -q
```

Actual full test output: **115 passed in 0.97s** (Python 3.12.3). Includes Layla's five original tests and 36 read-only, supplied-trace A/B/C grading cases across 12 hand-solved tasks. These are grading fixtures, not implemented A/C runner or discoverability claims.
Two invocations against the identical stored raw file and Alp fixture produced byte-identical JSONL (`cmp` exit 0).

Artifacts (relative to Luc worktree):
- `results/analysis/atlas-compatibility/raw.jsonl`; SHA256 `a8206b92407276cdddf106a0eb540430beebaa120a699babd073d9ff929c3bf5`.
- `results/analysis/atlas-compatibility/scores-alp.jsonl`; SHA256 `cc3c19ae6b34891a52dad61f6009ec000a7d59456b63faff6692e8bb933f6797`.
- `scores-alp-replay.jsonl`, `independent-review-comparison.json`, `report/` in the same directory. Report explicitly says MOCK, not model evaluation.
- `fixtures/atlas/expected/independent-review.json`: blind hand solutions, recorded before reading Alp's keys.

## RUN-01 contract review / proposed next steps

No missing raw field blocks RUN-00 exact-scope + total consumption. Before B/C/A expand, agree these together:
1. Current raw schema explicitly permits B only, an empty tool trace, and completed/invalid_output/provider_error only. A/C and timeout/budget_exhausted/harness_error require a coordinated schema update, not silent acceptance by the production runner. The grader's broader cases are local draft tests.
2. Supply immutable manifest/config references tying batch to dataset, exact settings, budgets, commit and explicit retry selection. Existing batch/run IDs are sufficient for the mock, not final provenance.
3. Preserve full condition visibility (object/financial/source namespaces) and successful returned source IDs in A traces. Offline grader currently loads these namespaces from Alp's pinned visible/oracle files. B/C supplied context must match that snapshot.
4. Freeze evidence validity-only, alias, missingness and retry/denominator policies. Current choices are proposed; not ratified on anyone's behalf. Repeated run IDs require explicit terminal-attempt selection; raw attempts are never overwritten.
5. Relationship qualifier/inference policy remains under review (see Alp handoff). `--scope-only` marks relationship metrics null/deferred while retaining scope, total, evidence-ID validity and financial scoring.

Next dependent ticket: RUN-01 / BOOT-03 integration; Layla reviews this compatibility result. No PR exists yet because the changes are uncommitted/unpushed. Reviewer findings are recorded here for the eventual PR; no GitHub comments were posted.
