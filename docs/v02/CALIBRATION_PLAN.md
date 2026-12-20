# Phase 4: staged model-calibration plan for v0.2 (proposal; nothing here is authorized to run)

**Status:** No paid inference has run on v0.2, and no confidential data has left the store.
- **Stage 0:** done.
- **Stage 1:** the public-qualification tooling is ready (`revenuescope.runner.qualify`, `configs/v02-stage1.plan.json`),
  but it waits for a verified credit balance.
- **Inventory, shortlist and safeguards:** provider inventory, model shortlist, prices, spending safeguards and the
  confidentiality assessment are in [PROVIDERS.md](PROVIDERS.md).
- **Approvals:** each stage below needs Alp's separate approval: the models, endpoints and spending under P-11, and the
  transmission of confidential calibration data to the chosen providers.

**Purpose of calibration** (ADR-0007; [ANALYSIS.md](ANALYSIS.md)):
- prove the pipeline end to end on each model;
- measure real token use, cost, cache rates and latency;
- confirm each profile's context and output settings;
- re-estimate the world ICC and the planned margins.

Calibration results are never used to tune the dataset, the search policy, the tool budget or the prompts against
model performance, and calibration accuracy is never reported as a result.

## 1. Required provider capabilities (per model)

| Capability | Requirement | Why |
|---|---|---|
| API protocol | OpenAI-compatible chat completions, directly or through the Vercel AI Gateway (`openai-compatible`, `vercel-gateway` profiles) | the only protocols the harness speaks |
| Provider pinning | one gateway provider per profile (`gateway_route`), no fallback; prices recorded in the profile (ADR-0007 A7) | no substitution; the spending guard prices every request |
| Native function calling | `tools` with JSON-schema parameters (nested objects, arrays, enums, `additionalProperties: false`; the answer schema is inlined without `$ref`); `tool_choice: "auto"`; several tool calls in one turn; `tool` messages keyed by `tool_call_id` | Condition A; the harness never forces a tool, so models that reject forced tool choice are fine |
| Usage reporting | `prompt_tokens` and `completion_tokens` on every response | the cumulative caps and cost accounting depend on them. A provider that omits them cannot run A under v0.2. |
| Optional usage fields | `prompt_tokens_details.cached_tokens`, `completion_tokens_details.reasoning_tokens`, `cost` | recorded per turn when present; needed to verify caching savings |
| Output limit | at least 16,384 tokens per request, reasoning included | protocol floor |
| Context window | at least the largest request plus 1,000 plus the output limit (section 2) | protocol floor; B is binding |
| Sampling | temperature 0 where accepted; otherwise the provider default with `temperature: null`, recorded (several current models reject sampling parameters) | D16: one profile per model for A, B and C |
| Reasoning settings | fixed in the profile (`extra_body`), identical in A, B and C, recorded | D16 |
| Model version | a fixed model identifier for the whole batch | comparability |
| Prompt caching | strongly preferred, not required: automatic or explicit prefix caching through the chosen endpoint | A is 60–92% of input and about 95% of it is a resent prefix ([COSTS.md](COSTS.md)) |
| Rate limits | enough for 60-turn A runs whose requests reach about 60–80k tokens | wall-clock floors in [BUDGETS.md](BUDGETS.md) |
| Data handling | the provider's retention and training terms recorded before any confidential input is sent; no-training and minimal-retention terms preferred | confidential calibration and evaluation inputs reach the provider when a run executes |

**Anthropic models:** the confidential worlds were authored with Claude (ADR-0007, A4). Results for Anthropic models
carry the provenance note, and they should not be the only models in a sweep.

## 2. Minimum context window

The largest request plus 1,000 tokens plus a 16,384-token output limit:

