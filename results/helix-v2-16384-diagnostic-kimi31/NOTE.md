# helix-v2-16384-diagnostic-kimi31 (diagnostic)

moonshotai/Kimi-K3.1-Pro · pilot split · condition B · 1 run(s) ·
16384 output tokens · temperature 0 · dataset v0.1.0 · Valkyrie run `2f824027-4427-4bea-bb26-71a010a7c18b`.

Parameter probe: one pilot task (Helix t02, condition B) at a raised output cap, run to see whether truncation explains the GLM/Kimi held-out results. Dataset v0.1.0, whose pilot inputs and keys are identical to v0.1.1 (only the manifest version stamp differs).

**Use:** Excluded from all results and model comparisons.

**This batch is published with a redacted manifest.** `raw/manifest.json` differs from the original in one field:
`provider_endpoint` now reads `[redacted: hackathon Modal endpoint, not published]`. The original value is an unpublished model endpoint in a
former contributor's Modal workspace. Every other byte is unchanged, and the original's SHA-256
(`04f463daf125387f…`) is recorded in [`../registry.json`](../registry.json) and in the stored
`extraction-audit.json`, which was produced from the original. The raw outputs (`raw/raw.jsonl`), receipt,
scores and audit are Layla's RUN-04 handoff files, unmodified.

The frozen grader reproduces the stored scores byte for byte (`bash scripts/reproduce.sh`). Hashes are in
[`../registry.json`](../registry.json); see also [`../README.md`](../README.md).
