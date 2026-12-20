# v0.2 experimental budget and model selection (ADR-0007 A10)

**Status (2026-12-19):** a plan for approval. Nothing here authorizes spending, reads a credential or sends a request.
No paid inference has run on v0.2. The registered design is fixed and is never reduced to fit a budget: every
evaluated model runs the complete grid (60 held-out tasks × conditions A, B, C × 3 repetitions), and calibration runs
its complete grid (12 tasks × A, B, C × 3). A budget decides **which models** run, never how much of the design runs.

Every figure below comes from `python docs/v02/a10_budget.py` (no model calls). Section 7 replaces the estimates with
measured Stage 1 data.

## 1. What is verified and what is assumed

| Input | Status | Source |
|---|---|---|
| Token counts of prompts and of Condition A turns | **Measured** (aggregate only), local tokenizers: o200k_base as reference, mistral-nemo as the most token-hungry | `datasets/v0.2/token-budget-summary.json`, `docs/v02/costs.py` |
| Design counts: tasks, conditions, repetitions, 50-call cap, 60 turns, 3.5M input cap, 32,768 output limit, one D10 re-attempt per cell | **Fixed** by the frozen protocol and the profiles | `protocol.json`, `configs/v02-stage1.plan.json` |
| Per-model prices (input, cached input, cache write, output) at the pinned provider | **Recorded, not verified for this account:** public Vercel AI Gateway catalog list prices read on 2026-12-17. Re-read at every approval | `docs/v02/provider_costs.py`, [PROVIDERS.md](PROVIDERS.md) section 3 |
| ZDR and no-training at each pinned provider | Provider self-report in the catalog; not an audit | [PROVIDERS.md](PROVIDERS.md) section 7 |
| **Credits** | **Not verified. None is assumed.** No gateway key is on this machine. The Vercel balance, credit type, expiry and auto-reload setting are visible only in the dashboard. Earlier credits are not assumed to remain. Modal: Alp's Starter plan credit ($30 a month) cannot pay for Modal's shared Model APIs and does not cover gateway models; the $250 sponsored credit is in a former contributor's workspace and stays off limits | [PROVIDERS.md](PROVIDERS.md) section 1; Modal inspection of 2026-12-18 (read-only) |
| Condition A calls per run, output and reasoning tokens, whether caching works | **Assumed** (scenarios, section 4) | this document |
| Infrastructure re-attempt rate, interruptions | **Assumed** (section 5) | this document |

## 2. Lineups

Selection rules (unchanged from Phase 4): one model per family at a comparable tier, a few tier contrasts, every
model pinned to one ZDR / no-training provider, US or EU headquarters where the family allows. Anthropic models are
never the only models in a sweep: Claude authored the worlds (ADR-0007 A4), and results carry that disclosure.

### Minimum (3 models): the smallest lineup that answers the research question across families

| Model (pinned provider) | Rationale |
|---|---|
| `deepseek/deepseek-v4.1-flash` (fireworks, US) | Named priority; open-weight efficient tier; the cheapest model, so the price floor of the comparison; continuity with the hackathon runs |
| `openai/gpt-6.1-terra` (openai, US) | Named priority; mid tier of the most widely used family; explicit and implicit caching |
| `anthropic/claude-sonnet-5.5` (anthropic, US) | Named priority; upper tier; the only family with a known provenance relationship to the worlds, so it must be read beside the other two, never alone |

### Preferred (minimum + 2 = 5 models, 5 families)

| Model (pinned provider) | Rationale |
|---|---|
| `mistral/mistral-large-4` (mistral, FR) | EU provider and jurisdiction; the cheapest mid tier; no caching reported, so it tests whether results depend on caching behaviour (cost is computed without cache hits in the conservative case) |
| `zai/glm-5.4` (baseten, US) | A second open-weight family at mid tier; its v0.1 output-limit failures motivated the 16,384 floor, so it checks that the floor works |

### Optional (in priority order; each adds a family or a tier contrast)

| Model (pinned provider) | Rationale | Condition |
|---|---|---|
| `alibaba/qwen4-max` (alibaba, **CN**) | Another major open-weight family | Only provider is in China: Alp's decision before any confidential stage |
| `google/gemini-4-hydrogen` (vertex, US) | Fifth major closed family | — |
| `moonshotai/kimi-k3.1-pro` (togetherai, US) | Upper-tier open-weight reasoning model | — |
| `openai/gpt-6-luna`, `anthropic/claude-haiku-5.5` | Small-tier contrasts within two families; very cheap | Read as within-family contrasts, not new families |
| `openai/gpt-6.3-astra`, `google/gemini-4-neon`, `anthropic/claude-opus-5.5` | Frontier-tier contrasts | Most expensive; Astra alone exceeds the whole minimum lineup |

