# V3 live calibration · Helix t02

Valkyrie run `d3cd38b0-c5cb-4907-ac09-c5f6fd4aae5d` used `deepseek-ai/DeepSeek-V4.1-Flash` at dataset `0.1.0` (`d9da2a6`). Both planned cells were observed and schema-valid. There were zero invalid outputs, zero infrastructure failures and zero unrecorded cells. The hosted manifests were byte-identical, and the dataset hash matched the pinned checkout.

| Condition | Parsed from raw | Matches manifest | Exact scope | Strict success |
| --- | --- | --- | --- | --- |
| B | `bare` | Yes | Yes | Yes |
| C | `bare` | Yes | No | No |

Grading replay passed `cmp`. Both score files had SHA-256 `0a058fafda1bda6aa502b7abcde511429a3a789942ac5344c359456d3f069bbd`. Layla’s reviewed adapter at `b481201` passed all three targeted tests against the frozen grader. For these bare responses, its derived rows differed only by removal of the `extraction` field, which the [extraction audit](extraction-audit.json) preserves with source and derived row hashes. The audit used the pinned dataset via the DATA-04 tool. The report’s `pilot` split label describes the dataset. The run manifest flags the batch as excluded from results.

Both cells passed the ADR-0005 calibration checks for format, manifest coverage and replay. The next input is Layla’s separate nine-task B/C pilot JSONL and manifest, with 18 planned cells for one model and one repetition. This calibration is excluded from the ADR-0001 decision rule.
