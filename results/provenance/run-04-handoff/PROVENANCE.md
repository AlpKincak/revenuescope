# RUN-04 handoff: provenance

On 2026-12-05 Layla delivered the RUN-04 results as a ZIP archive,
`RevenueScope-model-and-gateway-handoff.zip`. It was extracted once with `unzip`. The archive itself has since been
removed from the machine, so its own hash cannot be recorded. Every file in the extraction is listed below with its
SHA-256 and where it lives now. Nothing was edited. The extracted files keep the archive's timestamps, and none is
newer than the archive's README.

## Integrity checks performed (2026-12-07)

- **Raw outputs:**
  - The two batches already committed for the hackathon release have **byte-identical** `raw.jsonl` files in the archive.
  - The DeepSeek held-out `raw.jsonl` is also byte-identical to the file Layla delivered directly on 2026-12-05.
- **Re-grading:** the frozen grader re-grades all 10 archived batches that carry scores **byte-identically** to the
  archived `scores.jsonl`, and reproduces the archived `extraction-audit.json`. The GPT-5 mini smoke has no stored
  scores. It grades without error.
- **Agreement with Layla's committed notes:** the following match her notes committed on `layla/run-01` (`handoffs/RUN-04-*.md`):
  - batch IDs, model IDs, row counts and finish reasons;
  - output-token counts (731, 4,951, 8,192, 698, 5,966 and 11,775 for the diagnostics; 24/24 at the 2,048 cap for GLM-5.4 and Kimi K3.1 Pro);
  - Valkyrie run IDs.

## One difference, kept as is

The archive's `results/deepseek-heldout/raw/manifest.json` is a **pretty-printed re-serialization** of the committed
`results/adr0005-heldout-v011-v2-bc/raw/manifest.json`: the parsed JSON is identical, but the bytes differ. Its
`extraction-audit.json` differs only in `source_manifest_sha256`, the hash of those bytes. The committed compact
manifest is the one Layla delivered for grading on 2026-12-05, and the hackathon results reference it, so it is kept
unchanged. The archive's copy was not stored.

## Publication review (2026-12-16)

Before publication, every file was checked for credentials, personal identifiers and private infrastructure URLs. Two
changes were made:

- **Six manifests redacted.** These are the GLM-5.4 and Kimi K3.1 Pro held-out batches and their four diagnostics.
  Each named the URL of a model endpoint in a former contributor's Modal workspace that had never been published, and
  in each the `provider_endpoint` value was replaced with `[redacted: hackathon Modal endpoint, not published]`.
  Nothing else in those files changed. The original SHA-256 of each is listed below and in `results/registry.json`, and
  it matches the `source_manifest_sha256` in the stored extraction audit. The redacted manifests re-grade to
  byte-identical scores. The two DeepSeek diagnostic manifests are published verbatim: their endpoint value is
  identical to the one already in the hackathon release's manifests.
- **One file not published.** The Vercel price-list snapshot is a third-party price list, not an experimental result,
  and is withheld pending a licensing review.

The unredacted originals are retained privately by the maintainer.

## Files