Excluded as before: Claude Fable 5.2 (no ZDR on any provider), "-fast"/"-batch" variants and dated duplicates.

## 3. Cells, requests and tokens per model

The tables in section 8 give, per model: 3 Stage 1 cells (one public development task, A/B/C once) plus one
preflight request; 108 calibration cells; 540 held-out cells. A Condition A run makes one request per turn (the
scenario's calls, then the submission turn and its reply); B and C make one request each. Tokens per cell and
condition are measured counts under each scenario's call pattern and output profile.

## 4. Scenarios and their assumptions

| Scenario | A calls per run | Output per B/C answer, per A turn, per A final answer | Caching | Token counts | Re-attempts |
|---|---:|---|---|---|---:|
| **Expected** | 30 | 8,000 / 800 / 4,000 (reasoning) | works: A's resent prefix at the cache-read rate | o200k_base | 3% |
| **Conservative** | 50 (the full allowance) | as expected | works | mistral-nemo | 10% |
| **If caching fails** | 50 | as expected | none: every input token at the input rate | mistral-nemo | 10% |
| **Cap-bound worst case** | every A attempt reaches the 3.5M input cap with 60 turns of 32,768 output | B and C at the output limit | none | largest prompts | every cell re-attempted once |

B and C are billed as cache writes with no hits in every scenario (randomized order), which is conservative. The
worst case is not a cost estimate: it is what the approved limits must stop. The guard reserves each request's worst
case before sending it and refuses any request that would cross a limit, so a batch is **interrupted**, not
overspent, long before the worst case.

## 5. Retry and interruption allowance

- **Infrastructure re-attempts** (ADR-0006 D10: at most one per cell, only for `provider_error` and `harness_error`):
  3% expected, 10% conservative, 100% in the worst case. They are inside the scenario figures and the limits.
- **Interruptions** (a spending refusal, a halted ledger, process loss): an interrupted A run restarts from its first
  turn after reconciliation, so the work before it is paid twice. Allowance: 1% of a stage's A cells (at least one)
  at a full A cell's cost. It is shown separately and is **not part of any limit**: under the restricted execution
  model an interruption halts the batch, and resuming needs audited reconciliation and, if the limit was reached, an
  audited `raise` against the approval.
- **Headroom:** each recommended limit adds two of the model's largest single reservations (the largest v0.2 request
  plus the 32,768 output limit at list prices), so the last requests of a complete batch are not refused.

## 6. Limits

**Per model and stage** (section 8, last column): before measurement, Stage 1 limits use the caching-fails figure
(caching is unknown until Stage 1 measures it); calibration and evaluation limits use the conservative figure, valid
only for a model whose Stage 1 run confirms caching (cached / input in A at least 50%). For any other model, use the
caching-fails figure. Each is rounded up ($0.50 below $10, $5 below $100, $10 above).

**Per stage and overall** (sum of the per-model limits, section 8):

| Lineup | Stage 1 | Calibration | Held-out evaluation | All stages | Expected spend, all stages |
|---|---:|---:|---:|---:|---:|
| Minimum (3) | $12.50 | $97 | $485 | $594.50 | $346 |
| Preferred (5) | $20 | $162 | $790 | $972 | $532 |
| Optional, all 13 | $98.50 | $764 | $3,720 | $4,582.50 | $2,616 |

How limits are enforced (ADR-0007 A11): each stage's approval entry carries `limit_usd` and a required cap for every
model (`scope_limits`). The approval's one ledger takes exactly those caps; no option, output directory or restart can
change them, and a changed approval is an audited amendment. The guard reserves before every request, and the gateway
key's budget is a soft second layer. This bounds
spending by reported charges and list prices; it is not an absolute guarantee of zero out-of-pocket cost (provider
billing can differ from reported usage, and gateway budgets are soft).

