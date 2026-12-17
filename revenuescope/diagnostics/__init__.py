"""Gold-aware, offline diagnostics for Condition A (ADR-0006, D2/D11).

This package reads private answer keys and world files. Model-facing runner code must never import it
(tests/runner/test_model_facing_isolation.py enforces that). Nothing here changes a score: the frozen grader's
output stays the record of model performance, and these diagnostics are reported beside it.
"""
