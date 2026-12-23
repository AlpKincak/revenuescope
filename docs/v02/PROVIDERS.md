# Phase 4: providers, model shortlist, spending safeguards and public qualification

**Status (2026-12-17):**
- **Stage 0 (offline readiness):** done.
- **Stage 1 (public qualification):**
  - tooling and profiles are ready and tested against simulated endpoints;
  - **it has not run**, because no credit balance could be verified (section 1).
- **Charges and data:** nothing has been charged, and no request has been sent to any model provider.
- **Confidential data:** none has left the machine.
- **Later stages:** Stage 2 (confidential calibration) and Stage 3 (evaluation) need separate approvals (section 9).

**Sources:**
- The public Vercel AI Gateway model catalog: `GET https://ai-gateway.vercel.sh/v1/models` and
  `/v1/models/<creator>/<model>/endpoints`. Both are read without a key.
- The AI Gateway documentation pages: pricing, budgets, rate limits, ZDR, disallow prompt training, provider filtering,
  automatic caching, reasoning and the REST API. All were read on 2026-12-17.

**Prices:**
- Below are the pinned provider's list prices on that date, in USD per million tokens.
- The raw catalog snapshot is not committed: it is a third-party price list, the same caution as the RUN-04 price list.
- Re-read the prices at approval time.

## 1. Credit and provider inventory

| Source | What was verified | Usable credit | Expiry | Eligible models | Can charges exceed the balance? | Subscription needed? | Prompt caching | Retention and training |
|---|---|---|---|---|---|---|---|---|
| **Vercel AI Gateway** (the hackathon-era route; RUN-04 kept its key as the Valkyrie secret `vercel-ai-gateway-key`) | Catalog and documentation only. No key on this machine, and the Valkyrie login has expired. | **Not verified** | **Not verified** (dashboard) | Free credits: a subset of models only (dashboard filter). Purchased credits: the whole catalog. | Requests need a positive balance, otherwise HTTP 402. Auto top-up is off by default but is an account setting that must be checked. Gateway budgets are **soft caps**: the request that crosses a limit still completes. | No. Token Pass is an optional subscription (covers DeepSeek V4.1 Flash, Kimi K3/K3.1 Pro, GLM 5.3); do not activate it. | `caching: "auto"` adds Anthropic-style markers; OpenAI, Google, DeepSeek and most open-weight hosts cache implicitly. | The gateway keeps no prompts or responses, only metadata (model, provider, tokens, cost, timing). Per-request **ZDR** and team-wide controls need purchased credits or a paid Pro plan: free credits don't count. Per-request *disallow prompt training* is free. |
| **Modal**, $250 sponsored credit (ADR-0005) | Not accessed. It lives in a former contributor's workspace that served DeepSeek V4.1 Flash during the hackathon, and the standing rule is not to contact or modify it. | Unknown | Unknown | Self-hosted endpoints only | n/a | n/a | n/a | n/a |
| **Valkyrie** (vals.ai tracker: the execution platform, not inference) | Login expired (`valkyrie whoami`). | Unknown | Unknown | n/a | Sandbox compute was never metered by us; earlier estimates excluded it. | Unknown | n/a | Receives every cell file, including visible records and prompts, so a confidential run there needs its own assessment. |
| **Direct provider accounts** (OpenAI, Anthropic and others) | None found in this environment. | None | n/a | n/a | n/a | n/a | n/a | n/a |

### Where to check (needs your login)

1. **Vercel dashboard → the team that holds the hackathon credits → AI Gateway.**
   - The balance is shown at the top right.
   - Click it, then:
     - check that **Auto-reload** is disabled;
     - check whether the credit is the monthly free credit, purchased credit or a promotional grant, and its expiry.
2. **AI Gateway → Settings → Restrictions.** Check whether anything is enabled; every option there carries a surcharge.
   Then check the **payment method** in team **Settings → Billing**.