**Stage 1 against the Phase 4 proposal.** Phase 4 proposed $10 ($1 / $3 / $5.50). That covers the caching-fails case
for DeepSeek, and for GPT-6.1 Terra without its reservation headroom ($2.88); for Claude Sonnet 5.5 it does not ($5.76 before headroom), so
a Sonnet A run could be interrupted if caching fails completely. Either choice is safe (an interruption, not an
overspend). The A10 recommendation is $12.50 ($1 / $4 / $7.50), so that Stage 1 can measure the caching-fails case
without a second approval.

### Prioritized sequence if credits are short

The unit of funding is **one model's complete stage**. A model's held-out evaluation starts only when its whole
evaluation limit is funded; calibration is funded only for models whose evaluation can then be funded. Fewer models
with complete grids are always preferred to more models with partial ones.

1. Stage 1 for the minimum lineup: $12.50 limit (expected about $1.50). Also qualifies routes for the later stages.
2. Calibration for the qualified minimum models: $97 limit (expected $57).
3. Held-out evaluation for the minimum lineup, cheapest first so the largest number of complete models is secured:
   DeepSeek ($35), GPT-6.1 Terra ($150), Claude Sonnet 5.5 ($300). If only two fit, run DeepSeek and Terra; Sonnet
   never runs alone.
4. Preferred additions, each as Stage 1 → calibration → evaluation: Mistral Large 4 ($2.50 + $20 + $95 = $117.50),
   then GLM-5.4 ($5 + $45 + $210 = $260).
5. Optional models in the order of section 2, each only as a complete three-stage unit. The small-tier contrasts cost
   about $24 each for all three stages and can be added whenever a within-family contrast is wanted.

## 7. Replacing the estimates with measured data

**After Stage 1** (public data only):
1. Run `python docs/v02/a10_budget.py --stage1 <output>/<batch>/stage1-report.json` locally.
2. For each model it reports the measured cache ratio in A (cached / input), chooses the basis (expected if the ratio
   is at least 50%, otherwise caching fails), and computes a factor per condition: the gateway-billed cost of the
   terminal Stage 1 cell divided by the cost predicted for the same cell on the same development prompts. The factors
   absorb the model's actual call count, output and reasoning length, tokenizer and caching.
3. Calibration forecast = Σ over conditions of (predicted frozen-world cell cost × factor) × 36 cells per condition (108 per model)
   × (1 + re-attempt rate). Calibration limit = the larger of 1.5 × the forecast and the expected estimate, plus two
   reservations, rounded up. A model with a missing measured cost keeps the a-priori estimate.
4. Review before approving: any factor above 2 (the model uses far more tokens than assumed, for example long
   reasoning), a basis of caching fails, or a model that failed a Stage 1 check. Re-read the catalog prices; any change
   replaces the price table before the numbers are used.
5. The calibration approval entry records the resulting `limit_usd` and `scope_limits`.

**After calibration** (108 cells per model on the confidential split, the same distribution as held-out): the
evaluation limit is set from calibration's measured cost per executed cell for each condition (aggregates from the
ledger only; no outcomes are read) × 180 cells per condition × (1 + the larger of the observed re-attempt rate and
3%), × 1.25, plus two reservations. Stage 1's provisional evaluation figure is then discarded.

## 8. Generated tables

<!-- generated by python docs/v02/a10_budget.py -->

### Cells and requests per model

| Stage | Tasks | Repetitions | Cells (A/B/C each) | Cells | Requests, expected (30 A calls) | Requests, full allowance (50) | With every cell re-attempted once |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stage 1 (public qualification) | 1 | 1 | 1 | 3 | 36 | 56 | 111 |
| Calibration | 12 | 3 | 36 | 108 | 1,260 | 1,980 | 3,960 |
| Held-out evaluation | 60 | 3 | 180 | 540 | 6,300 | 9,900 | 19,800 |

Stage 1 adds one preflight request per model.

### Tokens per cell and condition (input / output, reasoning included)

| Scenario | Data | A input | A output | B input | B output | C input | C output |
|---|---|---:|---:|---:|---:|---:|---:|
| expected | public development (Stage 1) | 688,128 | 28,000 | 72,986 | 8,000 | 47,743 | 8,000 |
| expected | frozen worlds (calibration, evaluation) | 688,128 | 28,000 | 85,373 | 8,000 | 58,521 | 8,000 |
| conservative | public development (Stage 1) | 2,158,198 | 44,000 | 93,766 | 8,000 | 66,595 | 8,000 |
| conservative | frozen worlds (calibration, evaluation) | 2,158,198 | 44,000 | 109,908 | 8,000 | 81,711 | 8,000 |

