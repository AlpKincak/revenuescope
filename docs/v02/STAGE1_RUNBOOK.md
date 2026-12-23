# Stage 1 runbook: public qualification (ADR-0007 A11)

**Status:** the A13 code was independently confirmed on 2026-12-23 (commit `9aed3ba`). Use this only with the approvals
in step 1, and with someone available: a single timeout or server error stops the run until a person records a decision.
Nothing here is approved expenditure. The $12.50 lineup limit below is a **planning assumption**.

Stage 1 sends only the **public** development world `dev_corvane_001` (task `t01`, conditions A, B and C once) to three
pinned models. It checks operability, not accuracy, and measures tokens, caching and billing to replace the budget
estimates. No confidential data can reach a provider through this command: it refuses any dataset other than the
repository's `datasets/v0.2` and any split other than `dev`.

## 0. What the code enforces (no operator action can skip these)

- **Approval first.** Nothing is read or sent without a `stage1` approval of the exact plan file in
  `decisions/evaluation-approvals.json`, matching the running code, and `--authorization` equal to its reference.
- **One ledger, one cap (I1).** Every request, including each preflight, spends from the approval's one ledger
  (`~/.revenuescope/ledgers/<sha256(reference)>.jsonl`) with the approved aggregate cap and per-model caps. A new
  output directory, a restart or a second run cannot reset or widen them.
- **One execution (I2).** One process at a time (`~/.revenuescope/execution.lock`). Every request is reserved at its
  worst case before it is sent; a request that would cross a cap is not sent.
- **Activation once (A12).** The ledger is created only by the explicit `activate` step (section 3). Every run
  resumes it, and halts before sending anything if its journal is missing, shorter than its recorded history, or not
  the activated ledger.
- **Billing evidence for every request that may have been billed (A12, A13).** That includes failed preflights, failed
  attempts before a re-attempt, timeouts, dropped connections, server errors and requests a crash interrupted. Only
  refusals the gateway never bills (HTTP 400, 401, 402, 403, 404, 409, 413, 422, 429) are exempt. Until every such
  request has a provider charge or your recorded decision, the model cannot qualify, and no later model and no rerun
  sends anything. The check runs before each preflight and each model's three cells, not between the cells, so a model
  that is already running finishes its cells.
- **Fail closed (I2, I3).** An uncertain request, a billing discrepancy or missing billing evidence stops the run or
  prevents qualification until a person reconciles it (section 6).
- **Clean tree.** The run refuses uncommitted changes, so it records an exact code version.

## 1. Approvals needed before running (Alp)

1. **Policy (D1):** run Stage 1 under the current tool-call policy `a8-tool-call-provenance-1` (A8.7) with its P5
   check, as a public operability smoke ([A10_SCIENTIFIC_DECISIONS.md](A10_SCIENTIFIC_DECISIONS.md), D1).
2. **Profiles and routes** (`configs/v02-stage1.plan.json`, unchanged since Phase 4):

   | Model | Pinned provider | Settings |
   |---|---|---|
   | `deepseek/deepseek-v4.1-flash` | fireworks (US) | effort `high`, 32,768 output tokens (reasoning included), 600 s request timeout, 3.5M cumulative input cap |
   | `openai/gpt-6.1-terra` | openai (US) | as above |
   | `anthropic/claude-sonnet-5.5` | anthropic (US) | as above; `temperature: null` (the model rejects it) |

   Every request sets `providerOptions.gateway = {only: [provider], caching: "auto", zeroDataRetention: true,
   disallowPromptTraining: true}`.
3. **Data retention.** Stage 1 data is public. Per-request zero data retention (ZDR) needs purchased credits or a paid
   plan. If only free credits exist, every preflight fails at no cost. Decide in advance: obtain eligible credits, or
   drop `zeroDataRetention` for public data only. Dropping it is a new plan file and so a new approval, and it means
   confidential stages cannot have ZDR without eligible credits.
4. **Spending caps (planning assumption, from [BUDGET_AND_MODELS.md](BUDGET_AND_MODELS.md)):** aggregate **$12.50**;
   DeepSeek $1.00, GPT-6.1 Terra $4.00, Claude Sonnet 5.5 $7.50. The expected spend is about $1.50.
5. **Spending authorization reference:** a new string used only for this approval, for example
   `stage1-2026-12-alp`.

## 2. Gateway credit and key (Alp, in the browser)

1. Vercel dashboard → the team holding the credits → **AI Gateway**: note the balance. Click it and check that
   **Auto-reload is off**. Check the credit **type** (purchased, promotional or monthly free) and its **expiry**. Do
   not assume earlier credits remain.
2. **AI Gateway → Settings → Restrictions:** nothing enabled. **Settings → Billing:** note the payment method on file.
3. **AI Gateway → API Keys:** create a key for this project with an **API-key budget equal to the approved aggregate
   cap** ($12.50) and refresh period **none**. Save it readable only by you, without displaying it:
   `mkdir -p ~/.config/revenuescope && (umask 077; pbpaste > ~/.config/revenuescope/ai-gateway-key)`.

