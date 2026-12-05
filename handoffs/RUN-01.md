# RUN-01 offline condition builders

Owner: Layla. Reviewer: Alp. Status: in progress.
Branch: `layla/run-01`, based on RUN-00 commit `59340b3`.
The raw run schema is still draft `1.0.0`.

Both builders take the same `PublicTask`. B accepts public CRM, Slack, and
finance records from the renderer, ordered by application then record ID.
C retains Alp's completeness note, relationship vocabulary, and observable
oracle source IDs. The runner calls Alp's `load_public_tasks`, `load_visible`,
and `load_oracle_facts` after checking their input paths remain within
`visible/` or `oracle/`.

The paired test confirms both conditions reach the provider and emit the same
raw row shape with different condition IDs. The RUN-00 CLI still emits the
original B mock rows for Luc's compatibility check. The pilot dry-run CLI
validates the selected split, conditions, task and model IDs, and run limits.
The example previews 12 planned runs with a zero budget. It does not call a
provider or create an output file.

Offline work that can proceed before the fixture and grader land is included
in this local checkout for review:

- RUN-02 has an isolated in-memory search session and a mock A run. It tests
  deterministic ranking and paging, app and ID boundaries, schema-only
  submission, the tool-call cap, and trace capture. The retrieval audit can
  replay a supplied search route against evidence-only ID sets.
- RUN-03 has seeded run ordering, a draft manifest, and immutable attempt
  writes. The sequential batch mock tests bounded retries and resume without
  re-executing settled runs. The offline CLI writes mock B/C rows and a
  manifest. The chat-completions adapter is tested with simulated responses;
  the live CLI, cost controls, and actual provider smoke remain pending.

Combined checks used Alp's `alp/data-03b` commit `e773e96`.
Set `REVENUESCOPE_EXPORT_ROOT` to the directory containing the exports and run
`uv run --locked --python 3.11 --isolated python -m pytest -q` (66 passed with
both data and runner suites). The export smoke ran A on three Atlas tasks and
B/C on all 36 tasks (75 mock attempts total). The separate offline CLI smoke
verified six Atlas B/C rows and byte-identical replay. Mock submissions exercise
transport; these checks do not measure scope accuracy.

An exhaustive public-corpus diagnostic retrieved every visible record in
each of the 12 environments in 3–5 search calls using queries constructed from
public record titles. This checks retrieval plumbing only. A realistic
task-level evidence-route check, Luc's direct grader ingestion, and the
approved live-run configuration and budget remain pending.

To generate the two-row grader handoff after Alp's loaders land in the
checkout, run:

```bash
uv run --locked python -m revenuescope.runner --mock-batch \
  --dataset-root . --config configs/atlas.grader-smoke.json --split dev \
  --conditions B,C --batch-id atlas-grader-smoke
```

The artifact is `results/local/atlas/grader-smoke.jsonl`. Both mock rows select
the same underlying deal and report 12000000 cents. B uses `crm:opp_001`.
C uses `D001` and cites `oracle:rec_d001`. The mock asserts no relationships,
so it checks transport, ID normalization, and exact scope and amount only.
