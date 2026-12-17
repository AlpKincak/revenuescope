# Vercel AI Gateway evaluation

The initial Gateway evaluation uses `openai/gpt-5-mini` over the OpenAI
route at `https://ai-gateway.vercel.sh/v1`. The catalog marked this route
as eligible for free credits on December 5, 2026. Standard rates were
$0.25 per million input tokens and $2 per million output tokens. The
runtime gets its credential from the Valkyrie secret reference
`vercel-ai-gateway-key`. Manifests and raw logs contain the endpoint,
model ID and usage fields.

The one-call Helix t02 B smoke run
`11da21be-0ff5-4c87-b46a-a8b7ae7e5ae5` returned bare JSON and stopped
normally. The provider reported 4,480 input and 3,638 output tokens,
which estimate $0.008396 at the catalog's standard rates. The smoke is
excluded from held-out scores.

The initial held-out batch `86f03816-61d2-4ebd-b9b0-b9fbd93dd465` uses
the same 24 pinned v0.1.1 Condition B prompts as the other models. It runs
one attempt per task at an 8,192 completion-token cap and 60-second
timeout. The OpenAI route does not use a temperature override. Treat the
Gateway run as a separate higher-budget model result when presenting the
earlier 2,048-token comparison.

The builder reserves $0.7375 for the smoke and 24-cell batch, including a
one-cent sandbox allowance for each cell. It estimates input conservatively
from UTF-8 bytes plus framing overhead, uses all 8,192 completion tokens
for the reservation and rejects batches above $1. The reserve is a
planning estimate. The billed total can be checked in the Gateway and
Modal dashboards.

## Held-out results

All 24 requests returned usable JSON and stopped normally. The frozen
grader replayed byte-identically. GPT-5 mini passed exact scope and strict
success on 12/24 tasks and reported the correct total on 23/24. On 11
tasks it reported the correct total and failed exact scope. For example,
Harbor t01 had the correct normalized financial record set and total,
with an invalid submitted ID that prevented an exact-scope pass.

The batch reported 88,348 input and 123,340 output tokens. At the listed
rates, the estimated Gateway token cost was $0.268767 for the batch and
$0.277163 including the smoke. This estimate excludes actual Valkyrie
sandbox charges. No retries ran.

## Reproduce the hosted setup

The published smoke dataset is `revenuescope/vercel-gpt5mini-helix-smoke@1`
with agent `vercel-gpt5mini-helix-smoke`. It is already verified for this
batch. The held-out dataset is
`revenuescope/vercel-gpt5mini-heldout-b-6013b4d@1` with agent
`vercel-gpt5mini-heldout-b`.

Use `python -m revenuescope.runner.gateway_bundle` with the existing
prompt v2 Helix or held-out bundle as `--source`. The held-out build requires
`--verified-smoke-cell` pointing to the downloaded Helix cell's `scope/`
directory. The held-out collector and frozen grader consume the resulting
B-only manifest and raw JSONL through the same offline scoring workflow.