3. **AI Gateway → API Keys.**
   - Create a key for this project.
   - Give it an **API-key budget** equal to the approved amount, with refresh period **none**.
   - Save it locally, readable only by you: copy the key, then run
     `mkdir -p ~/.config/revenuescope && (umask 077; pbpaste > ~/.config/revenuescope/ai-gateway-key)`.
     The command reads the key from the clipboard, so it never appears on screen.
4. **Optional:** run `valkyrie login`, then `valkyrie provider list` and `valkyrie secret list`, to see which sandbox
   provider and which secrets the Valkyrie organization uses. Stage 1 does not need Valkyrie.

With a key in place, `GET /v1/credits` reports the balance and lifetime spend. It is free and sends no benchmark data.

## 2. Recommended shortlist

**Selection rules:**
- One model per family at a comparable mid or upper tier, plus a few tier contrasts within a family.
- Every model is pinned to one serving provider that the catalog marks as zero-data-retention and no-training.
- Providers headquartered outside the US and EU are avoided where the family allows.

The three priority models are the ones you named. All three are available.

| Model ID (released) | Pinned provider (HQ) | Other providers | Context | Max output | Tools | Temperature | Reasoning efforts | Caching | ZDR / no training at pin | Quantization |
|---|---|---|---:|---:|---|---|---|---|---|---|
| **`deepseek/deepseek-v4.1-flash`** (2026-09-08) | fireworks (US) | 18, including the DeepSeek first-party API (CN, ZDR not stated) | 1,048,576 | 1,048,576 | yes | yes | none/low/high/max | implicit | yes / yes | not stated |
| **`openai/gpt-6.1-terra`** (2026-10-26) | openai (US) | azure, bedrock | 1,050,000 | 128,000 | yes | yes | none/low/medium/high/xhigh/max | implicit + explicit | yes / yes | n/a |
| **`anthropic/claude-sonnet-5.5`** (2026-09-28) | anthropic (US) | bedrock, claudeaws, vertexAnthropic | 1,000,000 | 128,000 | yes | **no** | low/medium/high/xhigh/max | explicit (needs `caching: "auto"`) | yes / yes | n/a |
| `google/gemini-4-hydrogen` (2026-11-12) | vertex (US) | google (ZDR not stated) | 1,000,000 | 1,000,000 | yes | yes | low/medium/high/xhigh | implicit | yes / yes | n/a |
| `moonshotai/kimi-k3.1-pro` (2026-10-23) | togetherai (US) | 17 (some fp4; moonshotai first-party is CN) | 1,048,576 | 1,048,576 | yes | yes | low/high/max | implicit | yes / yes | not stated |
| `zai/glm-5.4` (2026-12-01) | baseten (US) | 7 (zai first-party is CN, ZDR not stated) | 1,048,576 | 262,144 | yes | yes | low/high/max | implicit | yes / yes | not stated |
| `alibaba/qwen4-max` (2026-11-15) | alibaba (**CN**) | none | 1,000,000 | 384,000 | yes | yes | none/low/high/xhigh | implicit | yes / yes | n/a |
| `mistral/mistral-large-4` (2026-10-29) | mistral (FR) | none | 1,048,576 | 262,144 | yes | yes | none/high | **none reported** | yes / yes | n/a |
| `openai/gpt-6-luna` (small tier) | openai (US) | azure, bedrock | 1,050,000 | 128,000 | yes | yes | none…max | implicit + explicit | yes / yes | n/a |
| `anthropic/claude-haiku-5.5` (small tier) | anthropic (US) | 3 | 1,000,000 | 128,000 | yes | no | none…max | explicit | yes / yes | n/a |
| `openai/gpt-6.3-astra` (frontier tier) | openai (US) | azure, bedrock | 1,050,000 | 128,000 | yes | yes | low…max | implicit + explicit | yes / yes | n/a |
| `google/gemini-4-neon` (frontier tier) | vertex (US) | google | 1,000,000 | 1,000,000 | yes | yes | low…xhigh | implicit | yes / yes | n/a |
| `anthropic/claude-opus-5.5` (frontier tier) | anthropic (US) | 3 | 1,000,000 | 128,000 | yes | no | low…max | explicit | yes / yes | n/a |

