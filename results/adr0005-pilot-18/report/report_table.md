| model | split | condition | observed runs | exact_scope | strict_success | f1 | numerical_correct | gross_scope_error_cents | normalized_scope_error | required_relationship_recall | factual_relationship_precision | evidence_complete | evidence_valid |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | B | 9 | 0.78 (n=9) | 0.78 (n=9) | 0.93 (n=9) | 0.78 (n=9) | 2166666.67 (n=9) | 0.05 (n=9) | 0.42 (n=9) | 0.46 (n=9) | 1.00 (n=9) | 1.00 (n=9) |
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | C | 9 | 0.00 (n=9) | 0.00 (n=9) | 0.82 (n=9) | 0.22 (n=9) | 8111111.11 (n=9) | 0.14 (n=9) | 0.89 (n=9) | 1.00 (n=9) | 1.00 (n=9) | 0.00 (n=9) |

Means pool environments within a split, weighted by n (runs with a value). n < observed runs means some runs had no value (e.g. invalid output). Source: Luc's grader CSV; no metric recomputed here.
