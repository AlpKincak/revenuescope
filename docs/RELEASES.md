# Releases

## Unreleased: repository consolidation (2026-12-16)

The work after the hackathon, merged with merge commits so every contributor's commits and authorship are kept. No
dataset, gold key, task definition, scoring rule, grader or stated conclusion changed, and no new model run was made.

- **This repository is the primary one.** The Cornell GitHub Enterprise repository is kept as an archive and receives
  no further changes. Tag `v0.1-hackathon` was published to this repository.
- **#1 Full CI.** CI sets the data roots so no test skips silently, lists any skip (`-rs`), and runs
  `scripts/reproduce.sh` on every push and pull request.
- **#2 Runner records (Layla).** Layla's seven commits add:
  - the hosted held-out run record and its offline replay check;
  - the GLM-5.4 and Kimi K3.1 Pro held-out records;
  - the 8,192- and 16,384-token diagnostics;
  - the opt-in Vercel AI Gateway runner and the GPT-5 mini records.
- **#3 Review records.** The REVIEW-01 blind-solve and defect review, frozen before any model run. Its one open item
  (Cobalt t03/R4) had already been resolved in dataset v0.1.1, before any model run: see ADR-0002, "Post-pin
  incident 1". The handoff predates that fix. (These notes first called the item open; corrected below.)
- **#4 Stored artifacts and registry.** The RUN-04 batches are published. Every result is registered, with its category,
  settings and hashes, in `results/registry.json`, which `python -m revenuescope.data.artifacts verify` and
  `scripts/reproduce.sh` check.
  - The GLM and Kimi held-out batches are **incomplete**: all runs truncated at 2,048 tokens. They are run status only and
    not comparative results.
  - The six cap probes are **diagnostic** and the Gateway check is **smoke**; all are excluded from results.
  - GPT-5 mini stays **supplementary**, with its deviations listed.
  - **Redaction:** six GLM/Kimi manifests are published with `provider_endpoint` redacted, because it named an unpublished
    endpoint in a former contributor's workspace. Each redaction is recorded with the original's SHA-256, and the batches
    re-grade byte for byte. See `results/README.md`.
  - **Not published:** a third-party price-list snapshot from the handoff.
- **#5 Runner endpoint configuration.** `managed_bundle` takes its model endpoint from `--base-url` or
  `REVENUESCOPE_PROVIDER_BASE_URL` instead of a hard-coded Modal URL. Manifests record the endpoint as before, and
  continuing from a calibration still requires its recorded endpoint.
- **#6 Documentation and hygiene:**
  - current documentation contains no absolute local paths, NetIDs or private infrastructure endpoints; Git history is
    unchanged;
  - the README and dataset card state that the answer keys are public and the benchmark is a public test set;
  - the README no longer claims that the hackathon's Valkyrie starter (`my-agent`, the pinned mini-SWE-agent source,
    `run-eval.sh`, setup scripts) is included, since it never was, and documents the live-run entry points that are;
  - banners mark the write-up, demo script and status page as hackathon-time documents;
  - added these release notes and `handoffs/README.md`.
- **Tests:** 251 pass with the data roots set, none skipped. That is 224 at `v0.1-hackathon`, plus 1 runner, 14 registry
  and 12 endpoint-configuration tests.
- **Branch protection on `main`** (applied after this merge): pull requests and the CI check `test` are required, and branches must be up to date.
  Force-pushes and deletion are blocked, and conversations must be resolved. Only merge commits are allowed.

- **Condition A protocol approved (ADR-0006):** conjunctive search, route-based reachability acceptance, a 30-call
  retrieval budget, native function calling, three repetitions, comparable A/B/C runs, per-model inference profiles
  and observable failure attribution. The dataset is described as a small public test set. Models and spending remain
  to be approved; no paid inference is authorized.
- **#9 Condition A runtime:**
  - `strict-and-v1` search, the five tools and ADR-0006 accounting (30 retrieval calls; submission always available);
  - per-model inference profiles and a tool-calling client;
  - the agent loop, writing raw rows the frozen grader reads unchanged plus full transcripts;
  - scripted agents and deterministic trace replay;
  - matched A/B/C plans with seeded, interleaved schedules, and grader input. Matched B/C prompts equal all 48
    historical held-out prompts.
- **#10 Condition A diagnostics:**
  - the reachability acceptance test on all 36 tasks (longest routes 10/13/6 calls; the budget rule gives 30);
  - observable failure attribution and retrieval metrics, outside the frozen grader;
  - matched-batch verification in `artifacts verify`;
  - a new reachability step in `reproduce.sh`.
