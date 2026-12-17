# v0.2 confidential set: commitment record

The calibration (`pilot`) and evaluation (`heldout`) worlds are confidential (ADR-0007, P-5). This record commits to them without revealing them. At release, anyone can recompute both hashes from the released files.

| Item | Value |
|---|---|
| SHA-256 of the confidential `index.json` | `b1de570759e1bd7867dfb476b0e550925a2d9c17b366452d6bb7065765f2b7a2` |
| Dataset hash (over world manifest hashes) | `adac526c1f05963907c82925a98403386b1fedb84284439ed0661f808237b195` |
| Generator | `datagen-1` at public commit `58192c31cdec4765260a110c9cd36f053eab96b4` |
| Condition A | `strict-and-v2`, cap 50 (P-7 rule) |
| Dataset protocol (SHA-256 of its configuration) | `2fa91a992e8984a1e75195a49db8aeda856c22820256d05c4a66d700bc2a3831` |
| Record format (A tool results, B and C prompts) | `tables-v1` |

**Evaluation:** 20 worlds, 60 tasks
- families: F1 4, F2 4, F3 4, F4 4, F5 4
- difficulty: level 1: 8, level 2: 12, level 3: 20, level 4: 20
- visible records per world: min 1129, median 1163, max 1187

**Calibration:** 4 worlds, 12 tasks
- families: F2 1, F3 1, F4 1, F5 1
- difficulty: level 1: 2, level 2: 2, level 3: 4, level 4: 4
- visible records per world: min 1151, median 1163, max 1178

**Validation (deterministic, no model):**
- validation suite: 24/24 worlds pass
- tables-v1 parity: tables holding only core records: 0
- non-control tasks with an equal-dollar trap: 57/62
- ID-order test: combined z = -0.67 (threshold |z| <= 3)
- Condition A focused routes: median 15, max 23 calls (limit 25); all derivable: True
- key-blind sweep at the cap completes the relevant evidence on 23/72 tasks

**Review status:** automatically validated, AI-authored; human expert review pending (docs/v02/REVIEW.md).

**Prompt sizes (largest world, tables-v1, counted locally):**
- o200k_base: B 88,696, C 60,339 tokens
- cl100k_base: B 89,821, C 60,449 tokens
- deepseek-v3: B 94,899, C 65,237 tokens
- qwen2.5: B 105,456, C 78,755 tokens
- glm-4.5: B 90,181, C 64,531 tokens
- mistral-nemo: B 113,967, C 84,296 tokens

**Provenance:** The cores, objectives and hand answers of the calibration and evaluation worlds were written by Claude models (Anthropic) acting as authoring agents in Claude Code, so their contents passed through Anthropic's API while they were written; the background records come from the seeded generator. The worlds are therefore not unseen by Anthropic, and contamination cannot be ruled out, above all for Anthropic models. Results must state this.
