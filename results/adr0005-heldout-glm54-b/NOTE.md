# adr0005-heldout-glm54-b (incomplete)

zai-org/GLM-5.4 · heldout split · condition B · 24 run(s) ·
2048 output tokens · temperature 0 · dataset v0.1.1 · Valkyrie run `95793b76-7d45-473c-a3a0-902088c4c1f2`.

All 24 responses reached the matched 2,048-token output cap (finish_reason length); no scorable submission. Only condition B was run. Report as run status only, never as model accuracy.

**Use:** Run status only. Never report this batch as model accuracy.

**This batch is published with a redacted manifest.** `raw/manifest.json` differs from the original in one field:
`provider_endpoint` now reads `[redacted: hackathon Modal endpoint, not published]`. The original value is an unpublished model endpoint in a
former contributor's Modal workspace. Every other byte is unchanged, and the original's SHA-256
(`3ec9fe7880708aaa…`) is recorded in [`../registry.json`](../registry.json) and in the stored
`extraction-audit.json`, which was produced from the original. The raw outputs (`raw/raw.jsonl`), receipt,
scores and audit are Layla's RUN-04 handoff files, unmodified.

The frozen grader reproduces the stored scores byte for byte (`bash scripts/reproduce.sh`). Hashes are in
[`../registry.json`](../registry.json); see also [`../README.md`](../README.md).
