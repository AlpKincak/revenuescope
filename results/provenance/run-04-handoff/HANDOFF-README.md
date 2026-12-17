# RevenueScope results for the public repository

The notes directory contains paste-ready results, run IDs and reproducibility instructions.
Each results subdirectory keeps the immutable raw JSONL, manifest and receipt together.
Where available, the frozen grader's score JSONL and extraction audit are included separately.

Copy public-facing summaries into the write-up. Pilot diagnostics are excluded from held-out
metrics, and the 8,192-token Vercel run is separate from the matched 2,048-token comparison.
The Vercel estimate is based on provider-reported token counts and verified list rates.

Review gateway-runner.patch against the public checkout with git apply --check before applying.
The patch references a Valkyrie secret by name. Configure the credential separately in Valkyrie.