**How to read the table:**
- **"yes / yes":** the provider's own report to Vercel. It is not an audit (section 7).
- **Context windows:** every listed model is far above the v0.2 floor (106k–143k tokens; [CALIBRATION_PLAN.md](CALIBRATION_PLAN.md)).
- **Reasoning effort:** `high` is the one level every shortlisted model accepts, so the profiles fix `effort: high`
  for all of them.

**Excluded:**
- **Claude Fable 5.2:** "retains data on every provider", so ZDR is impossible, and it is the most expensive.
- **"-fast" and "-batch" variants and dated duplicates:** these are serving options of models already listed.
- **DeepSeek's dated snapshots `-1017` and `-1214`:** these are newer releases. `-1214` at Fireworks is half the price,
  but the shortlist keeps the original V4.1 Flash, the release named in your instruction and used in the hackathon.

**Runner compatibility:**
- All shortlisted models use the gateway's OpenAI-compatible chat completions with native `tools`, which is the
  harness's only protocol.
- Compatibility is *expected* from the catalog. Each model is *verified* only by its Stage 1 run.
- Known differences, all handled by the profile:
  - Claude models and GPT-6.2 Sol reject `temperature`, so they run with `temperature: null` and the provider default.
  - Effort names differ by model, which is why `high` is used.
  - Claude caching needs explicit markers, so `caching: "auto"` is set.
  - GPT-6.x bills prompts of 272,001 tokens or more at a long-context tier. The profile records the tier, and the
    guard prices it.

**Credit eligibility:**
- Purchased or promotional AI Gateway credits cover every model above.
- Whether the hackathon credit is one of those, or the monthly free credit, which covers only a subset, can be seen
  only in the dashboard.

## 3. Pricing and compatibility comparison

The table below is printed by `python docs/v02/provider_costs.py`.

**Inputs:**
- Measured tokens on the frozen worlds, from [COSTS.md](COSTS.md).
- **Expected:** 30 A calls, reasoning, caching works, o200k counts.
- **Low:** 16 calls, no reasoning.
- **High:** 50 calls, reasoning, Mistral-Nemo counts (about 25% more tokens).
- **Caching fails:** the high case with no prompt caching.
- **Stage 2** is 108 cells and **Stage 3** is 540 cells, plus 3% re-attempts.
- **Cap-bound worst case:** every A cell and its re-attempt reach the 3.5M input cap at the highest input rate, and
  every request writes its full 32,768-token output limit. It is the theoretical ceiling the spending guard prevents.

