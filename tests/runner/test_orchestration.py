import pytest

from revenuescope.runner.attempt_store import AttemptStore, next_attempt_index
from revenuescope.runner.conditions import PublicTask, build_condition_b
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.offline import run_mock_batch
from revenuescope.runner.records import run_condition_attempt
from revenuescope.runner.schedule import draft_manifest, logical_run_id, schedule_runs


PLAN = {
    "split": "pilot", "task_ids": ["t1", "t2"], "model_ids": ["provider/model", "mock"],
    "conditions": ["B", "C"], "limits": {"budget_usd_cents": 0},
}


def test_schedule_is_seeded_stable_and_matches_raw_run_id():
    scheduled = schedule_runs(PLAN, batch_id="pilot", seed=3, repetitions=2)
    assert len(scheduled) == len({run.run_id for run in scheduled}) == 16
    reordered = {**PLAN, "task_ids": ["t2", "t1"], "conditions": ["C", "B"]}
    assert scheduled == schedule_runs(reordered, batch_id="pilot", seed=3, repetitions=2)
    assert scheduled != schedule_runs(PLAN, batch_id="pilot", seed=4, repetitions=2)
    run = next(run for run in scheduled if run.condition == "B")
    payload = run_condition_attempt(
        MockProvider("correct"), build_condition_b(
            PublicTask("world", run.task_id, "pair", "Select records."), []
        ),
        batch_id="pilot", model_id=run.model_id, repeat_index=run.repeat_index,
    )
    assert payload["run_id"] == run.run_id
    assert logical_run_id("batch", "t/a", "b", "B", 0) != logical_run_id(
        "batch", "t", "a/b", "B", 0
    )


def test_manifest_hash_includes_limits_and_retry_policy():
    kwargs = {
        "batch_id": "pilot", "git_commit": "dev-sha", "dataset_version": "mock",
        "dataset_hash": "dev-hash", "created_at": "2026-12-05T12:00:00Z",
        "seed": 3, "max_provider_retries": 2,
    }
    manifest = draft_manifest(PLAN, **kwargs)
    assert manifest["git_commit"] == "dev-sha"
    assert manifest["dataset_hash"] == "dev-hash"
    assert manifest["config_hash"] != draft_manifest(
        PLAN, **{**kwargs, "max_provider_retries": 1}
    )["config_hash"]
    assert manifest["config_hash"] != draft_manifest(
        {**PLAN, "limits": {"budget_usd_cents": 10}}, **kwargs
    )["config_hash"]
    assert manifest["config_hash"] != draft_manifest(PLAN, repetitions=2, **kwargs)["config_hash"]


def test_attempt_store_resumes_and_never_overwrites_raw_rows(tmp_path):
    prepared = build_condition_b(PublicTask("world", "t1", "pair", "Select records."), [])
    metadata = {"batch_id": "pilot", "model_id": "mock"}
    first = run_condition_attempt(MockProvider("provider-error"), prepared, **metadata)
    second = run_condition_attempt(
        MockProvider("malformed"), prepared, attempt_index=1, **metadata
    )
    store = AttemptStore(tmp_path)
    assert next_attempt_index(store.attempts(first["run_id"]), max_provider_retries=1) == 0
    first_path = store.write(first)
    assert store.write(first) == first_path
    with pytest.raises(FileExistsError):
        store.write({**first, "error": "Different response"})
    reopened = AttemptStore(tmp_path)
    assert next_attempt_index(reopened.attempts(first["run_id"]), max_provider_retries=0) is None
    assert next_attempt_index(reopened.attempts(first["run_id"]), max_provider_retries=1) == 1
    reopened.write(second)
    rows = reopened.attempts(first["run_id"])
    assert rows == [first, second]
    assert next_attempt_index(rows, max_provider_retries=2) is None
    assert sorted(path.name for path in first_path.parent.iterdir()) == ["0.json", "1.json"]


def test_mock_batch_retries_provider_failure_then_resumes_without_rerunning(tmp_path):
    schedule = schedule_runs(
        {**PLAN, "task_ids": ["t1"], "model_ids": ["mock"], "conditions": ["B"]},
        batch_id="test", seed=7,
    )
    prepared = {
        ("t1", "B"): build_condition_b(PublicTask("world", "t1", "pair", "Select records."), [])
    }

    def mock_case(run, index):
        return "correct" if index else "provider-error"

    store = AttemptStore(tmp_path)
    completed = run_mock_batch(
        "test", schedule, prepared, store, mock_case, max_provider_retries=1,
    )
    assert [row["status"] for row in store.attempts(schedule[0].run_id)] == [
        "provider_error", "completed",
    ]

    def fail_if_rerun(run, index):
        pytest.fail("Completed mock run was started again")

    assert run_mock_batch(
        "test", schedule, prepared, AttemptStore(tmp_path), fail_if_rerun,
        max_provider_retries=1,
    ) == completed