| Tokenizer family (measured locally) | Largest request (B) | Minimum window |
|---|---:|---:|
| o200k_base (OpenAI GPT-4o/GPT-5 family) | 88,696 | 106,080 |
| cl100k_base | 89,821 | 107,205 |
| GLM-4.5 | 90,181 | 107,565 |
| DeepSeek-V3 | 94,899 | 112,283 |
| Qwen2.5 | 105,456 | 122,840 |
| Mistral-Nemo | 113,967 | 131,351 |
| not public (Claude, Gemini, Kimi): measured maximum + 10% | 125,364 | 142,748 |

`check_token_budgets` refuses any profile below its row when a plan is loaded. A larger output limit raises the
minimum one for one.

Current Claude models have 1M-token windows (Claude Haiku 4.5: 200k), so they pass. A 128k model passes with an
OpenAI, GLM, DeepSeek or Qwen tokenizer; it fails with a Mistral-Nemo-like one.

**Stage 2 must confirm the margins.** It records the provider-reported input of the largest B and C prompts. If a
model counts more tokens than its row assumes, its profile is corrected before evaluation.

## 3. Stages, execution counts and tokens per model

The A input range runs from focused to full allowance, with moderate use in parentheses. All counts are per model,
o200k.

| Stage | Data | Cells (expected / maximum) | Input tokens | Price-equivalent input with caching | Output tokens (no reasoning to reasoning) | Approval |
|---|---|---|---|---|---|---|
| 0. Offline readiness | none sent | 0 | 0 | 0 | 0 | not needed |
| 1. Live smoke | **public** development world `dev_corvane_001` (954 records), task t01, A/B/C × 1 | 3 / 6 | about 0.4M–1.9M | about 0.2M–0.4M | under 0.03M | P-11 models, endpoints, small budget |
| 2. Calibration | confidential **calibration** split: 12 tasks × A/B/C × 3 repetitions | 108 / 216 | about 14M–68M (30M) | about 4M–11M (6.5M) | 0.25M–2.2M | P-11 plus sending confidential calibration inputs |
| 3. Evaluation | confidential **evaluation** split: 60 tasks × A/B/C × 3 repetitions | 540 (about 556 with 3% re-attempts) / 1,080 | about 68M–338M (150M) | about 21M–57M (33M) | 1.2M–11M | separate approval with the measured Stage 2 budget |

**Worst case for the spending approval:**
- each A cell is bounded by the 3.5M cumulative input cap;
- per model, Stage 2 has 36 A cells, each run at most twice (one re-attempt). If every run hit the cap, that is
  72 × 3.5M = 252M input tokens;
- the spending limit set on the provider or gateway key is the hard stop.

**Stage 0: offline, no cost:**
- write one inference profile per candidate model: context window, `prompt_tokenizer` if measured, output limit,
  caps, timeouts, reasoning settings;
- `load_plan` must accept each one (the token-budget, context and wall-clock checks);
- build the dry-run manifest and the Valkyrie bundle against the private root without executing it, and check that no
  key, evidence set, seed or generation file is bundled (the v0.2 pipeline test does this for the public worlds);
- confirm the provider's data terms;
- an optional count of Claude tokens with Anthropic's `count_tokens` endpoint, on **public development prompts only**,
  would turn the "not public" row into a measurement for Claude. It is an external call and needs approval.

## 4. Caching opportunities

- **Condition A:** prefix caching of the growing conversation. This is the largest lever: about 95% of A's input is
  a resent prefix. Keep the tool definitions, the prompt and the history byte-identical (the harness already does).
- **Conditions B and C:** only identical repetitions can reuse a cache, and only within its lifetime. They are
  scheduled in a randomized order, so expect partial reuse. The prompts are not reordered for caching (prompt v2 is
  fixed).
- **Verification:** Stage 1 and Stage 2 transcripts record `cached_input_tokens` per turn. A provider whose cache
  never hits is priced at the full input column.
- **Batch APIs** (asynchronous, discounted) suit B and C, which are single requests. Using one keeps inputs identical,
  but it must be declared in the plan and used for every model alike.

