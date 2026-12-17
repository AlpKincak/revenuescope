# RUN-04 held-out handoff

The 48-cell held-out run completed in Valkyrie org `team16` on 2026-12-05.
Run ID `544bb746-4924-47da-b3b5-0ea7a3b83aae`. It used the published dataset
`revenuescope/adr0005-heldout-v2-bc-6013b4d@1` and agent
`revenuescope-adr0005-heldout-v2`.

The dataset source is `dataset-candidate-v0.1.1` at `6013b4d`. The hosted
bundle records runner commit `fc6d050` and prompt v2. There were 24 B and
24 C rows, with one attempt per cell, zero retries, and no A runs. The
model was `deepseek-ai/DeepSeek-V4.1-Flash`. Marlin t01 B reached the output
limit and is retained as `invalid_output` with finish reason `length`.
Actual Modal spend and the endpoint's idle minimum were unverified.

## Hosted rerun

Use the following command from the `team16` organization with an account
authorized to run the benchmark. This starts 48 inference calls.

```sh
valk run start \
  --benchmark revenuescope \
  --dataset revenuescope/adr0005-heldout-v2-bc-6013b4d@1 \
  --agent revenuescope-adr0005-heldout-v2 \
  --model deepseek-ai/DeepSeek-V4.1-Flash \
  --provider modal --concurrency 3 --count 1
```

The hosted run verifies execution and exports raw artifacts. Its transport
score is a placeholder. Use the original run manifest and raw JSONL with
the frozen offline grader for the benchmark scores.

## Offline replay

The original files were sent to Alp for grading. Their SHA-256 digests are:

| File | SHA-256 |
| --- | --- |
| `raw.jsonl` | `5e5c1581f0d76856268eb33f63cccd4322694d923ffcc900fff75156aa10eeaa` |
| `manifest.json` | `8ef3bb103c1ffcce1deeddac3d0f3da177948a311cbe06c3482d9b46c89335b1` |

The held-out adapter is on `layla/run-01`. The grader on `integ/submission`
matches `6937432`. Run each step from a checkout that contains its module
and set `PINNED_DATA` to an absolute path to the dataset v0.1.1 checkout.
Set `RAW` and `MANIFEST` to absolute paths to the original files.

```bash
REPLAY=$(mktemp -d)
uv run --locked python -m revenuescope.runner.adr0005_grader_input \
  --raw "$RAW" --manifest "$MANIFEST" --output "$REPLAY/adapted"

env_args=()
for world in "$PINNED_DATA"/data/heldout/heldout_*; do
  env_args+=(--environment "$world")
done
uv run --locked python -m revenuescope.grading \
  --runs "$REPLAY/adapted/grader-input.jsonl" "${env_args[@]}" \
  --output "$REPLAY/scores.jsonl"
```

Two offline passes with the pinned dataset and frozen grader produced
byte-identical scores for all 48 rows. The local replay scored exact scope
on 12/24 B cells and 11/24 C cells. These counts use the full planned
denominators.