| Family | Tier | Model (pinned provider) | in / cached / write / out | Stage 1 | Stage 1 if caching fails | Stage 2 expected | Stage 3 expected | Stage 2+3 low | Stage 2+3 expected | Stage 2+3 high | Stage 2+3 if caching fails | Cap-bound worst case |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek | efficient | `deepseek/deepseek-v4.1-flash` (fireworks) | 0.30 / 0.006 / – / 1.20 | $0.16 | $0.77 | $4.12 | $20.60 | $13 | $25 | $37 | $173 | $1,532 |
| OpenAI | mid | `openai/gpt-6.1-terra` (openai) | 1.00 / 0.05 / 1.25 / 5.00 | $0.70 | $2.62 | $17.77 | $88.87 | $56 | $107 | $164 | $590 | $6,385 |
| Anthropic | upper | `anthropic/claude-sonnet-5.5` (anthropic) | 2.00 / 0.10 / 2.50 / 10.00 | $1.40 | $5.24 | $35.55 | $177.73 | $112 | $213 | $329 | $1,179 | $12,771 |
| Google | mid | `google/gemini-4-hydrogen` (vertex) | 1.50 / 0.075 / – / 7.50 | $0.96 | $3.93 | $24.14 | $120.68 | $70 | $145 | $224 | $884 | $8,979 |
| Moonshot | upper | `moonshotai/kimi-k3.1-pro` (togetherai) | 2.00 / 0.20 / – / 10.00 | $1.49 | $5.24 | $34.59 | $172.97 | $98 | $208 | $345 | $1,179 | $11,972 |
| Z.ai | mid | `zai/glm-5.4` (baseten) | 1.40 / 0.18 / – / 4.40 | $0.97 | $3.51 | $20.94 | $104.70 | $67 | $126 | $226 | $791 | $6,098 |
| Qwen | mid | `alibaba/qwen4-max` (alibaba) | 1.50 / 0.075 / 1.875 / 4.50 | $0.87 | $3.75 | $21.77 | $108.83 | $79 | $131 | $207 | $844 | $6,945 |
| Mistral | mid | `mistral/mistral-large-4` (mistral) | 0.70 / 0.07 / – / 2.10 | $0.44 | $1.75 | $9.82 | $49.12 | $32 | $59 | $102 | $394 | $2,961 |
| OpenAI | small | `openai/gpt-6-luna` (openai) | 0.10 / 0.01 / 0.125 / 0.50 | $0.08 | $0.26 | $1.90 | $9.49 | $6 | $11 | $19 | $59 | $639 |
| Anthropic | small | `anthropic/claude-haiku-5.5` (anthropic) | 0.10 / 0.01 / 0.125 / 0.50 | $0.08 | $0.26 | $1.90 | $9.49 | $6 | $11 | $19 | $59 | $639 |
| OpenAI | frontier | `openai/gpt-6.3-astra` (openai) | 8.00 / 0.40 / 10.00 / 40.00 | $5.60 | $20.95 | $142.18 | $710.92 | $447 | $853 | $1,316 | $4,716 | $51,083 |
| Google | frontier | `google/gemini-4-neon` (vertex) | 3.00 / 0.15 / – / 15.00 | $1.92 | $7.86 | $48.27 | $241.37 | $140 | $290 | $449 | $1,769 | $17,958 |
| Anthropic | frontier | `anthropic/claude-opus-5.5` (anthropic) | 4.00 / 0.20 / 5.00 / 20.00 | $2.80 | $10.47 | $71.09 | $355.46 | $224 | $427 | $658 | $2,358 | $25,541 |

**Notes on the table:**
- **"–" in the write column:** no cache-write premium is listed, so writes are priced at the input rate.
- **Mistral Large 4:** the catalog reports no prompt caching at its only provider, so its realistic column is
  "if caching fails".
- **Reasoning:** billed as output at every provider. No `internal_reasoning` surcharge is listed.
- **Caching is the decisive cost lever:** if caching fails, Stage 2+3 costs 4–7 times the high case.

## 4. Spending safeguards

Gateway budgets alone are not enough: they are soft caps, and a balance can be topped up automatically. Paid runs
therefore have five independent layers.

**1. Account (your settings).**
- Auto-reload off.
- No other restrictions enabled.
- An **API-key budget** equal to the approved amount, refresh period `none`.
- A positive balance is required for every request: HTTP 402 otherwise.

**2. Pre-call guard** (`revenuescope/runner/spend.py`). Every request is priced before it is sent.
- **Input bound:** UTF-8 bytes of the messages and tool definitions, plus allowances. This is an upper bound on input
  tokens for byte-level tokenizers.
- **Input price:** the highest input rate the provider can charge, cache write or uncached.
- **Output:** the full output limit, reasoning included, at the output rate.
- **Long-context tier:** applied from its threshold.
- **Refusal:** with `SpendLimitReached`, and nothing sent, if the price plus everything committed plus every open
  reservation would pass the run's limit or the model's share of it.
- **Shared ledger:** a file-locked ledger shared by all threads and processes, so concurrent requests are covered.