- **#11 Valkyrie path and verification gate:**
  - bundle builder (visible files only; one dataset per model; `valk dataset check` passes), cell agent and
    verifying collector (replays every A trace);
  - an end-to-end offline test of 54 cells across two simulated models, A/B/C and three repetitions;
  - operator guide `docs/CONDITION_A.md`.
  - No model has been run in Condition A; no paid inference is authorized.
- **v0.2 approved (ADR-0007):**
  - a separately versioned expansion: 60 confidential evaluation, 12 calibration and 12 public development tasks;
  - five families, and difficulty 8/12/20/20;
  - `strict-and-v2` search without the 50-result limit;
  - a route-based budget rule;
  - confidential storage with a commitment and release policy.
  - Semantics boundaries are documented before any generation (`docs/v02/SEMANTICS.md`).
  - v0.1.1 stays frozen as the public legacy benchmark. No paid inference is authorized.
- **v0.2 infrastructure (#14, #15 and this change):**
  - dataset-versioned Condition A protocol (`strict-and-v2`, cap 40 provisional until freeze);
  - the generator, validation suite and four public development worlds (`docs/v02/GENERATOR.md`);
  - the pre-registered analysis protocol with world-clustered inference (`docs/v02/ANALYSIS.md`,
    `revenuescope/analysis/inference.py`);
  - confidentiality, freeze and commitment procedures with an encrypted backup script (`docs/v02/CONFIDENTIALITY.md`);
  - review status and the stratified human review plan (`docs/v02/REVIEW.md`);
  - measured context and cost estimates (`docs/v02/COSTS.md`).
- **v0.2 freeze candidate:**
  - generator fixes: `date_basis` derived from the rule (Pinemoor, Estuary and Corvane t03 now say `at_creation`);
    unrelated background edges kept out of keys (two background replacements had entered Pinemoor's evidence);
  - the core lint;
  - the aggregates-only commitment tool;
  - the protocol cap moved to the P-7 candidate value of 50;
  - 24 confidential worlds built, validated and backed up privately; the commitment was held until the world-size
    decision (now frozen, below).
- **v0.2 frozen (ADR-0007, amendments A1–A6):**
  - **Record format:** the `tables-v1` record format for A's tool results and the B and C prompts. It is lossless,
    checked by deterministic tests, and makes B about 45% and C about 53% smaller. v0.1.1 keeps its rendering byte
    for byte.
  - **World size:** the about-1,160-record worlds are kept. The largest B prompt is 88.7k tokens under o200k,
    measured with local tokenizers.
  - **Limits:**
    - the 50-call cap is final;
    - per-tokenizer request maxima and profile floors are published: cumulative input 3.5M tokens per A run, output
      16,384 per request, a declared context window, and a wall clock of at least 60 × the request timeout;
    - a context guard ends A runs before an oversized request (`docs/v02/BUDGETS.md`).
  - **Freeze:**
    - the commitment is published in `datasets/v0.2/COMMITMENT.md` and `datasets/v0.2/freeze.json`, together with the
      protocol and development hashes;
    - tests fail if the protocol or the development set changes;
    - provenance: the confidential worlds were authored with Claude, and contamination risk is stated.
  - **Review and plans:**
    - stratified review sample and blind packets prepared inside the confidential store;
    - check 8 (table parity);
    - measured cost estimates and the staged Phase 4 calibration plan (`docs/v02/CALIBRATION_PLAN.md`).
  - No paid inference has run.
- **Phase 4 provider selection and qualification tooling (ADR-0007, amendment A7):**
  - provider inventory, a 13-model shortlist over 8 families with pinned providers and list prices, dollar forecasts
    (`docs/v02/provider_costs.py`) and a per-provider confidentiality assessment (`docs/v02/PROVIDERS.md`);
  - profiles pin one gateway provider and may set only caching, zero data retention and no prompt training; each turn
    records the generation ID and serving provider;
  - a pre-call spending guard (`revenuescope/runner/spend.py`): worst-case reservation per request, a shared
    file-locked ledger with per-model shares, conservative settlement, and a halt on refusal;
  - the public-only Stage 1 driver (`revenuescope/runner/qualify.py`) and its plan (`configs/v02-stage1.plan.json`),
    tested against simulated endpoints;
  - no request was sent to any provider; Stage 1 waits for a verified credit balance.
- **Reporting corrections after the R0 audit (ADR-0007, amendment A8):**
  - the evidence-complete rate uses the frozen grader's `evidence_complete`. It had read a field attribution never
    emits and printed 0%. Task-relevant completeness is reported separately;
  - one eligibility rule for every estimate (infrastructure excluded); calls per exact success uses the registered
    divisor;
  - task-weighted section 3 estimates with world-clustered intervals;
  - reconciliation of every scheduled cell against the batch manifest; the grader input enforces D10 and lists cells
    without attempts;
  - tool-call accounting re-checked: ADR-0006 and the runtime agree, and regression tests pin the v0.2 settings;
  - malformed tool calls (missing, null, empty, non-string or invalid function names) are one class, ended as
    ambiguous infrastructure failures with one re-attempt. Minimum evidence goes to the controlled-access transcript;
    ambiguous cases are counted, with a sensitivity analysis; the policy is frozen (`a8-tool-call-provenance-1`);
  - a spending-guard refusal interrupts the batch without creating an attempt; only outstanding cells resume;
  - evaluation results only from an authoritative, final, audited evaluation batch (`--evaluation`);
  - transcript schema 2; no dataset, key, protocol, grader or dispatcher change, and no stored result was affected.
- **Remediation after the independent A8 review (ADR-0007, amendment A9; not merged):**
  - official evaluation results only from an approved plan with a complete grid. The lineage is verified from plan to
    attempts to grader input, and the frozen grader is re-executed (`revenuescope.analysis.official`). The approvals
    registry is empty;
  - one durable spending ledger per batch, with audited raises, fail-closed billing discrepancies and per-turn
    attribution. Paid managed execution is disabled; spending is bounded by reported charges, not guaranteed zero;
  - the runner bundle is packaged from its computed import closure and tested in an isolated environment;
  - sanitized error codes, release projections and a release check on the exact artifact;
  - diagnostic completeness checks; snapshot exports; explicit pending states;
  - a malformed-response policy and statistical reporting rules are proposed for approval, not implemented.
- **Valkyrie infrastructure re-attempts (ADR-0006, D10):**
  - `matched_retry.py` plans, bundles and merges one re-attempt for provider and harness failures and missing cells;
    model outcomes are never retried, whether or not they are correct;
  - the agent records unexpected exceptions as `harness_error`;
  - the collector honors attempt indexes;
  - `artifacts verify` enforces the re-attempt rule;
  - simulated end-to-end tests cover every failure kind.
- **Housekeeping (after #6):**
  - corrected the standalone dataset test count in `docs/DATASET.md` (it said 24; there were 28 at the tag and 43 now);
  - corrected the #3 entry above: the Cobalt t03/R4 item was resolved in dataset v0.1.1, not left open;
  - `results/registry.json` lists the withheld price list under `withheld`, and `artifacts verify` (run by CI and
    `reproduce.sh`) fails if that file appears anywhere under `results/`, by name or by content.

## v0.1-hackathon — 2026-12-05
Tag `v0.1-hackathon` points to commit `873c21f`, the state of this repository at the hackathon deadline
(18:00 ET, 2026-12-05). The tag was created on 2026-12-07 and published on 2026-12-16, without changing any commit.

**Contents**
- **Dataset v0.1.1** (tag `dataset-candidate-v0.1.1`):
  - 33 scored tasks in 11 fictional worlds (3 pilot, 8 held-out) plus the Atlas development fixture;
  - every hand-written key is reproduced by the reference solver.
- **Grader:** deterministic, frozen at `6937432`, no model judge.
- **Runner:** conditions A, B and C implemented, Modal and Valkyrie packaging. Condition A was never run.
- **Stored results**, each re-graded byte for byte by `bash scripts/reproduce.sh`:
  - `results/adr0005-pilot-18`: pilot, DeepSeek V4.1 Flash, B and C, prompt v1;
  - `results/adr0005-heldout-v011-v2-bc`: held-out, DeepSeek V4.1 Flash, B and C, prompt v2, the headline batch;
  - `results/vercel-gpt5mini-heldout-b`: held-out, GPT-5 mini, B only, different settings.
- **Write-up and report:** `docs/WRITEUP.md` (as submitted) and `docs/REPORT.md`.

**Results as submitted**

Held-out exact record set:
| Model | Condition | Exact record set |
|---|---|---:|
| DeepSeek V4.1 Flash | B (all raw records) | 12/24 |
| DeepSeek V4.1 Flash | C (fact sheet) | 11/24 |
| GPT-5 mini | B, 8,192-token cap, provider-default temperature | 12/24 |

- DeepSeek temporal tasks: 3/9 in B and 1/9 in C.
- GPT-5 mini had the correct total on 23/24 tasks.
- GLM-5.4 and Kimi K3.1 Pro returned no usable output at the matched 2,048-token cap. Their raw outputs were not part of this release; they were added later as incomplete runs (#4).

**Known limitations at release**
- One fully matched model.
- Condition A never run.
- One run per cell.
- Small synthetic dataset.
- No human or practitioner validation.
- Answer keys published with the data.
- No license.
