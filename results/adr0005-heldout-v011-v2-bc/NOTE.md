# V3 live held-out · B/C · prompt v2

Valkyrie run `544bb746-4924-47da-b3b5-0ea7a3b83aae` used `deepseek-ai/DeepSeek-V4.1-Flash` and the prompt-v2 B/C templates. The 24 tasks span eight held-out worlds. The [run manifest](raw/manifest.json) pins `v0.1.1` (`6013b4d`), and grading and audit both used those keys, including ADR-0002 incident 1’s Cobalt t03 relationship annotation. The run covers B and C.

All 48 planned cells were observed and matched the manifest. Forty-seven parsed as `bare` and passed schema validation. `heldout_marlin_001_t01` B hit the output-token limit and is recorded as `invalid_output`. Infrastructure failures and unrecorded cells were both zero.

| Metric | B | C |
| --- | --- | --- |
| Exact scope | 12/24 | 11/24 |
| Record set matches | 12/24 | 11/24 |
| Correct total among scorable runs | 12/23 | 11/24 |
| Mean gross scope error | $49,375.00 | $66,458.33 |
| Mean normalized scope error | 9.66% | 15.51% |
| Changed-record transition accuracy | 60.00% | 66.04% |
| Paired exact scope | 4/24 | 8/24 |
| Required relationship recall | 84.72% | 90.28% |
| Factual relationship precision | 96.53% | 100.00% |
| Valid evidence | 23/23 | 24/24 |
| Complete evidence coverage | 23/23 | 24/24 |
| Right total with wrong record set | 0 | 0 |

Record-set matches count frozen rows where `missing_ids` and `extra_ids` are both empty. Right-total/wrong-record-set cases require `numerical_correct=true` and a nonempty missing or extra set. Means and accuracies are environment macro averages across eight worlds. B’s invalid output remains in the exact-scope denominator, leaves amount, gross error, relationship, and evidence metrics unscored for that cell, and produces two invalid transition pairs counted as incorrect. All 47 schema-valid runs had valid evidence IDs under prompt v2. Evidence coverage describes the supplied B/C context.

The [raw JSONL](raw/raw.jsonl) and manifest preserve the files collected by Layla’s runner. The [extraction audit](extraction-audit.json) links each original row to the grader input. Frozen grading and replay passed `cmp` with score SHA-256 `78f8e035af48a1a12b2be733e85d61beba2a45b4d464a33d5fced83696261214`. The raw and manifest paths are inputs to the integration checkout’s `scripts/reproduce.sh`. The [report](report/report.json) retains the frozen metrics and denominators. The batch is ready for Alp and Layla’s review.
