# Stored results

Every directory here is registered in [`registry.json`](registry.json) with its category, model and batch
identifiers, settings, Valkyrie run ID and the SHA-256 of every raw output, manifest, receipt and score file.
`python -m revenuescope.data.artifacts verify` checks the registry against the files, and `bash scripts/reproduce.sh`
runs that check before re-grading.

Raw outputs (`raw/raw.jsonl`), manifests, receipts, scores and audits are stored exactly as produced, with one
documented exception. Six manifests (the GLM-5.4 and Kimi K3.1 Pro batches) are published with their
`provider_endpoint` field **redacted**, because the original value is an unpublished endpoint in a former
contributor's Modal workspace. Each redaction is recorded in the registry with the field, the replacement text and the
original file's SHA-256. The inventory lists these batches as "manifest redacted", never as verbatim. Scores are
unaffected: no grading code reads that field, and the batches re-grade byte for byte. Their stored extraction audits
were produced from the originals and record the original hashes. `artifacts verify` rejects a redaction marker that
has no registry record. Any other correction goes in a note or in the registry, never in an artifact.

## Categories

| category | meaning | may appear in |
|---|---|---|
| **headline** | Matched protocol: prompt v2, dataset v0.1.1, 2,048 output tokens, temperature 0, no retries. | headline model comparisons |
| **pilot** | Pilot split under frozen prompt v1. | its own pilot table only |
| **supplementary** | Valid benchmark run whose settings deviate from the matched protocol (deviations listed in the registry). | its own table, labelled with its deviations; never pooled with or ranked against headline batches |
| **incomplete** | Ran under the matched protocol but produced no scorable output or omitted conditions. | run-status reporting only, never as model accuracy |
| **diagnostic** | Parameter probe outside the protocol, for example a raised output cap on one pilot task. | nowhere in results or comparisons |
| **smoke** | Pipeline or provider check. | nowhere in results |
| **calibration** | Pre-run calibration check. | nowhere in results |

## Inventory

| directory | category | model(s) | split | conditions | runs | max output tokens | temperature | dataset | Valkyrie run | stored as | in headline comparisons |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `adr0005-pilot-18` | pilot | deepseek-ai/DeepSeek-V4.1-Flash | pilot | B/C | 18 | 2048 | 0 | v0.1.0 | `9a204ac2` | verbatim | no |
| `adr0005-heldout-v011-v2-bc` | headline | deepseek-ai/DeepSeek-V4.1-Flash | heldout | B/C | 48 | 2048 | 0 | v0.1.1 | `544bb746` | verbatim | yes |
| `vercel-gpt5mini-heldout-b` | supplementary | openai/gpt-5-mini | heldout | B | 24 | 8192 | provider default | v0.1.1 | `86f03816` | verbatim | no |
| `adr0005-heldout-glm54-b` | incomplete | zai-org/GLM-5.4 | heldout | B | 24 | 2048 | 0 | v0.1.1 | `95793b76` | manifest redacted | no |
| `adr0005-heldout-kimi31-b` | incomplete | moonshotai/Kimi-K3.1-Pro | heldout | B | 24 | 2048 | 0 | v0.1.1 | `a7fcfc15` | manifest redacted | no |
| `helix-v2-8192-diagnostic-deepseek` | diagnostic | deepseek-ai/DeepSeek-V4.1-Flash | pilot | B | 1 | 8192 | 0 | v0.1.0 | `5deb948b` | verbatim | no |
| `helix-v2-8192-diagnostic-glm54` | diagnostic | zai-org/GLM-5.4 | pilot | B | 1 | 8192 | 0 | v0.1.0 | `6553ae18` | manifest redacted | no |
| `helix-v2-8192-diagnostic-kimi31` | diagnostic | moonshotai/Kimi-K3.1-Pro | pilot | B | 1 | 8192 | 0 | v0.1.0 | `ade5102e` | manifest redacted | no |
| `helix-v2-16384-diagnostic-deepseek` | diagnostic | deepseek-ai/DeepSeek-V4.1-Flash | pilot | B | 1 | 16384 | 0 | v0.1.0 | `ac78deb2` | verbatim | no |
| `helix-v2-16384-diagnostic-glm54` | diagnostic | zai-org/GLM-5.4 | pilot | B | 1 | 16384 | 0 | v0.1.0 | `608e0214` | manifest redacted | no |
| `helix-v2-16384-diagnostic-kimi31` | diagnostic | moonshotai/Kimi-K3.1-Pro | pilot | B | 1 | 16384 | 0 | v0.1.0 | `2f824027` | manifest redacted | no |
| `vercel-gpt5mini-helix-smoke` | smoke | openai/gpt-5-mini | pilot | B | 1 | 8192 | provider default | v0.1.0 | `11da21be` | verbatim | no |

