import pytest

from revenuescope.runner.followup import manual_infrastructure_attempt, scope_repeats


def _row(**overrides):
    return {
        "run_id": "pilot/t02/model/B/0", "batch_id": "pilot", "attempt_index": 0,
        "task_id": "t02", "condition": "B", "model_id": "model", "repeat_index": 0,
        "status": "completed", "usage": {"finish_reason": "stop"}, **overrides,
    }


def test_wrong_scope_creates_new_repetition_not_a_retry():
    score = {"run_id": "pilot/t02/model/B/0", "attempt_index": 0, "schema_valid": True,
             "exact_scope": False}
    (plan,) = scope_repeats([_row()], [score])
    assert plan.run_id == "pilot/t02/model/B/1"
    assert plan.repeat_index == 1
    assert scope_repeats([_row(), _row(repeat_index=1)], [score]) == []
    assert scope_repeats([_row(status="invalid_output")], [score]) == []
    assert scope_repeats([_row()], [{**score, "schema_valid": False}]) == []
    assert scope_repeats([_row()], [{**score, "exact_scope": True}]) == []


def test_only_infrastructure_gets_one_manual_attempt():
    infra = _row(status="provider_error")
    assert manual_infrastructure_attempt([infra]) == 1
    for attempt_history in ([_row()], [_row(status="invalid_output")], [infra, _row(attempt_index=1)]):
        with pytest.raises(ValueError, match="single initial infrastructure error"):
            manual_infrastructure_attempt(attempt_history)