| file in archive | SHA-256 | location in repository | status |
|---|---|---|---|
| `README.md` | `4e57ad27005bcf60…` | `results/provenance/run-04-handoff/HANDOFF-README.md` | stored verbatim |
| `gateway-runner.patch` | `49f9e56e37a6ca63…` | `—` | not stored: applying it to v0.1-hackathon gives exactly the runner code of commit c8e8136 on `layla/run-01` |
| `notes/RUN-04-HELDOUT.md` | `2aac183ea9bd9a5a…` | `handoffs/RUN-04-HELDOUT.md` | not stored here: byte-identical to the file in Layla's branch `layla/run-01` |
| `notes/RUN-04-MODEL-COMPARISON.md` | `1e6062816b9be767…` | `handoffs/RUN-04-MODEL-COMPARISON.md` | not stored here: byte-identical to the file in `layla/run-01` |
| `notes/RUN-04-VERCEL-GATEWAY.md` | `47d456c52c24391a…` | `handoffs/RUN-04-VERCEL-GATEWAY.md` | not stored here: byte-identical to the file in `layla/run-01` |
| `notes/vercel-gateway-free-credit-models.csv` | `8cff07ad1648ed96…` | — | not published: snapshot of a third-party price list (vercel.com), excluded pending licensing review; retained privately |
| `results/deepseek-heldout/extraction-audit.json` | `54a83fa1d347fc18…` | `results/adr0005-heldout-v011-v2-bc/extraction-audit.json` | NOT stored: differs from the committed file, which is kept (see below) |
| `results/deepseek-heldout/raw/manifest.json` | `8ef3bb103c1ffcce…` | `results/adr0005-heldout-v011-v2-bc/raw/manifest.json` | NOT stored: differs from the committed file, which is kept (see below) |
| `results/deepseek-heldout/raw/raw.jsonl` | `5e5c1581f0d76856…` | `results/adr0005-heldout-v011-v2-bc/raw/raw.jsonl` | already committed before this branch; identical |
| `results/deepseek-heldout/raw/receipt.json` | `00bdbff881f47c94…` | `results/adr0005-heldout-v011-v2-bc/raw/receipt.json` | stored verbatim |
| `results/deepseek-heldout/scores.jsonl` | `78f8e035af48a1a1…` | `results/adr0005-heldout-v011-v2-bc/scores.jsonl` | already committed before this branch; identical |
| `results/diagnostic-16384-deepseek/extraction-audit.json` | `1e7565ae7af4754a…` | `results/helix-v2-16384-diagnostic-deepseek/extraction-audit.json` | stored verbatim |
| `results/diagnostic-16384-deepseek/raw/manifest.json` | `eeb0328a1fb6b781…` | `results/helix-v2-16384-diagnostic-deepseek/raw/manifest.json` | stored verbatim |
| `results/diagnostic-16384-deepseek/raw/raw.jsonl` | `09bfcc6d57df5cc9…` | `results/helix-v2-16384-diagnostic-deepseek/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-16384-deepseek/raw/receipt.json` | `96a18af73a60657a…` | `results/helix-v2-16384-diagnostic-deepseek/raw/receipt.json` | stored verbatim |
| `results/diagnostic-16384-deepseek/scores.jsonl` | `2271f33f84cbb088…` | `results/helix-v2-16384-diagnostic-deepseek/scores.jsonl` | stored verbatim |
| `results/diagnostic-16384-glm54/extraction-audit.json` | `1e6001a59b892fe6…` | `results/helix-v2-16384-diagnostic-glm54/extraction-audit.json` | stored verbatim |
| `results/diagnostic-16384-glm54/raw/manifest.json` | `5c39e0d410efa6b8…` | `results/helix-v2-16384-diagnostic-glm54/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/diagnostic-16384-glm54/raw/raw.jsonl` | `45f8e7d66a430d8b…` | `results/helix-v2-16384-diagnostic-glm54/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-16384-glm54/raw/receipt.json` | `383d2457367c2efe…` | `results/helix-v2-16384-diagnostic-glm54/raw/receipt.json` | stored verbatim |
| `results/diagnostic-16384-glm54/scores.jsonl` | `713db8e456b0b512…` | `results/helix-v2-16384-diagnostic-glm54/scores.jsonl` | stored verbatim |
| `results/diagnostic-16384-kimi31/extraction-audit.json` | `b8257907ace30ee8…` | `results/helix-v2-16384-diagnostic-kimi31/extraction-audit.json` | stored verbatim |
| `results/diagnostic-16384-kimi31/raw/manifest.json` | `04f463daf125387f…` | `results/helix-v2-16384-diagnostic-kimi31/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/diagnostic-16384-kimi31/raw/raw.jsonl` | `8b26c6b1504cce9f…` | `results/helix-v2-16384-diagnostic-kimi31/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-16384-kimi31/raw/receipt.json` | `42d0421e4ff576d6…` | `results/helix-v2-16384-diagnostic-kimi31/raw/receipt.json` | stored verbatim |
| `results/diagnostic-16384-kimi31/scores.jsonl` | `73af7059fd75cc18…` | `results/helix-v2-16384-diagnostic-kimi31/scores.jsonl` | stored verbatim |
| `results/diagnostic-8192-deepseek/extraction-audit.json` | `50281fd4794253bd…` | `results/helix-v2-8192-diagnostic-deepseek/extraction-audit.json` | stored verbatim |
| `results/diagnostic-8192-deepseek/raw/manifest.json` | `351847d3b05ee1e6…` | `results/helix-v2-8192-diagnostic-deepseek/raw/manifest.json` | stored verbatim |
| `results/diagnostic-8192-deepseek/raw/raw.jsonl` | `aab8791d36d6aab7…` | `results/helix-v2-8192-diagnostic-deepseek/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-8192-deepseek/raw/receipt.json` | `ebf4eb91b154548e…` | `results/helix-v2-8192-diagnostic-deepseek/raw/receipt.json` | stored verbatim |
| `results/diagnostic-8192-deepseek/scores.jsonl` | `2f7b4797548a6115…` | `results/helix-v2-8192-diagnostic-deepseek/scores.jsonl` | stored verbatim |
| `results/diagnostic-8192-glm54/extraction-audit.json` | `506101ffdc7d23b0…` | `results/helix-v2-8192-diagnostic-glm54/extraction-audit.json` | stored verbatim |
| `results/diagnostic-8192-glm54/raw/manifest.json` | `916454451d5b9326…` | `results/helix-v2-8192-diagnostic-glm54/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/diagnostic-8192-glm54/raw/raw.jsonl` | `dedce8810f960352…` | `results/helix-v2-8192-diagnostic-glm54/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-8192-glm54/raw/receipt.json` | `c1f9a53cded5d404…` | `results/helix-v2-8192-diagnostic-glm54/raw/receipt.json` | stored verbatim |
| `results/diagnostic-8192-glm54/scores.jsonl` | `cb7bc06756491d6e…` | `results/helix-v2-8192-diagnostic-glm54/scores.jsonl` | stored verbatim |
| `results/diagnostic-8192-kimi31/extraction-audit.json` | `2719c196778139f8…` | `results/helix-v2-8192-diagnostic-kimi31/extraction-audit.json` | stored verbatim |
| `results/diagnostic-8192-kimi31/raw/manifest.json` | `ab1f042aab60fef2…` | `results/helix-v2-8192-diagnostic-kimi31/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/diagnostic-8192-kimi31/raw/raw.jsonl` | `b3948b5ee5bb6255…` | `results/helix-v2-8192-diagnostic-kimi31/raw/raw.jsonl` | stored verbatim |
| `results/diagnostic-8192-kimi31/raw/receipt.json` | `70f5e4cd39848408…` | `results/helix-v2-8192-diagnostic-kimi31/raw/receipt.json` | stored verbatim |
| `results/diagnostic-8192-kimi31/scores.jsonl` | `af889cdd78dfd116…` | `results/helix-v2-8192-diagnostic-kimi31/scores.jsonl` | stored verbatim |
| `results/glm54-heldout/extraction-audit.json` | `cbafae97c59d2959…` | `results/adr0005-heldout-glm54-b/extraction-audit.json` | stored verbatim |
| `results/glm54-heldout/raw/manifest.json` | `3ec9fe7880708aaa…` | `results/adr0005-heldout-glm54-b/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/glm54-heldout/raw/raw.jsonl` | `873c6e5d06c1177e…` | `results/adr0005-heldout-glm54-b/raw/raw.jsonl` | stored verbatim |
| `results/glm54-heldout/raw/receipt.json` | `659a9b99f256441b…` | `results/adr0005-heldout-glm54-b/raw/receipt.json` | stored verbatim |
| `results/glm54-heldout/scores.jsonl` | `0b9faa27ff2d5103…` | `results/adr0005-heldout-glm54-b/scores.jsonl` | stored verbatim |
| `results/gpt5mini-heldout/extraction-audit.json` | `01ed8450688eef4b…` | `results/vercel-gpt5mini-heldout-b/extraction-audit.json` | already committed before this branch; identical |
| `results/gpt5mini-heldout/raw/manifest.json` | `3b9bf28acadc4cfa…` | `results/vercel-gpt5mini-heldout-b/raw/manifest.json` | already committed before this branch; identical |
| `results/gpt5mini-heldout/raw/raw.jsonl` | `3093bc4088893393…` | `results/vercel-gpt5mini-heldout-b/raw/raw.jsonl` | already committed before this branch; identical |
| `results/gpt5mini-heldout/raw/receipt.json` | `c3c47c1a3c793388…` | `results/vercel-gpt5mini-heldout-b/raw/receipt.json` | stored verbatim |
| `results/gpt5mini-heldout/scores.jsonl` | `7b950a6f518bb9b5…` | `results/vercel-gpt5mini-heldout-b/scores.jsonl` | already committed before this branch; identical |
| `results/gpt5mini-smoke/raw/manifest.json` | `48b32178b7a6f0ef…` | `results/vercel-gpt5mini-helix-smoke/raw/manifest.json` | stored verbatim |
| `results/gpt5mini-smoke/raw/raw.jsonl` | `ab78d80d60e55b28…` | `results/vercel-gpt5mini-helix-smoke/raw/raw.jsonl` | stored verbatim |
| `results/gpt5mini-smoke/raw/receipt.json` | `afa34987e803b4dc…` | `results/vercel-gpt5mini-helix-smoke/raw/receipt.json` | stored verbatim |
| `results/kimi31-heldout/extraction-audit.json` | `7b3c4b4f7647bd3a…` | `results/adr0005-heldout-kimi31-b/extraction-audit.json` | stored verbatim |
| `results/kimi31-heldout/raw/manifest.json` | `2c1d47fd97e31ffd…` | `results/adr0005-heldout-kimi31-b/raw/manifest.json` | published **redacted** (`provider_endpoint`); the SHA-256 shown is the original's; the published hash is in `registry.json` |
| `results/kimi31-heldout/raw/raw.jsonl` | `75eed7dac871e38f…` | `results/adr0005-heldout-kimi31-b/raw/raw.jsonl` | stored verbatim |
| `results/kimi31-heldout/raw/receipt.json` | `feade45d52a406f4…` | `results/adr0005-heldout-kimi31-b/raw/receipt.json` | stored verbatim |
| `results/kimi31-heldout/scores.jsonl` | `f0b986806967560d…` | `results/adr0005-heldout-kimi31-b/scores.jsonl` | stored verbatim |
| `results-summary.json` | `439f01f6c27be963…` | `results/provenance/run-04-handoff/results-summary.json` | stored verbatim |
