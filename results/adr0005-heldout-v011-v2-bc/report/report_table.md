| model | split | condition | observed runs | exact_scope | strict_success | f1 | numerical_correct | gross_scope_error_cents | normalized_scope_error | required_relationship_recall | factual_relationship_precision | evidence_complete | evidence_valid |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| deepseek-ai/DeepSeek-V4.1-Flash | heldout | B | 24 | 0.50 (n=24) | 0.50 (n=24) | 0.87 (n=23) | 0.52 (n=23) | 5152173.91 (n=23) | 0.10 (n=23) | 0.85 (n=23) | 0.96 (n=23) | 1.00 (n=23) | 1.00 (n=23) |
| deepseek-ai/DeepSeek-V4.1-Flash | heldout | C | 24 | 0.46 (n=24) | 0.46 (n=24) | 0.80 (n=24) | 0.46 (n=24) | 6645833.33 (n=24) | 0.16 (n=24) | 0.90 (n=24) | 1.00 (n=24) | 1.00 (n=24) | 1.00 (n=24) |

Means pool environments within a split, weighted by n (runs with a value). n < observed runs means some runs had no value (e.g. invalid output). Source: Luc's grader CSV; no metric recomputed here.
