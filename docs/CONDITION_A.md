# Condition A (search): implementation and operator guide

- **Decisions:** [ADR-0006](../decisions/ADR-0006.md).
- **Design record:** [proposal, revision 2](design/CONDITION-A-PROPOSAL.md).
- **v0.2:** the same runtime under the v0.2 protocol: `strict-and-v2`, a 50-call cap, `tables-v1` tool results,
  and token, context and time floors for profiles. See [ADR-0007](../decisions/ADR-0007.md) (A1–A3),
  [v02/BUDGETS.md](v02/BUDGETS.md) and [v02/RECORD_FORMAT.md](v02/RECORD_FORMAT.md).
- **Status:** implemented and verified offline. **No model has been run in Condition A, and no paid inference is
  authorized.** Models, endpoints, inference-profile values and spending limits await separate approval.

**Transparency.** RevenueScope v0.1.1 is a small, public test set: 22–35 visible records per world, with published
answer keys. On it, Condition A measures whether an agent assembles the evidence it needs through tools and applies the
objective. It does **not** measure challenging large-scale or sparse information retrieval. An agent can retrieve almost
an entire world within the 30-call budget; that is valid behavior, measured as selectivity, never penalized.

## 1. Architecture

```
matched plan (JSON) ──► matched.py: validate, seeded schedule, manifest (protocol + hashes)
        │
        ├─► local, the only paid path (ADR-0007 A10): runner.execute (approved plan + bound ledger, one
        │   exclusive execution) ──► claimed attempts, transcript then row ──► export_batch (receipt)
        │   unpaid verification plans only: run_matched_batch(client_factory)
        │
        └─► matched_bundle.py ──► Valkyrie bundle (agent + one dataset per model; visible files only)
                                     │   [simulated profiles only: paid managed execution is disabled (A9.4, A10)]
                                     ▼
                              matched_agent.py (one cell per sandbox)
                                     │   A: agent_loop.py + tools.py + search.py  │  B/C: one request
                                     ▼
                              download ──► matched_collect.py (verifies every cell; replays every A trace)
                                     ▼
       matched_grader_input.py ──► frozen grader (revenuescope.grading, unchanged) ──► scores
                                     ▼
       diagnostics/attribution.py (failure categories, retrieval metrics) ── beside the scores, never changing them
                                     ▼
       results/registry.json + artifacts verify (D17) + scripts/reproduce.sh (replay, re-grade, reachability)
```

**Model-facing code** (`revenuescope/runner/`) never imports grading, solver, validator, analysis or diagnostics code,
and never names private files. `tests/runner/test_model_facing_isolation.py` enforces this.

| Module | Role |
|---|---|
| `search.py` | `strict-and-v1`. Every query token must match; title, text and field values are indexed; results in ID order, 10 per page, at most 50. |
| `tools.py` | The five tools, their fixed schemas, the environment card, and `ToolEnvironment`, which applies the accounting policy (§2). |
| `inference.py` | `InferenceProfile`: one per model, identical in A, B and C; hashed; no credentials. |
| `tool_client.py` | OpenAI-compatible Chat Completions with native tools. The transport is injectable, so tests need no network. |
| `agent_loop.py` | The harness-owned A loop: reminder rule, caps, status mapping, raw rows in the run contract, transcripts. |
| `matched.py`, `matched_grader_input.py` | Plans, schedules, offline batches, export and grader input. |
| `matched_bundle.py`, `matched_agent.py`, `matched_collect.py` | The Valkyrie path. |
| `replay.py`, `scripted.py` | Deterministic trace replay and scripted agents. |
| `diagnostics/reachability.py` | The D2 acceptance test (a dataset property, kept apart from model results). |
| `diagnostics/attribution.py` | Observable failure categories and A retrieval metrics. |
| `diagnostics/worlds.py` | Shared world view and the look-alike classification. |

## 2. Tools and accounting (ADR-0006, D5/D7/D8)

The five tools are `search_crm`, `search_slack`, `search_finance` (`query`, optional `cursor`), `get_record` (`app`,
`record_id`) and `submit_answer` (`answer`).

- **Retrieval budget (30; 50 in v0.2).** Every search or `get_record` call that reaches the dispatcher counts one by one,
  including repeated identical calls, malformed or schema-invalid arguments, unknown tools, and each call of a parallel
  batch. After the cap, every call other than `submit_answer` that reaches the dispatcher is logged as `over_budget`
  and not executed (ADR-0007 A8.6). This is the *retrieval* budget, counted in calls. It is separate from billable
  inference, which is counted in tokens and dollars by the spending guard (A7.3, A9.3). Calls the client rejects before
  dispatch (A8.7) never reach the dispatcher and are not charged to the retrieval budget.
- **Submission (3 attempts).** Counted separately and **always available**, including after the retrieval budget is
  spent.
