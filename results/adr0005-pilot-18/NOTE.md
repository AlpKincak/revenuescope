# V3 live pilot · frozen ADR-0005 prompt

Valkyrie run `9a204ac2-3f2d-42f2-b7cd-805f418d8204` covers nine tasks across Helix, Orion, and Quanta at dataset `0.1.0` (`d9da2a6`) with `deepseek-ai/DeepSeek-V4.1-Flash`. All 18 planned B/C cells were observed, matched the manifest, parsed as `bare`, and passed the submission schema. Invalid outputs, infrastructure failures, and unrecorded cells were all zero. The original smoke and the approved calibration remain outside this pilot batch.

| Condition | Exact scope | Correct total | Mean gross scope error | Mean normalized scope error | Changed-record transition accuracy | Paired exact scope | Correct total with exact scope false |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 7/9 | 7/9 | $21,666.67 | 5.16% | 75% | 6/9 | 0 |
| C | 0/9 | 2/9 | $81,111.11 | 14.10% | 0% | 0/9 | 2 |

Means are environment macro averages across three environments. Each condition has nine task observations and nine planned objective pairs. All nine B pairs had valid predictions. The frozen analysis classified all nine C pairs as `invalid_prediction` and counted their transitions as incorrect because the cited IDs failed validation.

**Calibration instruction gap.** The frozen A/B prompt asks for a `relation_type` without listing the accepted relation labels. Calibration B used labels such as `end_customer_is`, so A/B relationship metrics are affected. The C prompt asks for visible IDs without specifying `oracle_fact_id` for evidence and supporting citations. Calibration C and all nine pilot C rows cited canonical object IDs in those fields. C evidence metrics are affected. The frozen policy also counts invalid evidence IDs against `exact_scope` and transition validity. Both pilot cases with a correct total and `exact_scope=false` were C (`pilot_helix_001_t03` and `pilot_quanta_001_t03`). Each matched the expected record set and had zero gross scope error. The DATA-04 audit shows the membership comparison, and the frozen grader's `test_unknown_citation_including_supporting_ids` confirms the ID policy.

**ADR-0001 outcome · pending replication.** Neither proceed branch is established. The manifest contains one observation per task and condition, and ADR-0001 requires the same scope error twice under fixed settings. The all-correct branch was unmet. Calibration and any prompt-v2 check are excluded from this decision. The next decision belongs to Alp and Layla after they review the instruction gap and the fixed-setting repeat requirement.

The approved `b481201` adapter recorded source and derived hashes in the [extraction audit](extraction-audit.json). Grading at `6937432` and a separate replay passed `cmp`, with score SHA-256 `c2d8fea01ce681c05c8fbaaffd7d8e65d65952436fe65341b5d27b174a02225d`. The DATA-04 audit also used `d9da2a6`. Valkyrie’s transport verifier emits a placeholder score. The offline [report](report/report.json) carries the frozen grader’s metrics and manifest.
