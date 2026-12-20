# v0.2 execution budgets and what happens at each limit (ADR-0007, amendment A3)

Every limit below is fixed before any model runs. Each is either in `datasets/v0.2/protocol.json`, the same for
every model, or in a model's inference profile, checked against the protocol's floors when a plan is loaded
(`revenuescope.runner.matched.check_token_budgets`).

Kinds of limit, never merged:
- per-request context windows;
- cumulative input tokens over a whole Condition A run;
- output tokens, reasoning included;
- time;
- money.

## The limits

| Limit | Value | Where | When it is reached | Result category |
|---|---|---|---|---|
| Retrieval calls (A) | **50** per run | protocol (P-7) | Further `search_*`/`get_record` calls are not executed or counted and return `tool_budget_exhausted`; `submit_answer` stays available and the run continues (ADR-0006, D7). Clarified by ADR-0007 A8.6: before the cap, unknown tools and malformed calls count against it without being executed; after it, every call other than `submit_answer`, whatever its name or arguments, returns `tool_budget_exhausted` and is neither executed nor counted | none by itself |
| Submission attempts (A) | 3 | protocol | Three schema rejections without acceptance end the run | `invalid_output` (failure) |
| Turns (A) | 60 (cap + 10) | protocol | The run ends | `budget_exhausted` (failure) |
| Context window, per request | the model's window (`context_window_tokens`, required in v0.2) | profile, checked against the protocol | **Plan time:** a profile whose window cannot hold the largest v0.2 request plus 1,000 tokens plus its `max_output_tokens` is refused. **Run time (A):** the loop estimates the next request from the provider's count for the previous one and ends the run before sending a request that would not fit. **B/C:** the plan check makes this impossible for a measured tokenizer. A provider rejection is still possible for an unmeasured one; that disqualifies the profile for that condition (calibration stop rule). Prompts are never truncated. | A: `budget_exhausted` (failure); B/C: profile disqualified, never a silent exclusion |
| Cumulative input tokens (A) | at least **3,500,000** (`cumulative_input_token_cap`) | profile, protocol floor | The run ends after the turn that crosses it | `budget_exhausted` (failure) |
| Cumulative input + output (A, ADR-0006) | at least the input cap + 60 × `max_output_tokens` | profile | Cannot bind before the input cap | `budget_exhausted` |
| Output per request, reasoning included | at least **16,384** (`max_output_tokens`) | profile, protocol floor | **B/C:** a truncated answer. **A:** a truncated turn without a tool call ends the run; a turn with tool calls continues. | `invalid_output` (failure) |
| Request time | `request_timeout_seconds` | profile | The request fails | `provider_error` (infrastructure; one D10 re-attempt) |
| Run time (A) | at least 60 × `request_timeout_seconds` | profile, checked | The run ends; with the floor this needs nearly every request to approach its own timeout | `timeout` (failure) |
| Money | the approved budget for a batch, and optionally each model's share | the pre-call spending guard (`revenuescope/runner/spend.py`, ADR-0007 A7), the gateway key's budget as a second soft layer, and the approval (P-11) | Before each request the guard reserves its worst-case cost. A request that would not fit is not sent. Corrected by ADR-0007 A8.9: the refusal is an interruption, not an attempt. No raw row is written, so it never becomes `provider_error` and never uses the cell's single re-attempt. The refusal is logged in `interruptions.jsonl`, the batch stops, and completed outcomes stay. After a new approval, only outstanding cells resume, under the same stored manifest (an A run cut off mid-way restarts from its first turn). Until then the batch is incomplete and cannot be reported as evaluation results. Never a selective rerun. ADR-0007 A9: the batch is bound to one ledger (a resume with another ledger is refused); a higher limit is an audited `raise` on the same ledger; a reported charge always counts; a charge above its reservation or the profile's prices halts the ledger until an audited resolution; every charge is tied to its batch, run, attempt and turn. The gateway key's budget stays a soft second layer. This bounds spending by reported charges and prices; it is not an absolute guarantee of zero out-of-pocket cost. ADR-0007 A11: every paid request spends from its approval's one ledger, which carries exactly the approved aggregate and per-model caps (no option, output directory or restart can change them); ADR-0007 A10: every paid batch runs only through `runner.execute`; a discrepancy halts atomically with its charge; known gateway charges are reconciled before further paid activity; one execution at a time; an uncertain attempt halts for audited reconciliation. Details: [PROVIDERS.md](PROVIDERS.md), section 4; dollar plan: [BUDGET_AND_MODELS.md](BUDGET_AND_MODELS.md). | batch incomplete |

**Basis of the values** (`token_budgets.basis` in the protocol; measurements in
[RECORD_FORMAT.md](RECORD_FORMAT.md)):

- **Context.** The largest request of each condition was measured on every v0.2 world with six local tokenizers. B
  is the binding one: 88.7k (o200k) to 114.0k (Mistral-Nemo) tokens. A full 50-call answer-unaware sweep ends with a
  request of 64k–80k.
  - A profile names its `prompt_tokenizer` when it matches a measured one.
  - Otherwise the check uses the largest measured value plus 10%: B 125.4k, so a window of at least about 143k with
    16,384 output tokens.
- **Cumulative input.** A broad 50-call sweep with one call per turn uses at most 2.26M input tokens (o200k) to
  2.80M (Mistral-Nemo) over its 60 requests. The floor of 3.5M allows turns 1.25 × the largest measured turn, so a
  legitimate run can always use all 50 calls.
  - Runs that only ever page the very largest records can exceed it (up to about 7.6M), and would exceed a 128k
    window first.
  - Profiles that send reasoning back to the provider each turn (`return_reasoning`) need about 0.17M more per 100
    tokens of carried reasoning per turn.
- **The previous proposal of 1.1M** came from characters ÷ 4 and would have ended broad runs near call 30. It is
  withdrawn.
- **Output.** In v0.1, reasoning models (GLM-5.4, Kimi K3.1 Pro) hit a 2,048-token limit on every task. They returned
  valid JSON at 8,192–16,384 in single-task diagnostics. v0.2 prompts are longer, so the floor is the upper value.

**Infrastructure versus failure:**
- Only `provider_error` and `harness_error` are infrastructure: excluded from scoring and re-attempted once (ADR-0006,
  D10).
- Every limit that measures the model's own use of resources counts as a failure in every metric.
- The context guard exists so that a deterministic, model-caused overflow in A is never mistaken for infrastructure.
