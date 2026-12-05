# Pilot approval packet

Layla's runner-side re-verification for ADR-0002 is complete at the published
`dataset-candidate-v0.1.0` tag, commit
`d9da2a6ddf5a37134be490134a01e53abffeeab9`, with dataset hash
`67a1f217992784ec91561b7f8af1ac206c35fbf92604226ae498849f8eec0283`.
This supersedes the earlier `a34f739` candidate. All 12 environments passed
validation. The tagged data, runner `9306c34`, and Luc's grader `6937432`
passed 196 tests together. Helix t02's visible task, records, and oracle inputs
are unchanged between the two dataset pins.

- [x] ADR-0002, Layla: loaders re-verified at `d9da2a6` with ADR-0003 prompt alignment.

## Layla sign-off on ADR-0003

Approved from the runner side on 2026-12-05. The shared A/B/C prompt tells
models to leave `valid_from` and `valid_to` null to assert that the relationship
holds on the reporting date and to give dates only for specific ownership
start or end dates. The prompt test checks this instruction in all three
conditions. Luc's grader tests cover the reporting-date and direct-versus-
transitive semantics on the pinned dataset.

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
manifest and cost ceiling. The direct continuation path has been exercised
only with a simulated provider. The live smoke used the managed route below.

The smoke artifact exposes provider finish reason and latency. The launcher
blocks continuation on truncation, timeout, or any finish reason other than
`stop`. If truncated, use 8,192 output tokens for all runs; if timed out,
raise the timeout for all runs and recalibrate the smoke before examining
pilot scores. Keep the calibration rows separately. Model and endpoint,
prompt template hashes, and the exact ADR-0003 date instruction are recorded
in the batch manifest.

## Managed Valkyrie route

`revenuescope.runner.managed_bundle` builds a local, unpublished pair of
Harbor cells for the pinned Helix t02 B/C task. They carry only model-visible
inputs, use the team-managed Modal secret by name, and write one raw attempt
and the manifest per cell. The transport-only verifier does not grade the
benchmark. The bundle passed `valk dataset check`, and 197 combined tests
passed, including simulated managed transport.

The local `managed_collect` command checks both downloaded result manifests
against the pre-run manifest, validates the raw row identities, and writes
byte-preserved JSONL plus a latency and finish-reason receipt for Luc.
`public_coverage` also verified that an objective-driven offline search
retrieves every visible source record on all 36 pinned tasks in at most ten
search calls. The probe uses the public objective and its own returned records,
leaves room for submission under the proposed 12-call limit, and reads no keys.
This is a retrieval witness, not a model score. The combined test suite passed
198 tests with both checks.

### Live smoke outcome

The workspace owner confirmed $250 in `lmc378` sponsored credits. With the
approved $1 pilot cap, we ran just Helix t02 B/C on Valkyrie using Modal and
`deepseek-ai/DeepSeek-V4.1-Flash`, dataset `helix-t02-smoke-d9da2a6@1`,
run `8c592991-d37c-47d5-b5c7-79f30beb1a24`. Both requests returned finish
reason `stop`. B took 6,621 ms and C took 4,161 ms. Both were recorded as
`invalid_output`. No truncation or timeout was observed and neither was
retried. The Harbor verifier's neutral reward is not a benchmark score.

The immutable raw pair and manifest are under
`results/local/valk-helix-t02-smoke-v2/handoff/`. They were emailed to Luc
with Layla copied for grading and replay. The full pilot remains paused.

Both original completions consist of a single Markdown JSON fence. The text
inside each fence passes the submission shape schema in a diagnostic check,
but the complete response is not a JSON object under the approved strict
transport. No fence was removed from a scored response, no scope was inferred
from the unwrapped diagnostic, and no response was rerun. Luc's grader
`6937432` consumed both original rows on `d9da2a6`, classified both as
`invalid_output` model attempts, and produced byte-identical replay files
`replay-scores.jsonl` and `replay-check.jsonl`.

The follow-up decision is whether to keep strict JSON as part of the pilot
protocol or approve an explicitly separate structured-output calibration.
The original smoke remains in either case. Neither raising token limits nor
raising the timeout is indicated by these two `stop` responses.

## Grader coordination

Luc reports direct RUN-00 ingestion and byte-identical replay of all four cases.
The combined checkout also verifies that the grader reads the B/C raw Atlas
JSONL directly, scores both records and amounts correctly, uses A's retrieval
trace, and treats A tool-budget exhaustion as a failed model attempt.
The pinned combined suite includes Luc's ADR-0003 tests. The earlier transport
checks used scope-only grading. Confirm the remaining shared run definitions
before final runs:

- A/B/C condition values, A's returned record IDs and result digests, and empty tool traces for B/C.
- Provider transport timeouts are emitted as `provider_error` with the timeout
  detail, so Luc's grader counts them as infrastructure missingness. A's
  tool-budget exhaustion remains a model failure. A manual infrastructure
  rerun uses the same logical ID and `attempt_index: 1`. A deliberate repeat
  for a valid wrong-scope result uses a new `repeat_index: 1`. No malformed
  answer is eligible for either.
- Stable run ID, attempt index, configuration/dataset hashes and retry allowance in the manifest.
- Scope and amount are the primary checks for the smoke replay. Relationship
  metrics can be reported separately with the ADR-0003-aware grader.
