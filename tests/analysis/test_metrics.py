import copy

import pytest

from revenuescope.analysis.metrics import aggregate, manifest_coverage, transitions
from revenuescope.grading.scorer import ArtifactError


def row(task, truth, prediction, *, model="mock", env="dev_atlas_001", status="completed", strict=None):
    valid = prediction is not None
    scope = valid and set(truth) == set(prediction)
    infra = status == "provider_error"
    return dict(batch_id="test", model_id=model, condition="B", environment_id=env,
                pair_group_id=env, repeat_index=0, task_id=f"{env}_{task}", status=status,
                operational_category="infrastructure_missing" if infra else "model_attempt",
                included_canonical_ids=prediction, expected_canonical_ids=truth,
                eligible_canonical_ids=["D001", "D002", "D003", "D004"],
                schema_valid=valid, invalid_ids=[], exact_scope=None if infra else scope,
                strict_success=None if infra else scope if strict is None else strict,
                f1=None, numerical_correct=None, gross_scope_error_cents=None,
                normalized_scope_error=None, required_relationship_recall=None,
                factual_relationship_precision=None, evidence_complete=None, evidence_valid=None)


def correct():
    return [row("t01", ["D001", "D002"], ["D001", "D002"]),
            row("t02", ["D001"], ["D001"]), row("t03", ["D002"], ["D002"])]


def test_all_atlas_transition_classes():
    first, second, third = transitions(correct())
    assert first["left_task_id"].endswith("t01") and first["right_task_id"].endswith("t02")
    assert first["class_counts"] == {"stay-out": 2, "stay-in": 1, "enter": 0, "exit": 1}
    assert first["changed_count"] == 1 and first["changed_accuracy"] == 1
    assert second["class_counts"] == {"stay-out": 2, "stay-in": 1, "enter": 0, "exit": 1}
    assert third["class_counts"] == {"stay-out": 2, "stay-in": 0, "enter": 1, "exit": 1}
    assert all(pair["paired_exact"] and pair["paired_strict"] for pair in (first, second, third))


def test_both_states_required_and_stable_distractors_not_headline():
    rows = correct()
    rows[0]["included_canonical_ids"] = ["D002"]
    rows[0]["exact_scope"] = rows[0]["strict_success"] = False
    first = transitions(rows)[0]
    assert first["changed_accuracy"] == 1
    assert first["class_accuracy"]["stay-in"] == 0
    assert first["paired_exact"] is False
    # Enter versus exit states both wrong, even though the same item changes.
    rows[0]["included_canonical_ids"] = ["D001"]
    rows[1]["included_canonical_ids"] = ["D001", "D002"]
    assert transitions(rows)[0]["changed_accuracy"] == 0


def test_partial_infrastructure_and_invalid_pairs():
    rows = correct()
    partial = transitions(rows[:1])
    assert [pair["pair_status"] for pair in partial] == ["partial"] * 3
    rows[1] = row("t02", ["D001"], None, status="provider_error")
    assert transitions(rows)[0]["paired_exact"] is None
    assert transitions(rows)[0]["pair_status"] == "infrastructure_missing"
    rows[1] = row("t02", ["D001"], None, status="invalid_output")
    pair = transitions(rows)[0]
    assert pair["pair_status"] == "invalid_prediction"
    assert pair["paired_exact"] is False and pair["changed_accuracy"] == 0


def test_pairing_never_crosses_model_condition_batch_or_repeat():
    for field, value in [("model_id", "other"), ("condition", "C"), ("batch_id", "different"), ("repeat_index", 1)]:
        rows = correct()[:2]
        rows[1][field] = value
        assert all(pair["pair_status"] == "partial" for pair in transitions(rows))


def test_environment_macro_does_not_pool_correlated_tasks():
    rows = correct() + [row("t01", ["D001"], [], env="pilot_other_001")]
    report = aggregate(rows)
    assert report["macro"][0]["metrics"]["exact_scope"]["mean"] == 0.5  # not task-pooled 3/4
    assert report["macro"][0]["metrics"]["exact_scope"]["environments"] == 2


def test_observed_missingness_denominators():
    rows = correct()
    rows.append(row("t04", [], None, status="provider_error"))
    rows.append(row("t05", [], None, status="invalid_output"))
    env = aggregate(rows)["environments"][0]
    assert (env["observed_rows"], env["model_attempts"], env["infrastructure_missing"]) == (5, 4, 1)
    assert env["metrics"]["exact_scope"] == {"mean": 0.75, "n": 4, "total": 5}


def test_duplicate_cells_not_silently_averaged():
    rows = correct()
    with pytest.raises(ArtifactError):
        aggregate(rows + [copy.deepcopy(rows[0])])


def test_manifest_retains_unrecorded_cells():
    rows = correct()
    planned = [dict(model_id="mock", condition="B", task_id=f"dev_atlas_001_t{n:02}", repeat_index=0)
               for n in range(1, 5)]
    result = manifest_coverage(rows, dict(batch_id="test", planned_cells=planned))
    assert result["planned"] == 4 and result["observed"] == 3
    assert result["unrecorded"] == [planned[-1]]
    with pytest.raises(ArtifactError):
        manifest_coverage(rows, dict(batch_id="test", planned_cells=planned[:1]))
