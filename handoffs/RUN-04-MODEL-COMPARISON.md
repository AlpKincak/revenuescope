# RUN-04 matched held-out model comparison

The comparison used the same 24 held-out Condition B tasks and byte-identical
prompt v2 text from dataset v0.1.1 (`6013b4d`). Each model received one
attempt per task at temperature 0, with a 2,048-output-token cap, a
60-second provider timeout, and zero retries. The two added runs used
existing Modal endpoints through Valkyrie org `team16`.

| Model | Usable submissions | Exact scope | Output cap reached | Valkyrie run ID |
| --- | ---: | ---: | ---: | --- |
| `deepseek-ai/DeepSeek-V4.1-Flash` | 23/24 | 12/24 | 1/24 | `544bb746-4924-47da-b3b5-0ea7a3b83aae` |
| `zai-org/GLM-5.4` | 0/24 | 0/24 | 24/24 | `95793b76-7d45-473c-a3a0-902088c4c1f2` |
| `moonshotai/Kimi-K3.1-Pro` | 0/24 | 0/24 | 24/24 | `a7fcfc15-f977-4173-9ccd-eb2dff10b4d8` |

Every added request reported `length` and 2,048 output tokens, with empty
submission text. All planned cells are present and no provider failures
were logged. The frozen grader at `6937432` reproduced both added score
files byte for byte. The 0/24 exact-scope counts reflect failure to return
a usable answer under this budget. Record-selection accuracy conditional
on a usable answer is undefined for GLM and Kimi. Those models ran B only.
The original B/C condition comparison still uses DeepSeek alone.

## Published artifacts

| Model | Valkyrie dataset | Hosted agent |
| --- | --- | --- |
| GLM-5.4 | `revenuescope/adr0005-heldout-glm54-b-6013b4d@1` | `revenuescope-adr0005-glm54-b` |
| Kimi K3.1 Pro | `revenuescope/adr0005-heldout-kimi31-b-6013b4d@1` | `revenuescope-adr0005-kimi31-b` |

Local raw JSONL and manifests are in
`results/local/adr0005-heldout-glm54-b/handoff/` and
`results/local/adr0005-heldout-kimi31-b/handoff/`. The score files and
extraction audits are in the corresponding batch directories. Actual
Modal spend was unverified.

## Separate 8,192-token diagnostic

Each model received the identical Helix t02 B pilot prompt v2 once at
8,192 output tokens, with the same 60-second timeout and zero retries.
This diagnostic is excluded from the 24-task held-out comparison.

| Model | Result | Output tokens | Valkyrie run ID |
| --- | --- | ---: | --- |
| DeepSeek V4.1 Flash | Valid JSON, exact scope and total pass | 731 | `5deb948b-3a8f-4f71-94fc-3d683821c3f4` |
| GLM-5.4 | Valid JSON and correct total. Canonical record set matched, but an invalid submitted ID prevented an exact-scope pass. | 4,951 | `6553ae18-eb7d-44e5-864b-a05f0ee7716a` |
| Kimi K3.1 Pro | Reached the output cap without a usable submission | 8,192 | `ade5102e-7966-487f-9a38-c767b622cfd5` |

GLM's usable response exceeded 2,048 tokens on this pilot task. This
single-task check does not estimate higher-budget held-out accuracy.
Raw artifacts and separate diagnostic scores are under
`results/local/8192-token-diagnostic-ready/`.

## Follow-up 16,384-token diagnostic

The same three models repeated the identical Helix t02 B prompt at 16,384
output tokens. The 60-second timeout and zero retries stayed fixed. All
three returned schema-valid JSON and reported the correct total. Their
normalized financial record sets matched the key. The frozen grader
flagged the same invalid submitted ID, `finance:rsl_01`, for GLM and Kimi,
so only DeepSeek passed exact scope.

| Model | Output tokens | Provider latency | Exact scope | Valkyrie run ID |
| --- | ---: | ---: | --- | --- |
| DeepSeek V4.1 Flash | 698 | 2.0 s | Pass | `ac78deb2-5600-43a7-b12d-84bf10036680` |
| GLM-5.4 | 5,966 | 10.1 s | Fail | `608e0214-b749-4f71-97f5-6f8024179dc0` |
| Kimi K3.1 Pro | 11,775 | 58.1 s | Fail | `2f824027-4427-4bea-bb26-71a010a7c18b` |

Kimi produced a usable response above its earlier 8,192-token cap. This
single pilot task is excluded from held-out results. Artifacts and scores
are under `results/local/16384-token-diagnostic-ready/`.
