# Offline grading (draft, review pending)

From the repository root:

```bash
uv run --locked python -m revenuescope.runner --mock > /tmp/atlas-mock.jsonl
uv run --locked python -m revenuescope.grading \
  --runs /tmp/atlas-mock.jsonl --context fixtures/grading/atlas-draft.json \
  --output /tmp/atlas-scores.jsonl
```

To consume Alp's actual files directly, replace `--context` with `--environment /path/to/fixtures/atlas` (repeat for other worlds) and add **`--scope-only`** until CONTRACT §7.10 is ratified. This defers relationship metrics; scope, strict validity-only success, total, F1, evidence-ID validity/coverage and financial error still run. Grading reads private keys only offline and never imports the solver or modifies raw outputs.

`grade(run,key,id_map,graph,condition_visibility)` returns deterministic scores. The development context bundle is a grader-local test fixture, not a competing model or dataset schema. `load_environment()` reads actual `private/{world,id_map,keys/*}.json`, visible source files and oracle facts. The supplied B/C context must match the pinned snapshot.

The frozen-for-development local policy is described in `scorer.POLICY`; it is **not** shared contract ratification. Source IDs, financial IDs and relationship endpoint IDs have different allowlists. Hidden canonical IDs in A/B are rejected. Invalid financial IDs leave F1/gross error null; malformed/model-limit failures count as attempted failures; provider/harness errors remain infrastructure missingness. Precision(empty prediction)=1, recall(empty truth)=1, F1(both empty)=1. Harmless duplicate aliases are logged; overcounted totals fail strict. No positive semantic-support claim is inferred from citation existence.

Multiple attempts for a logical run require a predeclared `--selection path.json` mapping every run ID to the selected attempt index. No automatic best/latest attempt selection. Outputs are created exclusively; rerun with a new output path. `score_hash` is deterministic and contains no generated timestamp; raw provenance is retained in `input_hash`.

```bash
uv run --locked python -m pytest -q
REVENUESCOPE_DATA_ROOT=/path/to/alp/checkout uv run --locked python -m pytest -q
uv run --locked python -m revenuescope.analysis \
  --scores /tmp/atlas-scores.jsonl --output-dir /tmp/atlas-analysis \
  --label 'MOCK Atlas compatibility; not model evaluation'
```

Analysis produces environment macro means, counts/null denominators, transition rows, CSV and concrete failed predictions. Default ordered pairs are T01→T02, T01→T03, T02→T03. Models, conditions, batches and repeat indices never cross-pair. Invalid attempted pairs fail transition correctness; infrastructure/partial pairs are null. An optional analysis-only `--manifest` has `batch_id` and explicit `planned_cells` (`model_id`, `condition`, `task_id`, `repeat_index`); this reports unrecorded cells without inventing repetitions. It does not replace Layla's run manifest. Optional `--plots` requires matplotlib installed in the analysis environment. No actual model findings are claimed by mock artifacts.

Review handoffs: `handoffs/GRD-00-LAYLA.md` and `handoffs/GRD-DATA-REVIEW-ALP.md`. Changes are uncommitted/unpushed on `luc/grading`, based on Layla RUN-00; Alp data was reviewed in a separate pinned read-only checkout. Shared schema ratification, final model batches and final ANA-01 results remain pending.