The command checks the balance through `GET /v1/credits` (free) and refuses to start if it is below the approval's
remaining cap.

## 3. Record the approval (an approved change)

```bash
uv run python -m revenuescope.runner.authority template --plan configs/v02-stage1.plan.json --stage stage1 \
  --authorization stage1-2026-12-alp --approved-by alp --approved-on 2026-12-20 --limit-usd 12.5 \
  --scope deepseek/deepseek-v4.1-flash=1 --scope openai/gpt-6.1-terra=4 --scope anthropic/claude-sonnet-5.5=7.5
```

This prints a validated entry pinned to the current plan file, runner, policy, grader and analysis settings. Add it to
`approvals` in `decisions/evaluation-approvals.json` and commit it. The runner and plan must not change afterwards:
any change makes the entry stale, and the run refuses it.

**Activate the ledger, once (A12):**

```bash
uv run python -m revenuescope.runner.authority activate --plan configs/v02-stage1.plan.json \
  --operator alp --note "Stage 1 approval stage1-2026-12-alp of <date>"
```

This creates the approval's ledger, its high-water mark and its activation record in `~/.revenuescope/ledgers/`.
Activation is refused if the authorization was already activated. **Never activate again**: if a later run reports a
missing or inconsistent ledger, follow section 6e.

**Back up the state with the outputs.** `~/.revenuescope/` and the output directory belong together. Back them up and
restore them together, never one without the other.

**Which commit runs.** Recommended: the merged main after the technical merge gate (confirmation, owner reviews, CI).
At minimum: the confirmed A13 commit with only the approval entry committed on top.

## 4. Offline checks (no request sent)

```bash
uv run python -m revenuescope.runner.authority status --plan configs/v02-stage1.plan.json
uv run python -m revenuescope.runner.qualify --plan configs/v02-stage1.plan.json --output ~/revenuescope-runs/stage1
```

Both show the approval's caps, whether the ledger is activated, its state, any paid responses still lacking billing
evidence (none yet), and the largest single reservations (preflight about $0.04 / $0.17 / $0.33).

## 5. Run

```bash
uv run python -m revenuescope.runner.qualify --plan configs/v02-stage1.plan.json \
  --output ~/revenuescope-runs/stage1 --authorization stage1-2026-12-alp --execute
```

**Sequence per model**, cheapest first (DeepSeek, Terra, Sonnet):
1. persist the schedule (before the first model, the run also looks up every charge that earlier runs left unresolved,
   for any model);
2. stop if any request under the authorization still lacks billing evidence;
3. claim and send the preflight, then reconcile its billing, whether it passed or failed;
4. run A, B and C (after the same billing check);
5. export an immutable snapshot;
6. replay A and grade with the frozen grader (pipeline check only);
7. reconcile the billing of every request of the batch, failed ones included;
8. evaluate the criteria.

The command prints the credits before and after, the ledger state and the qualification per model. The full local
report is `<output>/stage1-report.json` (restricted: it names runs).

**Monitoring** (another terminal, read-only):
- `authority status --plan configs/v02-stage1.plan.json`: committed and open dollars per model, requests, halt;
- the gateway dashboard's usage page.

**Automatic stops:**

| Event | What happens | Next step |
|---|---|---|
| A request would cross a cap | Not sent. The model's batch is interrupted; later models are skipped | Section 6c, or stop |
| A provider charge above the reservation or the profile's prices, or a gateway charge more than 5% above the settled amount | Booked and halted in one ledger event; nothing more is sent | Section 6b |
| An uncertain request: claimed but with no durable result, for example after a crash or Ctrl-C during a request | The run stops; the next run refuses to continue (an interruption between requests simply resumes) | Section 6a |
| A preflight fails for a non-spending reason (route, ZDR, key) | Its charge is reconciled; that model is skipped, and the next model runs only if that billing is evidenced | Investigate the route |
| A response has no generation record, or one without a charge | The model does not qualify (`billing_reconciled` false); no later model and no rerun sends anything | Section 6d, then 6f if the record never arrives |
| A request times out, loses its connection, gets a server error (5xx) or a truncated body | Booked at its worst case. No generation record can be looked up, so it blocks like the row above | Section 6f, then rerun |
| The ledger's journal is missing, shorter than its recorded history, or not the activated ledger | Halts before anything is sent | Section 6e |

## 6. Manual reconciliation (always audited: reviewer and note go into the ledger)

**Wait for the Stage 1 process to exit first.** Every recovery command takes the same exclusive execution lock and
refuses while an execution is active ("An execution is active"; nothing is changed). It also refuses a store that is
not bound to the named authorization's ledger.

**Which step first?** Rerun the same command and do what its message names, then rerun again. More than one step can be
needed, in either order. After a crash in model 2, for example, model 1 may stop first on the unresolved charge (6f), and
the uncertain attempt (6a) comes up on the next rerun.