Cap-bound A: 3,500,000 input tokens and up to 60 x 32,768 output tokens per attempt.

### Dollars per model and stage

| Lineup | Model (pinned provider) | Stage | Expected | Conservative | If caching fails | Interruption allowance | Cap-bound worst case | Recommended limit |
|---|---|---|---:|---:|---:|---:|---:|---:|
| minimum | `deepseek/deepseek-v4.1-flash` (fireworks) | Stage 1 (public qualification) | $0.11 | $0.17 | $0.84 | $0.70 | $7 | $1.00 |
| minimum | `deepseek/deepseek-v4.1-flash` (fireworks) | Calibration | $4.12 | $6.53 | $30.77 | $0.09 | $255 | $7.00 |
| minimum | `deepseek/deepseek-v4.1-flash` (fireworks) | Held-out evaluation | $20.60 | $32.66 | $153.84 | $0.18 | $1,277 | $35.00 |
| minimum | `openai/gpt-6.1-terra` (openai) | Stage 1 (public qualification) | $0.46 | $0.77 | $2.88 | $2.38 | $30 | $4.00 |
| minimum | `openai/gpt-6.1-terra` (openai) | Calibration | $17.77 | $29.28 | $104.93 | $0.42 | $1,064 | $30.00 |
| minimum | `openai/gpt-6.1-terra` (openai) | Held-out evaluation | $88.87 | $146.38 | $524.66 | $0.84 | $5,321 | $150.00 |
| minimum | `anthropic/claude-sonnet-5.5` (anthropic) | Stage 1 (public qualification) | $0.93 | $1.54 | $5.76 | $4.76 | $59 | $7.50 |
| minimum | `anthropic/claude-sonnet-5.5` (anthropic) | Calibration | $35.55 | $58.55 | $209.87 | $0.84 | $2,128 | $60.00 |
| minimum | `anthropic/claude-sonnet-5.5` (anthropic) | Held-out evaluation | $177.73 | $292.76 | $1,049.33 | $1.68 | $10,642 | $300.00 |
| preferred | `mistral/mistral-large-4` (mistral) | Stage 1 (public qualification) | $0.26 | $0.48 | $1.92 | $1.60 | $14 | $2.50 |
| preferred | `mistral/mistral-large-4` (mistral) | Calibration | $9.82 | $18.19 | $70.13 | $0.29 | $494 | $20.00 |
| preferred | `mistral/mistral-large-4` (mistral) | Held-out evaluation | $49.12 | $90.97 | $350.63 | $0.58 | $2,468 | $95.00 |
| preferred | `zai/glm-5.4` (baseten) | Stage 1 (public qualification) | $0.55 | $1.07 | $3.86 | $3.22 | $28 | $5.00 |
| preferred | `zai/glm-5.4` (baseten) | Calibration | $20.94 | $40.16 | $140.73 | $0.68 | $1,016 | $45.00 |
| preferred | `zai/glm-5.4` (baseten) | Held-out evaluation | $104.70 | $200.80 | $703.64 | $1.35 | $5,082 | $210.00 |
| optional | `alibaba/qwen4-max` (alibaba) | Stage 1 (public qualification) | $0.56 | $0.96 | $4.12 | $3.44 | $32 | $5.00 |
| optional | `alibaba/qwen4-max` (alibaba) | Calibration | $21.77 | $36.79 | $150.27 | $0.50 | $1,158 | $40.00 |
| optional | `alibaba/qwen4-max` (alibaba) | Held-out evaluation | $108.83 | $183.93 | $751.36 | $1.00 | $5,788 | $190.00 |
| optional | `google/gemini-4-hydrogen` (vertex) | Stage 1 (public qualification) | $0.63 | $1.06 | $4.32 | $3.57 | $42 | $5.50 |
| optional | `google/gemini-4-hydrogen` (vertex) | Calibration | $24.14 | $39.93 | $157.40 | $0.60 | $1,496 | $45.00 |
| optional | `google/gemini-4-hydrogen` (vertex) | Held-out evaluation | $120.68 | $199.66 | $787.00 | $1.20 | $7,482 | $210.00 |
| optional | `moonshotai/kimi-k3.1-pro` (togetherai) | Stage 1 (public qualification) | $0.91 | $1.64 | $5.76 | $4.76 | $55 | $7.00 |
| optional | `moonshotai/kimi-k3.1-pro` (togetherai) | Calibration | $34.59 | $61.48 | $209.87 | $1.01 | $1,995 | $65.00 |
| optional | `moonshotai/kimi-k3.1-pro` (togetherai) | Held-out evaluation | $172.97 | $307.42 | $1,049.33 | $2.02 | $9,977 | $310.00 |
| optional | `openai/gpt-6-luna` (openai) | Stage 1 (public qualification) | $0.05 | $0.09 | $0.29 | $0.24 | $3 | $0.50 |
| optional | `openai/gpt-6-luna` (openai) | Calibration | $1.90 | $3.34 | $10.49 | $0.05 | $106 | $3.50 |
| optional | `openai/gpt-6-luna` (openai) | Held-out evaluation | $9.49 | $16.70 | $52.47 | $0.10 | $532 | $20.00 |
| optional | `anthropic/claude-haiku-5.5` (anthropic) | Stage 1 (public qualification) | $0.05 | $0.09 | $0.29 | $0.24 | $3 | $0.50 |
| optional | `anthropic/claude-haiku-5.5` (anthropic) | Calibration | $1.90 | $3.34 | $10.49 | $0.05 | $106 | $3.50 |
| optional | `anthropic/claude-haiku-5.5` (anthropic) | Held-out evaluation | $9.49 | $16.70 | $52.47 | $0.10 | $532 | $20.00 |
| optional | `openai/gpt-6.3-astra` (openai) | Stage 1 (public qualification) | $3.71 | $6.16 | $23.04 | $19.03 | $236 | $30.00 |
| optional | `openai/gpt-6.3-astra` (openai) | Calibration | $142.18 | $234.20 | $839.46 | $3.36 | $8,514 | $240.00 |
| optional | `openai/gpt-6.3-astra` (openai) | Held-out evaluation | $710.92 | $1,171.02 | $4,197.31 | $6.72 | $42,569 | $1,180.00 |
| optional | `google/gemini-4-neon` (vertex) | Stage 1 (public qualification) | $1.27 | $2.12 | $8.64 | $7.13 | $83 | $15.00 |
| optional | `google/gemini-4-neon` (vertex) | Calibration | $48.27 | $79.86 | $314.80 | $1.20 | $2,993 | $85.00 |
| optional | `google/gemini-4-neon` (vertex) | Held-out evaluation | $241.37 | $399.31 | $1,573.99 | $2.40 | $14,965 | $410.00 |
| optional | `anthropic/claude-opus-5.5` (anthropic) | Stage 1 (public qualification) | $1.86 | $3.08 | $11.52 | $9.51 | $118 | $15.00 |
| optional | `anthropic/claude-opus-5.5` (anthropic) | Calibration | $71.09 | $117.10 | $419.73 | $1.68 | $4,257 | $120.00 |
| optional | `anthropic/claude-opus-5.5` (anthropic) | Held-out evaluation | $355.46 | $585.51 | $2,098.66 | $3.36 | $21,285 | $590.00 |

