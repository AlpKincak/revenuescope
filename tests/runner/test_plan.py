import json
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.runner.plan import preview_plan


EXAMPLE = Path(__file__).resolve().parents[2] / "configs" / "pilot.example.json"


def test_pilot_cli_previews_matrix_without_creating_output(tmp_path):
    example = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    config_path = tmp_path / "pilot.json"
    config_path.write_text(json.dumps(example), encoding="utf-8")
    result = subprocess.run(
        [
            sys.executable, "-m", "revenuescope.runner", "--config", str(config_path),
            "--split", "pilot", "--conditions", "B,C", "--dry-run",
        ],
        cwd=tmp_path,
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout) == {
        "mode": "dry-run",
        "split": "pilot",
        "conditions": ["B", "C"],
        "task_ids": ["pilot_example_t01", "pilot_example_t02", "pilot_example_t03"],
        "model_ids": ["example/model-a", "example/model-b"],
        "logical_run_count": 12,
        "limits": {
            "max_output_tokens": 2048,
            "max_tool_calls": 0,
            "timeout_seconds": 60,
            "budget_usd_cents": 0,
        },
        "artifact_path": "results/local/pilot/example.jsonl",
    }
    assert list(tmp_path.iterdir()) == [config_path]


@pytest.mark.parametrize(("split", "conditions", "error"), [
    ("pilot", "A,B", "must select"),
    ("pilot", "B,B", "duplicates"),
    ("dev", "C", "must match"),
])
def test_preview_rejects_invalid_selection(split, conditions, error):
    with pytest.raises(ValueError, match=error):
        preview_plan(EXAMPLE, split=split, condition_list=conditions)


@pytest.mark.parametrize(("field", "value", "error"), [
    ("model_ids", ["example/model-a", "example/model-a"], "uniqueItems"),
    ("task_ids", [], "minItems"),
    ("max_output_tokens", False, "type"),
    ("timeout_seconds", 60.0, "whole JSON integers"),
    ("budget_usd_cents", -1, "minimum"),
])
def test_preview_rejects_invalid_config(tmp_path, field, value, error):
    config = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    destination = config if field in config else config["limits"]
    destination[field] = value
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        preview_plan(path, split="pilot", condition_list="B")


def test_proposed_pilot_records_full_approval_matrix():
    plan = preview_plan(EXAMPLE.with_name("pilot.proposed.json"), split="pilot", condition_list="B,C")
    assert plan["logical_run_count"] == 18
    assert plan["model_ids"] == ["deepseek-ai/DeepSeek-V4.1-Flash"]
    assert plan["limits"]["budget_usd_cents"] == 5000
    assert plan["execution"]["provider_seed"] is None
    assert plan["execution"]["smoke_task_id"] in plan["task_ids"]
