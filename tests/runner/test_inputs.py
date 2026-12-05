import json

import pytest

from revenuescope.runner.inputs import load_oracle_facts, load_public_task, load_visible_records


def test_reads_only_expected_visible_and_oracle_files(tmp_path):
    pytest.importorskip("revenuescope.data.io", reason="Requires Alp's shared data loaders")
    visible = tmp_path / "visible"
    tasks = visible / "tasks"
    tasks.mkdir(parents=True)
    (tmp_path / "oracle").mkdir()
    task_file = tasks / "dev_world_t01.json"
    task_file.write_text(json.dumps({
        "schema_version": "1.0.0", "environment_id": "dev_world",
        "task_id": "dev_world_t01", "pair_group_id": "dev_world", "objective": "Select records.",
    }), encoding="utf-8")
    for app in ("crm", "slack", "finance"):
        (visible / f"{app}.jsonl").write_text(
            json.dumps({"app": app, "record_id": f"{app}:001"}) + "\n", encoding="utf-8",
        )
    (tmp_path / "oracle" / "oracle_facts.json").write_text("{}", encoding="utf-8")
    assert load_public_task(tmp_path, "dev_world_t01").objective == "Select records."
    assert [record["app"] for record in load_visible_records(tmp_path)] == ["crm", "slack", "finance"]
    assert load_oracle_facts(tmp_path) == {}


def test_paths_cannot_escape_visible_or_oracle_dirs(tmp_path):
    (tmp_path / "oracle").mkdir()
    private = tmp_path / "private"
    private.mkdir()
    answer = private / "key.json"
    answer.write_text("{}", encoding="utf-8")
    (tmp_path / "oracle" / "oracle_facts.json").symlink_to(answer)
    with pytest.raises(ValueError, match="escapes oracle"):
        load_oracle_facts(tmp_path)
    with pytest.raises(ValueError, match="Invalid public task ID"):
        load_public_task(tmp_path, "../../private/key")
    public_tasks = tmp_path / "visible" / "tasks"
    public_tasks.mkdir(parents=True)
    (public_tasks / "other_task.json").symlink_to(answer)
    with pytest.raises(ValueError, match="escapes visible"):
        load_public_task(tmp_path, "dev_world_t01")
