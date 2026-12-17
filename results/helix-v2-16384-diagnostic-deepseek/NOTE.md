# helix-v2-16384-diagnostic-deepseek (diagnostic)

deepseek-ai/DeepSeek-V4.1-Flash · pilot split · condition B · 1 run(s) ·
16384 output tokens · temperature 0 · dataset v0.1.0 · Valkyrie run `ac78deb2-5600-43a7-b12d-84bf10036680`.

Parameter probe: one pilot task (Helix t02, condition B) at a raised output cap, run to see whether truncation explains the GLM/Kimi held-out results. Dataset v0.1.0, whose pilot inputs and keys are identical to v0.1.1 (only the manifest version stamp differs).

**Use:** Excluded from all results and model comparisons.

The files under `raw/` and the stored `scores.jsonl` and `extraction-audit.json` are Layla's RUN-04 handoff
files, published unmodified.

The frozen grader reproduces the stored scores byte for byte (`bash scripts/reproduce.sh`). Hashes are in
[`../registry.json`](../registry.json); see also [`../README.md`](../README.md).
