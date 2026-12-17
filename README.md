# RevenueScope

**Which records belong to "the same customer" depends on the business question.** RevenueScope is a benchmark that
tests whether AI agents select the *exact* financial records an objective requires, not just a plausible total,
when one messy company world (CRM, Slack and finance exports) is asked three contrasting questions.

- **33 scored tasks in 11 fictional worlds** (3 pilot + 8 held-out) plus a dev fixture, in three families: commercial (who signs vs who deploys, resellers), temporal (acquisitions, divestitures, boundary dates) and contracts (replacement vs incremental amendments).
- **Three conditions:** A search tools, B all records, C a facts-only relationship oracle (no answers).
- **Headline result:** DeepSeek V4.1 Flash picks the exact record set on **12/24** held-out tasks with raw records and **11/24** when handed every true fact (temporal tasks: 3/9 and 1/9). See [the report](docs/REPORT.md#6-model-results).
- **Exact-scope grading:** on our data, 27 of 33 tasks contain a *wrong* record set with exactly the correct total, so totals-only grading would pass it.
- **Answer keys you can check:** a deterministic solver reproduces every hand-written key; one blind agent review matched all 33 and a second matched the 18 it checked, before any model run (no human verification yet; see the report). The dataset is pinned and versioned (tag `dataset-candidate-v0.1.1`).

## Status and limitations
- **Primary repository.** This repository, [AlpKincak/revenuescope](https://github.com/AlpKincak/revenuescope), is where RevenueScope is developed. The Cornell GitHub Enterprise repository where the project started is kept as a historical archive and secondary remote.
- **Hackathon release.** Tag [`v0.1-hackathon`](https://github.com/AlpKincak/revenuescope/tree/v0.1-hackathon) (commit `873c21f`) is the submission to the Cornell Frontier AI Evals hackathon on 2026-12-05, unchanged. See [docs/RELEASES.md](docs/RELEASES.md).
- **Dataset v0.2 (frozen 2026-12-17; no model run yet).** 84 tasks in 28 fictional worlds of up to about 1,160 records: 12 public development tasks, plus 12 calibration and 60 evaluation tasks kept confidential under a published commitment ([datasets/v0.2/COMMITMENT.md](datasets/v0.2/COMMITMENT.md)). The confidential worlds were authored with Claude: automatically validated, AI-authored; human expert review pending. See the [dataset card](docs/DATASET.md) and [ADR-0007](decisions/ADR-0007.md). The statement below about public keys applies to v0.1.1.
- **The answer keys are public.** Every task, including the held-out split, ships with its answer key so that stored results can be re-graded. Treat this benchmark as a public test set, not a permanently private held-out set: models trained after its release may have seen it.
- **Limitations:**
  - one fully matched model (DeepSeek V4.1 Flash, conditions B and C); other models ran condition B only or under different settings;
  - condition A (search tools) is implemented and verified offline ([guide](docs/CONDITION_A.md),
    [ADR-0006](decisions/ADR-0006.md)) but has **never been run with a model**. On this small dataset it measures evidence
    assembly through tools and application of the objective, **not** large-scale or sparse information retrieval;
  - 33 synthetic tasks with one run per cell;
  - no human or revenue-practitioner validation of the tasks yet.

  See [the report](docs/REPORT.md).
- **License.** None yet. Licensing is pending agreement from all contributors, so no license file is included.

**Read next:** [Report and results](docs/REPORT.md) · [Condition A](docs/CONDITION_A.md) · [Dataset card](docs/DATASET.md) · [Contract](docs/CONTRACT.md) · [Decisions (ADRs)](docs/DECISIONS.md) · [Related work](docs/RELATED_WORK.md) · [Demo script](docs/DEMO_SCRIPT.md)

## Rerun our results with one command
```bash
bash scripts/reproduce.sh
```
No credentials, no model calls, about 10 seconds plus dependency install. This is **deterministic reproduction of
the stored outputs, not fresh inference**. It validates every world (the reference solver must equal each hand-written
key) and runs the full test suite. It checks every stored artifact against [`results/registry.json`](results/registry.json):
hashes, identifiers, settings, categories and documented redactions. It re-grades every stored batch with the frozen
grader and requires scores **byte-identical** to the stored ones. Result tables and charts are regenerated in
`reproduce-output/` for headline, pilot and supplementary batches only. Incomplete runs are shown as run status;
diagnostic, smoke and calibration runs are graded for compatibility but never tabulated. Any mismatch makes it exit
non-zero. See [results/README.md](results/README.md) for every batch and its category.

## Quickstart, step by step (no credentials needed)
```bash
uv sync --locked
REVENUESCOPE_DATA_ROOT=$PWD REVENUESCOPE_EXPORT_ROOT=$PWD uv run --locked python -m pytest -q   # data + grader + runner + integration tests (none should be skipped)
python3 -m revenuescope.data.validate                             # validate every world
python3 -m revenuescope.data.equal_dollar                         # equal-total wrong scopes (27/33)
uv run --locked python -m revenuescope.runner --mock > /tmp/mock.jsonl
uv run --locked python -m revenuescope.grading --runs /tmp/mock.jsonl --environment fixtures/atlas --output /tmp/scores.jsonl
python3 -m revenuescope.data.audit_runs /tmp/mock.jsonl           # business-level failure traces
```

## Layout and ownership
| Path | What | Owner |
|---|---|---|
| `authoring/specs/`, `revenuescope/data/`, `revenuescope/solver/`, `data/`, `fixtures/atlas/` | worlds, keys, validator, reference solver, audit/report tools | Alp |
| `revenuescope/runner/`, Valkyrie/Modal packaging | conditions A/B/C, model runs, raw rows | Layla |
| `revenuescope/grading/`, `revenuescope/analysis/` | independent grader and analysis (frozen at 6937432) | Luc (operated by Alp's Codex agent after Luc left) |

Model-facing code reads only `<env>/visible/` and `<env>/oracle/`; never `<env>/private/` (answer keys). See `AGENTS.md`.

## Runner mock fixtures (Layla)
The local runner bootstrap emits draft Atlas JSONL records for a correct selection, an equal-total wrong selection,
malformed output, and a simulated provider error. These fixtures are for transport and grader integration.
Use `--case` to select one mock response and `--batch-id` to label the batch.
The draft raw-run schema lives in `revenuescope/runner/raw-run.schema.json`. Mock execution requires no service credentials.

Preview the B/C pilot matrix with the example configuration:

```bash
uv run --locked python -m revenuescope.runner \
  --config configs/pilot.example.json --split pilot --conditions B,C --dry-run
```

The preview validates the plan and prints the selected IDs, run count, limits,
and proposed output path. The example uses placeholder IDs and a zero budget.
Dry-run mode neither calls a provider nor creates the output file.

With Alp's data package and Atlas fixture in the checkout, run a resumable
offline B/C batch:

```bash
uv run --locked python -m revenuescope.runner --mock-batch \
  --dataset-root . --config configs/atlas.smoke.json --split dev \
  --conditions B,C --batch-id atlas-smoke
```

This writes six mock raw rows at the config's artifact path and records the
input fingerprint in a separate batch manifest. Repeating the command resumes
the same batch. The empty submissions exercise transport and are not scores.

## Live model runs

Live runs need Valkyrie access, a model endpoint and credentials, none of which are in this repository. They are
**not** needed to check any result: use `bash scripts/reproduce.sh`.

- `python -m revenuescope.runner.managed_bundle` builds a local Valkyrie bundle for the B/C conditions (calibration,
  pilot or held-out). It calls an OpenAI-compatible endpoint given by `--base-url` or `REVENUESCOPE_PROVIDER_BASE_URL`;
  no endpoint is built in. In Valkyrie the model key comes from the secret `modal-model-key`, injected as `OPENAI_API_KEY`.
- `python -m revenuescope.runner.gateway_bundle` is the opt-in Vercel AI Gateway variant. It uses the secret
  `vercel-ai-gateway-key` and was used for GPT-5 mini.
- Every real run is recorded in a handoff: [PILOT-APPROVAL](handoffs/PILOT-APPROVAL.md),
  [RUN-04-HELDOUT](handoffs/RUN-04-HELDOUT.md), [RUN-04-MODEL-COMPARISON](handoffs/RUN-04-MODEL-COMPARISON.md) and
  [RUN-04-VERCEL-GATEWAY](handoffs/RUN-04-VERCEL-GATEWAY.md). Its outputs are under [results/](results/README.md).
- To inspect a Valkyrie run: `valk run show RUN_ID`, `valk run errors RUN_ID`,
  `valk run download RUN_ID --output ./run-output/RUN_ID`.

**Hackathon starter (not in this repository).** During the hackathon the team checked its Valkyrie and Modal setup with
a starter kept in a contributor's local checkout and never committed. It comprised:
- a published agent, `my-agent`, based on mini-SWE-agent v2.4.6;
- `run-eval.sh`;
- setup scripts.

Earlier versions of this README described those files, and the pinned upstream mini-SWE-agent source, as included. They
are not, and none of them is in the Git history. The setup check passed on December 5, 2026 (Valkyrie run
`f36a3b26-45b9-4423-a26c-9aa6763a4b91`, a toy addition-fixing task). The RevenueScope runs above use the runner in
`revenuescope/runner/`, not that starter.

Sources: [Valkyrie agent packaging](https://docs.valkyrie.vals.ai/agents/package-an-agent), [dataset publishing](https://docs.valkyrie.vals.ai/benchmarks/datasets), [Modal Model APIs](https://modal.com/docs/guide/model-apis), and [Modal model pricing](https://modal.com/docs/guide/model-api-pricing).