- **After acceptance.** Every call returns `already_submitted`.
- **Malformed tool calls (ADR-0007 A8.7, runner change).** A response with a tool call whose function name is
  missing, null, empty, not a string, or not a valid function name (`[A-Za-z0-9_-]{1,64}`) is not dispatched. No call
  of that turn runs, and nothing is charged. The attempt ends as `provider_error` with the code `malformed_tool_call`
  and is re-attempted once (D10), because the response cannot show whether the model or the provider produced it.
  The malformed entries and response metadata are kept in the transcript only. A well-formed name of a tool that does
  not exist is still the model's call: it is charged as `unknown_tool` and the run continues. A revised table is
  proposed, not adopted ([A9_MALFORMED_POLICY_PROPOSAL.md](v02/A9_MALFORMED_POLICY_PROPOSAL.md)).
- **Paid execution (ADR-0007 A9).** Paid cells run only locally, through the runner-built spending guard bound to one
  ledger per batch. Managed (Valkyrie) execution against a real provider is disabled. Official evaluation results come
  only from `revenuescope.analysis.official`.
- **Other limits:**
  - turns: at most 40;
  - cumulative tokens: per profile;
  - wall clock: per profile;
  - one reminder after a turn without a tool call, then `invalid_output`.
- **Feedback.** Tool results contain only visible records and schema-level errors, never correctness signals.

## 3. Offline verification (free; no model calls)

```bash
REVENUESCOPE_DATA_ROOT=$PWD REVENUESCOPE_EXPORT_ROOT=$PWD uv run --locked python -m pytest -q -rs   # full suite
uv run --locked python -m revenuescope.diagnostics.reachability --root .                            # D2 acceptance
uv run --locked python -m revenuescope.runner.matched --plan plan.json --dataset-root . --batch-id x --dry-run
uv run --locked python -m revenuescope.runner.matched_bundle --plan plan.json --dataset-root . \
    --dataset-commit "$(git rev-parse HEAD)" --batch-id x --output /tmp/bundle --secret <valkyrie-secret>
valk dataset check /tmp/bundle/datasets/<model-slug>        # Valkyrie's local check; uploads nothing
bash scripts/reproduce.sh                                   # 7 steps, every historical result byte-identical
```

`tests/integration/test_condition_a_pipeline.py` is the final unpaid verification gate. It runs the complete pipeline
for 2 simulated models × 3 Helix pilot tasks × A/B/C × 3 repetitions (54 cells) at the HTTP-response level:

- build the bundle, run every cell through the bundled agent, collect with A-trace replay;
- grade with the frozen grader, attribute, verify the registry and replay;
- re-execute to check determinism, and reject a forged cell.

## 4. Example: one complete Condition A execution

This is a scripted model through the bundled agent, using the simulated endpoint from the integration test. Task:
`pilot_helix_001_t02` (Helix Holdings group, direct open pipeline as of 2026-10-01). The prompt is the ADR-0005 v2
response block, the A tool sentences, the environment card and the objective.

| Turn | Call | Result (record IDs) |
|---:|---|---|
| 1 | `search_crm {"query": "Helix"}` | `crm:acct_hdx`, `crm:acct_hhd`, `crm:acct_hhp`, `crm:opp_2101`, `crm:opp_2104`, `crm:opp_2107` |
| 2 | `search_finance {"query": "Helix"}` | `finance:le_01`, `le_02`, `le_03`, `le_05`, `own_01`, `own_02`, `rsl_01` |
| 3 | `search_finance {"query": "le_04"}` | `finance:qte_12`, `qte_15`, `qte_16`, `rsl_01` |
| 4 | `get_record {"app": "crm", "record_id": "crm:opp_2102"}` | `crm:opp_2102` |
| 5 | `search_crm {"query": "acct_nbs"}` | `crm:opp_2102`, `crm:opp_2105`, `crm:opp_2106` |
| 6 | `search_finance {"query": "le_03"}` | `finance:own_02`, `qte_12`, `qte_13`, `rsl_01` |
| 7 | `get_record {"app": "crm", "record_id": "crm:opp_2103"}` | `crm:opp_2103` |
| 8 | `submit_answer {...}` with `crm:opp_2101` and `crm:opp_2103`, 19,000,000 cents, and the required ownership relationships | accepted |

- **Raw row:** status `completed`; 8 tool calls (7 retrieval, 1 submission); about 20,800 input tokens over 8 turns.
- **Frozen grader:** `exact_scope=true`, `strict_success=true`, `evidence_complete=true`,
  `required_relationship_recall=1.0`, `factual_relationship_precision=1.0`.
- **Attribution:** `success`. Retrieval metrics: 7 calls, 21 of 35 records retrieved (60%), in-scope retrieval 1.0,
  task-relevant coverage 1.0, no unreferenced fetches.
- **Unrelated retrieved:** `crm:acct_hhp`, `crm:opp_2104`, `finance:le_05`. Turn 1's search for "Helix" surfaced the
  look-alike Helix Health Partners, and the answer correctly left it out.

## 5. Proposed paid calibration (needs separate approval; ADR-0006, D15/D16)

