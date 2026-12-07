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
- **The answer keys are public.** Every task, including the held-out split, ships with its answer key so that stored results can be re-graded. Treat this benchmark as a public test set, not a permanently private held-out set: models trained after its release may have seen it.
- **Limitations:**
  - one fully matched model (DeepSeek V4.1 Flash, conditions B and C); other models ran condition B only or under different settings;
  - condition A (search tools) has never been run;
  - 33 synthetic tasks with one run per cell;
  - no human or revenue-practitioner validation of the tasks yet.

  See [the report](docs/REPORT.md).
- **License.** None yet. Licensing is pending agreement from all contributors, so no license file is included.

**Read next:** [Report and results](docs/REPORT.md) · [Dataset card](docs/DATASET.md) · [Contract](docs/CONTRACT.md) · [Decisions (ADRs)](docs/DECISIONS.md) · [Related work](docs/RELATED_WORK.md) · [Demo script](docs/DEMO_SCRIPT.md)

## Rerun our results with one command
```bash
bash scripts/reproduce.sh
```
No credentials, no model calls, about 10 seconds plus dependency install. It validates every world (the reference
solver must equal each hand-written key), runs the full test suite, re-grades every committed live batch in
`results/<batch>/raw/` with the frozen grader and checks the scores are **byte-identical** to the committed ones, then
regenerates the results tables and charts in `reproduce-output/`. Live model runs: see "Modal + Valkyrie starter" below.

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

## Modal + Valkyrie starter (hackathon setup, not maintained)

Configured during the hackathon for Valkyrie organization `team16`, the team's Modal workspace, and environment `main`.

**Verified December 5, 2026:** Run `f36a3b26-45b9-4423-a26c-9aa6763a4b91` completed 1/1 tasks with a final score of 100%. The agent corrected `return a - b` to `return a + b`; the separate grader passed all five checks. The earlier model billing error has cleared. Results and agent outputs are saved under `run-output/`. This verifies the setup on a toy task; it is not an event benchmark score.

- Published agent: `my-agent`, based on the official registry's mini-SWE-agent v2.4.6 (pinned upstream source is included in `my-agent/mini-swe-agent`).
- Model: `deepseek-ai/DeepSeek-V4.1-Flash`.
- OpenAI-compatible base URL: the hackathon's Modal-hosted endpoint. It is obsolete and is not listed here. Stored batch manifests record it as run metadata, and `revenuescope/runner/managed_bundle.py` still hard-codes it until the runner owner moves it into configuration.
- Sandbox credentials: Valkyrie secret `modal-credentials` (Modal VM runtime).
- Model credentials: Valkyrie secret `modal-model-key`, injected as `OPENAI_API_KEY`.
- Default sandbox provider: Modal.

## Run one task

From this folder in WSL:

```bash
# Run the small setup-check dataset included here:
bash run-eval.sh

# Run one task from your team's actual published dataset:
bash run-eval.sh BENCHMARK/DATASET
```

The script uses concurrency 1 and task range `0:1`. The agent defaults to 60 steps and a $1 estimated model-usage limit per task. Sandbox and build costs are separate; a model call can cross the estimated limit before the agent stops. Pricing is recorded in `my-agent/model-pricing.json` using Modal's published rates at setup time.

For the tiny setup check, use smaller limits:

```bash
bash run-eval.sh setup-check/modal-starter@v1 -k step_limit 12 -k cost_limit 0.25
```

`setup-check/modal-starter` is a toy addition-fixing task with a separate grader. Its score only checks the setup; it does not measure SWE-bench or event performance. The hosted `--benchmark swebench` service was unreachable during setup. Use the actual published dataset name for event work.

## Inspect a run

```bash
valk run show RUN_ID
valk run errors RUN_ID
valk run download RUN_ID --output ./run-output/RUN_ID
```

Compare the agent's patch/trajectory with the grader output before increasing the number of tasks.

## Change the agent

Edit `my-agent/modal-swebench.yaml` for model settings and `my-agent/contract.yaml` for run defaults. Publish updates with:

```bash
valk agent push ./my-agent
```

The bundle contains no API keys. `modal.json` is excluded by `.gitignore` and has mode 600. The local model proxy token is stored outside the project at `~/.config/modal/valkyrie-model-token.json` with mode 600. Never upload either credential file as an agent or dataset.

## Setup helpers

- `.venv/bin/python scripts/setup_modal.py` refreshes the Valkyrie secrets from local Modal credentials and checks a model request. It reuses the dedicated local proxy token.
- `scripts/prepare_agent.py` created the standalone agent from the public registry checkout; it intentionally refuses to overwrite an existing agent.
- `scripts/create_setup_dataset.py` created `setup-tasks`; it intentionally refuses to overwrite it.
- `.venv/bin/python scripts/smoke_modal_agent.py` runs a standalone coding check in a disposable Modal VM and writes results to `run-output/modal-smoke`.

Sources: [Valkyrie agent packaging](https://docs.valkyrie.vals.ai/agents/package-an-agent), [dataset publishing](https://docs.valkyrie.vals.ai/benchmarks/datasets), [Modal Model APIs](https://modal.com/docs/guide/model-apis), and [Modal model pricing](https://modal.com/docs/guide/model-api-pricing).