**3. Settlement.**
- **After a response:** the larger of the cost computed from reported usage and the cost the gateway reports.
- **Missing usage:** the full reservation.
- **Rejected requests:** 400, 401, 402, 403, 404, 409, 413, 422 and 429 settle at zero; they are never billed.
- **Possibly billed failures:** timeouts, connection failures and 5xx keep the full reservation, because they may have
  been billed.
- **Re-attempts:** every infrastructure re-attempt is a new request with its own reservation.
- **Crashes:** a crash leaves the reservation counted.

**4. Batch control.**
- A refusal halts that model's batch. The cell in progress is recorded as an infrastructure stop, never as a model
  outcome.
- No later cell starts, and nothing is retried automatically.
- One D10 re-attempt needs an explicit new invocation.

**5. Reconciliation.**
- The gateway's credit balance is read before and after.
- Each generation's billed cost and serving provider are looked up (`/v1/generation`).
- The report compares them with the ledger.

**For Stage 1, recommended limits:**
- The overall ledger limit is the lower of **$10** and the verified balance.
- Per-model shares:
  - DeepSeek **$1.00**;
  - GPT-6.1 Terra **$3.00**;
  - Claude Sonnet 5.5 **$5.50**.
- Those shares cover even the "caching fails" column in section 3.

## 5. Stage 1: public qualification

**Plan** (`configs/v02-stage1.plan.json`):
- **Data:** public development world `dev_corvane_001`, task `t01`, conditions A, B and C once, schedule seed 20261217.
- **Models:** the three priority models, each pinned to its provider. Each request sets
  `providerOptions.gateway = {only: [provider], caching: "auto", zeroDataRetention: true, disallowPromptTraining: true}`.
- **Profile settings:**
  - reasoning `effort: high`;
  - output limit 32,768 per request, reasoning included;
  - 600-second request timeout;
  - 3.5M cumulative input cap;
  - `load_plan` accepts all three profiles.

**Command** (paid; needs the key file and a committed Stage 1 approval). Exact procedure:
[STAGE1_RUNBOOK.md](STAGE1_RUNBOOK.md).
```bash
uv run python -m revenuescope.runner.qualify --plan configs/v02-stage1.plan.json --output <dir> \
  --authorization <reference> --execute
```

Without `--execute` it checks the plan offline and shows the approval's caps and ledger. ADR-0007 A11: the command
takes no limits. The aggregate cap and every per-model cap come from the plan's `stage1` approval, and every request,
including the preflights, spends from that approval's one ledger. `--authorization` must equal the approval's
reference. Without an approval it reads no key and contacts nothing. Planning assumption (not approved): $12.50, with
$1 / $4 / $7.50 per model ([BUDGET_AND_MODELS.md](BUDGET_AND_MODELS.md)).

**What the command does:**
- It refuses any dataset root other than the repository's public `datasets/v0.2` and any split other than `dev`.
- It refuses an uncommitted working tree.
- Models run cheapest first. A one-line preflight per model checks the key, the pinned route, the ZDR acceptance and
  usage reporting before any benchmark prompt is sent.

**Per-model checks** (operability only; correct answers are never a criterion):
- the preflight passes;
- all three cells run without an infrastructure failure;
- every request reports usage;
- A's tool calls parse, and A ends in an accepted submission or an honest limit status;
- no attempt has a structurally malformed tool call (ADR-0007 A8.7, P5). Attempts a re-attempt replaced are checked too;
- the batch is complete: no pending re-attempt or interruption (A9). A resumed Stage 1 exports to a new snapshot and
  reuses its recorded preflight.
- B and C return a parseable ADR-0005 envelope;
- no output is truncated;
- every request was served by the pinned provider;
- every A trace replays identically;
- the frozen grader scores every row.

**Report** (`stage1-report.json`):
- per cell: tokens, cached and reasoning tokens, the serving provider, and the gateway-billed cost;
- per batch: the ledger, the credits before and after, and the cache effectiveness, measured as cached ÷ input
  tokens in A.