### Totals per lineup

| Lineup | Models | Stage | Expected | Conservative | If caching fails | Sum of recommended limits | Interruption allowance |
|---|---:|---|---:|---:|---:|---:|---:|
| minimum | 3 | Stage 1 (public qualification) | $1 | $2 | $9 | $12 | $8 |
| minimum | 3 | Calibration | $57 | $94 | $346 | $97 | $1 |
| minimum | 3 | Held-out evaluation | $287 | $472 | $1,728 | $485 | $3 |
| minimum | 3 | All three stages | $346 | $569 | $2,083 | $594 | $12 |
| preferred | 5 | Stage 1 (public qualification) | $2 | $4 | $15 | $20 | $13 |
| preferred | 5 | Calibration | $88 | $153 | $556 | $162 | $2 |
| preferred | 5 | Held-out evaluation | $441 | $764 | $2,782 | $790 | $5 |
| preferred | 5 | All three stages | $532 | $920 | $3,354 | $972 | $20 |
| optional | 13 | Stage 1 (public qualification) | $11 | $19 | $73 | $98 | $61 |
| optional | 13 | Calibration | $434 | $729 | $2,669 | $764 | $11 |
| optional | 13 | Held-out evaluation | $2,170 | $3,644 | $13,345 | $3,720 | $22 |
| optional | 13 | All three stages | $2,616 | $4,392 | $16,087 | $4,582 | $93 |

Preferred includes the minimum lineup; optional includes both.
