# V3 live prompt-v2 calibration · Helix t02

Valkyrie run `b65fb9e3-206a-4f11-812f-71ba21a01703` used `deepseek-ai/DeepSeek-V4.1-Flash` at dataset `0.1.0` (`d9da2a6`). Both planned cells were observed, matched the manifest, parsed as `bare`, and passed the submission schema. There were zero invalid outputs and zero infrastructure failures. The manifest excludes this check from benchmark results.

| Condition | Exact scope | Record set matches | Correct total | Mean gross scope error | Evidence valid |
| --- | --- | --- | --- | --- | --- |
| B | Yes | Yes | Yes | $0 | Yes |
| C | No | No | No | $110,000 | Yes |

Both cells passed the ADR-0005 v2 instruction check. They submitted nonempty relationships using the declared vocabulary and cited valid source IDs in both evidence fields. C used `oracle:` fact IDs and included extra `D004`. The approved adapter preserved the original response text, and frozen grading replay passed `cmp`. Both score files had SHA-256 `ac2aaee841353cd7e2f333f98ed6583310faf99772a07cfeb577839ea449858f`.

The held-out B/C batch uses prompt v2. This check remains separate from the frozen-prompt pilot and the ADR-0001 replication.