## 5. Cost components (per model; prices from the provider at approval time)

- **B and C inputs:** 180 single requests per condition in evaluation, at the median 85.4k (B) and 58.5k (C) o200k
  tokens.
- **A inputs**, split into:
  - uncached new tokens (about 5%);
  - cache writes;
  - cache reads (about 95% when caching works);
  - re-attempted cells.
- **Outputs:** answer tokens plus reasoning tokens, billed as output. Reasoning models dominate this line.
- **Overheads:**
  - gateway or platform fees, if any;
  - sandbox compute for the Valkyrie cells;
  - D10 re-attempts (expected about 3%, at most one per cell).
- **Formula:** cost = Σ over components of (tokens × rate). The tables in [COSTS.md](COSTS.md) give the tokens.

## 6. Qualification and stop criteria (fixed now, before any run)

**Qualification for evaluation** (operability only, never accuracy):
1. The profile passes `load_plan` (context, output, cumulative-input, wall-clock floors).
2. Stage 1 passes:
   - every request reports usage;
   - tool calls parse and validate;
   - no attempt, including one later replaced by a re-attempt, has a structurally malformed tool call. Any such call
     sends the provider route for investigation before evaluation (ADR-0007 A8.7, P5);
   - the A run reaches an accepted submission or an honest limit status;
   - B and C return parseable JSON under the ADR-0005 envelope.
   - A correct answer is not required.
3. In Stage 2:
   - no B or C request is rejected for length;
   - the provider-reported input of the largest prompt is within the profile's declared window minus its output
     limit;
   - infrastructure failures after the single re-attempt stay at or below 5% of cells.
4. The Stage 2 transcripts replay, collect and grade through the frozen grader without a harness error.

**Execution (ADR-0007 A9, A10).** Calibration and evaluation run locally, one execution at a time, only through
`revenuescope.runner.execute`. Each batch starts only under an approval for its stage and plan file
(`decisions/evaluation-approvals.json`), and spends from that approval's one ledger with its aggregate and per-model
caps (ADR-0007 A11).
An attempt that was claimed but not committed, or any partial artifact, halts the batch for audited manual
reconciliation (`python -m revenuescope.runner.recovery`). Only `revenuescope.analysis.official` labels evaluation
results; official publication is disabled until the publication milestone (A11).

**Stop immediately** (pause the batch, record the reason, ask Alp):
- a spending-guard refusal or billing discrepancy. The batch is incomplete: completed outcomes stay, the refused cell
  is not an attempt, and only outstanding cells resume under the same manifest and the same ledger after an audited
  limit raise or discrepancy resolution (ADR-0007 A8.9, A9.3);
- a provider rejects a request for context length. Fix the profile and re-plan; the affected cells are never excluded
  from results;
- any harness error, a replay mismatch or a collector verification failure;
- any sign that model-visible inputs contain answer-key material;
- spend reaches the approved stage budget (the key's spending limit), or the Stage 2 measurements project evaluation
  beyond its approved budget;
- infrastructure failures above 10% of executed cells in any rolling block of 30 cells.

**Never allowed at any stage:**
- changing worlds, keys, objectives, the search policy, the 50-call cap or prompts because of model results;
- retrying incorrect answers;
- dropping repetitions or models selectively;
- excluding unfavourable outcomes.

Profile settings that are operational (output limit after truncation, timeouts, rate-limit pacing) may be corrected
from development and calibration runs only, before evaluation. The same rule then applies to every model, and the
correction is recorded (ADR-0006, D16).

## 7. Outputs of calibration (before evaluation is requested)

A calibration report covering:
- per model and condition: statuses, tool-call and turn counts, input, output, cached and reasoning tokens, cost,
  latency, and the largest measured request against the declared window;
- the re-estimated world ICC and the planned margins;
- every deviation and stop.

From it comes a measured evaluation budget and a go or no-go recommendation per model.
