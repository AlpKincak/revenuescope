# Releases

## Unreleased
- This public repository becomes the primary development repository. The Cornell repository is kept as an archive.
- Current documentation no longer contains absolute local paths, NetIDs or obsolete infrastructure endpoints. Git
  history is unchanged.
- The README and dataset card state that the answer keys are public and the benchmark is a public test set.

## v0.1-hackathon — 2026-12-05
Tag `v0.1-hackathon` points to commit `873c21f`, the state of this repository at the hackathon deadline
(18:00 ET, 2026-12-05). The tag was added on 2026-12-07 without changing any commit.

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
- GLM-5.4 and Kimi K3.1 Pro returned no usable output at the matched 2,048-token cap. Their raw outputs were not part of this release.

**Known limitations at release**
- One fully matched model.
- Condition A never run.
- One run per cell.
- Small synthetic dataset.
- No human or practitioner validation.
- Answer keys published with the data.
- No license.