| directory | category | contents |
|---|---|---|
| `helix-adr0005-calibration-approved` | calibration | Scores, report and note only. Raw outputs and manifest were never committed (Valkyrie run d3cd38b0), so this batch cannot be re-graded from this repository. |
| `helix-adr0005-prompt-v2-check` | calibration | Scores, report and note only. Raw outputs and manifest were never committed (Valkyrie run b65fb9e3), so this batch cannot be re-graded from this repository. |
| `valk-helix-t02-smoke` | smoke | Note only (Valkyrie run 8c592991): the original fenced-JSON smoke that motivated ADR-0005. No raw outputs committed. |
| `analysis` | — | Structural analysis without any model output (equal-total trap counts). |
| `baselines` | — | Name-match baseline answers (no model). |
| `provenance` | — | Provenance records for artifacts received outside Git (RUN-04 handoff). The handoff's third-party price list is not published. |

## Deterministic reproduction vs fresh inference

`bash scripts/reproduce.sh` is **deterministic reproduction of stored results**. It makes no model calls and needs no
credentials. It re-grades every stored raw output with the frozen grader and requires byte-identical scores wherever
scores are stored.

**Fresh inference** means running a model again. It needs provider credentials and paid compute, and it is
**not** expected to reproduce the stored outputs byte for byte: hosted models are updated, and providers are not
deterministic even at temperature 0. A fresh run is a new batch with its own manifest, registry entry and category.
It never replaces a stored batch.

## Known gaps

- **No raw outputs for three early checks.** `helix-adr0005-calibration-approved`, `helix-adr0005-prompt-v2-check`
  and `valk-helix-t02-smoke` hold scores or notes only. Their raw outputs were never committed, so they cannot be
  re-graded from this repository. None of them is a reported result.
- **Not every condition was run.** Condition A (search tools) has never been run. GPT-5 mini, GLM-5.4 and Kimi K3.1 Pro
  were run in condition B only.
- **The GLM-5.4 and Kimi K3.1 Pro held-out batches have no scorable output.** All 48 responses hit the matched
  2,048-token cap. This says nothing about either model's accuracy on the benchmark.
- **The single-task diagnostics used dataset v0.1.0.** Their pilot inputs and answer keys are identical in v0.1.1 (only
  the manifest version stamp differs), so they grade against the current data. They remain excluded from all results.
- **The pilot audit was made from a different serialization of the same manifest.** `adr0005-pilot-18`'s stored
  extraction audit records the hash of a sorted, compact serialization of the committed manifest. The JSON is identical,
  both files are unchanged from `v0.1-hackathon`, and `artifacts verify` recomputes the link.
- **Not published from the RUN-04 handoff:** a snapshot of a third-party model price list (Vercel), pending a
  licensing review. It is not an experimental result.
- **The RUN-04 handoff archive itself is not kept.** See [`provenance/run-04-handoff/PROVENANCE.md`](provenance/run-04-handoff/PROVENANCE.md)
  for how its contents were checked.