**Result:** not run (section 1). If the account cannot use per-request ZDR, because only free credits are available,
every preflight fails at no cost. For public data alone, the profiles could then drop `zeroDataRetention`. That is a
routing setting, not a model setting, and is your decision. It would also mean confidential stages cannot have ZDR
without purchased credits or a paid plan.

## 6. Measured caching effectiveness and actual costs

**None yet.** No request has been sent, so there is no measured cache rate and **no cost has been incurred against any
credit**. Stage 1 will measure both: cache hits per A turn (`cached_input_tokens`), gateway cache writes per generation,
and billed cost against the ledger.

## 7. Confidentiality assessment (for Stage 2; no confidential data is sent in Stage 1)

**Common to all models:**
- **Vercel AI Gateway** stores no prompts or responses after a request completes, only request metadata.
- **ZDR claims** are self-reported by each provider. **Audited ZDR** (team-wide, $0.10 per 1,000 requests; Standard or
  Strict) restricts routing to independently audited providers. Strict is the stronger guarantee.
- **Per-request ZDR** requires purchased credits or a paid plan.
- **Prompt caching** is short-lived and is not counted as retention.
- **The `only` pin** removes failover to any other provider.
- **Execution:** the cells run on this machine, so no execution platform receives benchmark records. If Valkyrie
  were used instead, the vals.ai tracker and its sandbox provider would receive every cell file. That would need its
  own approval, and its sandbox provider may be the former contributor's Modal workspace.

| Pinned provider | Models | HQ | Catalog: ZDR / no training | Notes for confidential use |
|---|---|---|---|---|
| openai | GPT-6.1 Terra, GPT-6 Luna, GPT-6.3 Astra | US | yes / yes | Bedrock serves GPT-6.x **without** ZDR, so pin `openai` (or `azure`). |
| anthropic | Claude Sonnet / Haiku / Opus 5.5 | US | yes / yes | **Provenance:** Claude authored the confidential worlds (ADR-0007, A4), so Anthropic has already received their cores, objectives and hand answers. Results carry that note. Claude Fable cannot run under ZDR. |
| fireworks | DeepSeek V4.1 Flash | US | yes / yes | Avoid the DeepSeek first-party API (CN, ZDR and training not stated) and the hosts marked without ZDR (deepinfra, boundless, inference-net, novita and others). |
| vertex | Gemini 4 Hydrogen / Neon | US | yes / yes | Google AI Studio (`google`) has ZDR not stated, so pin `vertex`. |
| togetherai | Kimi K3.1 Pro | US | yes / yes | Fireworks and Nebius serve it at fp4. The first-party moonshotai endpoint is CN. |
| baseten | GLM-5.4 | US | yes / yes | The first-party zai endpoint is CN with ZDR not stated. |
| alibaba | Qwen4 Max | **CN** | yes / yes | The only provider. It processes data under Chinese jurisdiction; your decision whether Qwen joins confidential stages. |
| mistral | Mistral Large 4 | FR | yes / yes | The only provider (EU). |

**Other points:**
- **Disclosure:** the Claude authorship disclosure (ADR-0007, A4) stands. The agent sessions that built this phase
  send what they read to Anthropic's API; no confidential record was read in this phase.
- **AI blind review:** no external AI blind review of confidential data has been run. It still needs its own approval.

## 8. Forecasts and recommended sweeps

**Sweep scenarios** (Stage 2 + Stage 3):

| Sweep | Models | Expected | High | If caching fails |
|---|---:|---:|---:|---:|
| Minimum: the three priority models | 3 | $345 | $530 | $1,941 |
| Core: one model per family | 8 | $1,012 | $1,634 | $6,034 |
| Core plus small-tier contrasts (GPT-6 Luna, Claude Haiku 5.5) | 10 | $1,035 | $1,672 | $6,152 |
| Full shortlist | 13 | $2,604 | $4,094 | $14,995 |