**Purpose:** fix each model's inference profile (D16) and verify tool calling, truncation and cost, using **dev and
pilot tasks only**. Settings are chosen from usage and truncation signals, **never from accuracy, and never from
held-out outputs**.

1. **Free preparation.**
   - Confirm in the provider documentation that the endpoint supports native tool calling, and whether reasoning content
     must be returned between turns.
   - Write a candidate profile.
   - Run the dry run, build the bundle, run `valk dataset check`, and run the unit tests for the provider adapter.
2. **Qualification (paid, smallest).**
   - Atlas dev: 3 tasks × A/B/C × 1 repetition = **9 cells per model**.
   - Pass if every cell completes without `provider_error`, tool calls parse, and no response truncates.
   - A model that cannot use native tools is excluded from matched comparisons (D9), and the exclusion is reported.
3. **Calibration (paid, small).**
   - Pilot: 9 tasks × A/B/C × 1 repetition = **27 cells per model**.
   - Fix the profile values from usage only:

     | Setting | Rule |
     |---|---|
     | Per-response output limit | at least 1.5 × the largest observed response |
     | Cumulative-token cap | at least 2 × the largest observed A run |
     | Run wall-clock limit | at least 2 × the slowest A run, within Valkyrie's sandbox limit |

   - Calibration batches are registered as `calibration`, excluded from results.
4. **Freeze** (A10): profiles, hashes, schedule seed and the pre-registered analysis plan, under the tag
   `eval-freeze-a1`.
5. **Evaluation** (A11, separate approval): 24 held-out tasks × A/B/C × 3 repetitions = **216 cells per model**.

**Information needed to estimate cost**, per model:
- list prices for input, cached-input and output tokens, and how reasoning tokens are billed;
- provider or gateway fees and minimums (for example Modal container minimums);
- Valkyrie sandbox charges per cell or minute;
- rate limits and allowed concurrency;
- the approved spending cap.

**Measured token sizes on v0.1.1** (held-out, estimated as characters ÷ 4):

| Request | Tokens |
|---|---|
| B prompt | about 2,500–3,400 (median 3,000) |
| C prompt | about 2,700–3,400 (median 3,000) |
| A first request (prompt and tool definitions) | about 1,500–1,700 |
| A cumulative input, targeted route of one call per turn | about 12,000–60,000 (median 28,000) |

An A run that spends all 30 calls one per turn could reach roughly 150,000 input tokens. Output tokens are
model-specific. On the Helix pilot task in B, the stored diagnostics show about 700 output tokens for DeepSeek V4.1
Flash, 5,000–6,000 for GLM-5.4 and 11,775 for Kimi K3.1 Pro. Reasoning models therefore make A's output cost scale with
the number of turns.

Rough input volume per model for the evaluation:
- A: 72 runs × about 28,000;
- B and C: 144 runs × about 3,000;
- about 2.4 million input tokens in total (median case), and up to about 11 million if agents use most of their budget
  one call at a time.

## 6. Infrastructure re-attempts on Valkyrie (ADR-0006, D10)

**Eligible, exactly once:**
- a `provider_error` row (a provider failure or a per-request timeout);
- a `harness_error` row (the agent records any unexpected exception this way);
- a cell that produced no artifact at all.

**Never re-attempted:** model outcomes (`completed`, including wrong answers, `invalid_output`, `budget_exhausted`,
`timeout`).

```bash
python -m revenuescope.runner.matched_retry plan   --bundle B --batch C            # eligible cells, and why others are not
python -m revenuescope.runner.matched_retry bundle --bundle B --batch C --dataset-root . --output R
#   run R on Valkyrie (paid; needs approval), then collect it with matched_collect into RC
python -m revenuescope.runner.matched_retry merge  --batch C --retry-batch RC --output M
```

- **The retry bundle** copies the original cells, changing only `attempt_index` to 1, and refuses to build on different
  runner source or a different dataset commit.
- **Merging** rejects any re-attempt for a cell that is not an infrastructure failure, and keeps every original attempt.
- **Grading:** the grader input grades each cell's terminal attempt.
- **Registry:** `artifacts verify` rejects a second re-attempt, a re-attempt after a model outcome, and a re-attempt
  without its original. A lone re-attempt is allowed only when the original is recorded as missing.

## 7. Limitations and risks

- **Small worlds** (22–35 records). A does not test retrieval under scarcity, and the A−B difference reflects working
  through tools. Larger worlds are deferred until A is verified (ADR-0006).
- **Public answer keys.** Future models may have seen them; this affects all conditions.
- **One search design.** A second policy as a sensitivity experiment is deferred.
- **Simulated verification only.** Real providers may differ in tool-call formats, parallel-call support, reasoning
  content handling and usage reporting. The adapters are covered by unit tests against the documented format; each
  endpoint must still pass the paid qualification step.
- **Attribution limits.** Categories rest on observable evidence. When relationships are not reported, the category is
  "indeterminate or multiple" by design.
- **Infrastructure re-attempts** (D10) are implemented for offline and Valkyrie batches (§7).