| What you see | Step |
|---|---|
| "manual reconciliation required", or the run ended with a traceback (for example `IncompleteRead`, a response cut off part-way) | 6a, then 6f for the reservations it prints |
| "no verified provider charge" | 6d if the record may only be late, otherwise 6f |
| "halted by a billing discrepancy" | 6b |
| "history is missing or inconsistent", or `JSONDecodeError` | 6e |
| A preflight failed with a local disk error (`OSError`) | Free disk space and rerun; if its request had been sent, the rerun asks for 6f. That model stays failed in this output directory. Testing it again needs a new one, which repeats every model under the same cap |

**a. Uncertain attempt or preflight.** The error names the run, for example `p4-stage1-…/preflight` or
`p4-stage1-…/dev_corvane_001_t01/…/A/0`, and the attempt number. Check the gateway's records for that request, then:

```bash
uv run python -m revenuescope.runner.recovery attempt --authorization stage1-2026-12-alp \
  --store ~/revenuescope-runs/stage1/<batch>/store --batch <batch> --run <run> --attempt <n> \
  --decision discard --reviewer alp --note "<what the gateway shows>"
```

`discard` keeps every booked charge and lets the attempt run once more. `record` applies only when the attempt's row
and transcript are intact but its producer record is missing. The command prints `unresolved_billing`: the reservation
IDs of that attempt that still need a charge. Resolve each with section 6f before rerunning.

**b. Billing discrepancy.** Compare with the gateway's invoice or generation records, then:

```bash
uv run python -m revenuescope.runner.recovery discrepancy --authorization stage1-2026-12-alp \
  --reviewer alp --note "<invoice evidence>"
```

Nothing is removed: every settled and adjusted charge stays committed.

**c. Cap reached.** Either stop, or approve higher caps. Edit `limit_usd` and `scope_limits` in the committed approval
entry (an approved change), then rerun the same command. The ledger records an `amend` event; only outstanding cells
run, and nothing is resent.

**d. Delayed provider records.** Rerun the same command later, whichever model the record belongs to. The run looks up
every unresolved charge first; complete batches send nothing.

**e. Missing, inconsistent or unreadable ledger (A12).** A crash or a full disk does not cause this. It means files were
lost, replaced or rolled back, or that power failed in the middle of a write (`JSONDecodeError`). Stop. Do not edit the
ledger by hand, and **do not activate again once Stage 1 has ever run under this authorization, even if a message says
activation "stopped before its last step, with nothing spent"**: with an empty journal and the other files lost, the
code cannot know that. Activation is refused in most of these cases, but not when all the files are gone or empty. Restore `~/.revenuescope/` and the output
directory together from the same backup, then rerun. If the journal cannot be recovered, the authorization stays
blocked: obtain a new approval with a new spending authorization reference, whose cap accounts for the spending the
gateway dashboard shows under the old one.

**f. A charge that cannot be looked up.** This covers a provider record that never arrives, and every timeout, dropped
connection, 5xx or crashed request. `authority status` lists the requests still lacking billing evidence, with their
reservation IDs and what happened. Take the charge from the gateway dashboard and record it, or accept the booked amount
(for a failed request, its worst case) if no record exists:

```bash
uv run python -m revenuescope.runner.recovery billing --authorization stage1-2026-12-alp \
  --reservation <id> --usd <charge> --reviewer alp --note "<dashboard evidence>"
uv run python -m revenuescope.runner.recovery billing --authorization stage1-2026-12-alp \
  --reservation <id> --accept-booked --reviewer alp --note "<why no record exists>"
```

A recorded charge far above the booked amount halts the ledger like any other discrepancy (6b).

## 7. Qualification criteria (per model; accuracy is never a criterion)

A model qualifies only if every check is true:
- `preflight`;
- `all_cells_ran` (no infrastructure status);
- `usage_on_every_request`;
- `a_tool_calls_parsed_and_ended_honestly`;
- `no_malformed_tool_calls` (A8.7 P5, on every attempt);
- `bc_parseable_envelope`;
- `no_output_truncation`;
- `pinned_provider_only`;
- `replay_identical`;
- `graded_by_frozen_grader`;
- `batch_complete`;
- `billing_reconciled`.

A model that fails `no_malformed_tool_calls` is investigated before calibration.

## 8. After the run

1. **Replace the estimates with measured data:**
   `python docs/v02/a10_budget.py --stage1 ~/revenuescope-runs/stage1/stage1-report.json` gives, per model, the
   measured cache ratio, cost factors, calibration forecast and recommended calibration cap. Review any factor above 2
   or a caching-fails basis, and re-read catalog prices.
2. **Optional public summary** (a separate publication decision):
   `uv run python -m revenuescope.analysis.release --stage1 <output>/stage1-report.json --output <dir>/stage1-public.json --root datasets/v0.2`.
   This writes the strict, canonical projection and checks it.
3. **Report** to the review: qualified models, measured caching and costs, any reconciliation performed, and the
   proposed calibration lineup and caps.
4. Calibration needs its own decisions (D2, D3), providers, confidential-data approval and spending approval
   ([A11_REVIEW.md](A11_REVIEW.md), section 7).