**Stage 2 on its own** is about 20% of each figure:
- for the three priority models, $57 expected and about $88 high;
- for the 8-model core, about $169 expected.

**Budget scenarios** (assuming Stage 1 confirms caching):
- **Up to about $10 of credit:** Stage 1 only.
- **About $60–100:** Stage 2 for the three priority models, then a measured Stage 3 budget.
- **About $350–550:** Stage 2 and Stage 3 for the three priority models. Adding GPT-6 Luna and Claude Haiku 5.5
  gives about $370–570 for five models across three families and two tiers.
- **About $1,000–1,700:** the 8-family core.
- **About $2,600–4,100:** the full shortlist, including the frontier tier (Astra, Neon, Opus).

**Priority order** if the budget is short:
1. DeepSeek V4.1 Flash, GPT-6.1 Terra and Claude Sonnet 5.5 (three families, priority);
2. Mistral Large 4 (EU, cheapest mid tier, but no caching);
3. GLM-5.4;
4. Qwen4 Max (CN HQ decision);
5. Gemini 4 Hydrogen;
6. Kimi K3.1 Pro;
7. then the tier contrasts.

**Rule for every sweep:** Anthropic models must not be the only models in it.

## 9. Approvals still required

**Before Stage 1:**
1. Verify the credit (section 1, where to check): the balance, the credit type and expiry, auto-reload off, no
   restrictions, a key with an API-key budget, saved to the key file.
2. Approve the Stage 1 limits: $10 or less overall; $1 / $3 / $5.50 per model.
3. Confirm the operational settings: reasoning `effort: high`, a 32,768-token output limit, `caching: "auto"`, and per-request
   ZDR. Also decide what to do if ZDR is unavailable.

**Before Stage 2 (confidential calibration):**
1. Choose the P-11 models and pinned providers, from section 2.
2. Approve sending confidential calibration inputs to each pinned provider through Vercel (section 7), including:
   - whether ZDR is required, which needs purchased credits or a paid plan;
   - whether team-wide Audited ZDR (Strict) is required;
   - whether Qwen (CN) and the Anthropic models are included.
3. Set the Stage 2 spending limit from the Stage 1 measurements. The forecast is $57 expected for the three priority
   models. Personal funds stay unauthorized until you say otherwise.
4. Confirm local execution, rather than Valkyrie, for confidential cells.
5. Unchanged from Phase 3:
   - human practitioner review, and optional AI blind review, each with its own approval;
   - external backup copies and an offline copy of the backup key;
   - licensing clearance.

## Spending bound after A9

The safeguards bound spending by the charges a provider *reports* and by the profile's prices:
- every request reserves its worst case first;
- a reported charge always counts;
- a charge above its reservation, or above the profile's prices, halts the ledger until an audited resolution;
- each batch is bound to one ledger.

This is not an absolute guarantee of zero out-of-pocket cost. Provider billing can differ from reported usage, gateway
budgets are soft, and credit eligibility must be checked in the provider's dashboard. Managed (Valkyrie) execution
against a real provider is disabled because a sandbox cannot share the ledger (ADR-0007 A9.4).

**After A10:** a discrepancy and its charge are one ledger event, so no request can be sent between them. Stage 1
reconciles the gateway's generation records into the ledger before any further paid activity and before it qualifies a
model; a gateway charge above the settled amount halts the ledger and fails `billing_reconciled`. One execution runs
at a time (an exclusive lock), every attempt is claimed before its first request, and any claimed-but-uncommitted
attempt halts for audited reconciliation, so no attempt is paid twice without a record.

**After A11:**
- One spending authorization governs all of its spending. The ledger is the approval's own, with its aggregate and
  per-model caps, whatever the output directory, restart or interruption.
- The preflight is claimed and locked like every other paid request.
- Every known positive gateway difference is booked; only a large one halts.
- Missing billing evidence prevents qualification and is never read as zero.
