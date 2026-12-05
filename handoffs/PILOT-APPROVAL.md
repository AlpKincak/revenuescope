# Pilot approval packet

Layla's runner-side re-verification for ADR-0002 is complete at
`a34f7392496eaec36f53dd2b00a5c2e5106b2346`. The manifest reports
`fdcf49d26491c9751d7d932b2f27962a6974d6bb18dc9dbfbcbcfc44cb81fa2e`.
All 12 environments passed validation, and the pinned data, runner, and
Luc's grader at `b3d160e` passed 183 tests together. Runner prompts used the
shared visible and oracle loaders.
The checked-out commit and manifest identify the candidate;
the tag was not visible on the configured remote at verification time.

## Proposed first pilot

- Model ID: `deepseek-ai/DeepSeek-V4.1-Flash`, via the team's existing Modal endpoint.
- Temperature: `0`. Schedule seed: `20261205`. Provider sampling seed: unset pending endpoint support.
- Maximum output: `2048` tokens per request. Provider input usage is recorded when returned.
- Transport timeout: `60` seconds. Automatic retries: `0`.
- B/C tool calls: `0`. Proposed A cap: `12` calls per task, including submission; A is outside this approval.
- Start with `pilot_helix_001_t02` in B and C. Those two logical requests are part of the
  nine-task pilot, for **18 requests maximum** with one model and no repeats or retries.
- Approved spend cap: **US$1 total**, including one deliberate repeat per failed
  scope cell. The guard reserves 18 initial cells, up to 18 scope repetitions,
  and a two-request replacement smoke pair. With whole-cent accounting the
  verified per-request ceiling must be at most **$0.02**, including the
  8,192-output-token fallback. Any manual infrastructure reruns must fit in
  the remaining cap.

Preview only:

```bash
uv run --locked python -m revenuescope.runner --config configs/pilot.proposed.json \
  --split pilot --conditions B,C --dry-run
```

An opt-in `--live-smoke` command starts with just the two Helix requests. It
requires explicit approval, a committed runner checkout, the pinned dataset
checkout, credentials, and a confirmed per-request cost ceiling that fits
the full pilot cap. It records a reservation before sending each request
and will not reissue a request with an unresolved reservation. After both
live smoke rows have been graded, the same command with
`--continue-with-scores <smoke-scores.jsonl>` validates the two score identities,
reuses the existing attempts, and runs the other 16 cells under the same
manifest and cost ceiling. This path has been exercised only with a simulated
provider; no live runs have been started.

The smoke artifact exposes provider finish reason and latency. The launcher
blocks continuation on truncation, timeout, or any finish reason other than
`stop`. If truncated, use 8,192 output tokens for all runs; if timed out,
raise the timeout for all runs and recalibrate the smoke before examining
pilot scores. Keep the calibration rows separately. Model and endpoint,
prompt template hashes, and the exact ADR-0003 date instruction are recorded
in the batch manifest.

## Grader coordination

Luc reports direct RUN-00 ingestion and byte-identical replay of all four cases.
The combined checkout also verifies that the grader reads the B/C raw Atlas
JSONL directly, scores both records and amounts correctly, uses A's retrieval
trace, and treats A tool-budget exhaustion as a failed model attempt.
The formal qualifier policy still needs agreement. The runner prompt uses
ADR-0003's proposed reporting-date wording, and these checks use scope-only
grading. Confirm the shared definitions before final runs:

- A/B/C condition values, A's returned record IDs and result digests, and empty tool traces for B/C.
- Provider transport timeouts are emitted as `provider_error` with the timeout
  detail, so Luc's grader counts them as infrastructure missingness. A's
  tool-budget exhaustion remains a model failure. A manual infrastructure
  rerun uses the same logical ID and `attempt_index: 1`. A deliberate repeat
  for a valid wrong-scope result uses a new `repeat_index: 1`. No malformed
  answer is eligible for either.
- Stable run ID, attempt index, configuration/dataset hashes and retry allowance in the manifest.
- Scope and amount for this pilot. Relationship metrics remain deferred until qualifier policy is approved.
