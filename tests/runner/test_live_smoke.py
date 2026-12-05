import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from revenuescope.runner import live_smoke
from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.plan import preview_plan


PIN = "a" * 40
RUNNER = "b" * 40


def _plan(tmp_path):
    config = Path(__file__).resolve().parents[2] / "configs/pilot.proposed.json"
    plan = preview_plan(config, split="pilot", condition_list="B,C")
    plan["artifact_path"] = str(tmp_path / "run.jsonl")
    return plan


def test_smoke_rejects_a_plan_beyond_approved_cost_before_requests(tmp_path):
    with pytest.raises(ValueError, match="exceed its cap"):
        live_smoke.run_live_smoke(
            _plan(tmp_path), root=tmp_path, batch_id="pilot", dataset_commit=PIN,
            request_ceiling_cents=200, base_url="https://example.invalid/v1", api_key="fake",
        )
    assert list(tmp_path.iterdir()) == []


def test_live_smoke_reserves_two_requests_and_replays_without_spend(tmp_path, monkeypatch):
    plan = _plan(tmp_path)
    (tmp_path / "data").mkdir()
    (tmp_path / "data/manifest.json").write_text(json.dumps({
        "dataset_version": "0.1.0", "dataset_hash": "synthetic-hash",
    }), encoding="utf-8")

    def git(args, **kwargs):
        if "rev-parse" in args:
            return SimpleNamespace(returncode=0, stdout=PIN if args[2] == str(tmp_path) else RUNNER)
        return SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(live_smoke, "subprocess", SimpleNamespace(run=git))
    task_id = plan["execution"]["smoke_task_id"]
    def prepare(selected, root):
        return {
            (selected_task, condition): PreparedCondition(
                condition, PublicTask("pilot_helix_001", selected_task, "pilot_helix_001", "Select records."),
                f"{condition} prompt {selected_task}",
            )
            for selected_task in selected["task_ids"] for condition in selected["conditions"]
        }

    monkeypatch.setattr(live_smoke, "prepare_batch_inputs", prepare)
    calls = []

    class TestProvider:
        def __init__(self, **kwargs):
            pass

        def run(self, prompt):
            calls.append(prompt)
            return ProviderResponse(json.dumps({
                "included_record_ids": [], "total_usd_cents": 0,
                "evidence_record_ids": [], "task_relevant_relationships": [],
            }), cost_usd=None, finish_reason="stop", elapsed_ms=12)

    monkeypatch.setattr(live_smoke, "ChatCompletionsProvider", TestProvider)
    args = {
        "root": tmp_path, "batch_id": "pilot", "dataset_commit": PIN,
        "request_ceiling_cents": 2, "base_url": "https://example.invalid/v1", "api_key": "fake",
    }
    result = live_smoke.run_live_smoke(plan, **args)
    assert sorted(calls) == [f"B prompt {task_id}", f"C prompt {task_id}"] and result["run_count"] == 2
    manifest = json.loads(Path(result["manifest_path"]).read_text(encoding="utf-8"))
    assert manifest["reserved_smoke_usd_cents"] == 4 and manifest["git_commit"] == RUNNER
    assert manifest["reserved_scope_repeats_usd_cents"] == 36
    assert manifest["provider_endpoint"] == "https://example.invalid/v1/chat/completions"
    assert set(manifest["prompt_template_sha256"]) == {"B", "C"}
    assert "holds on the reporting date" in manifest["adr_0003_date_instruction"]
    assert all(row["finish_reason"] == "stop" and row["elapsed_ms"] == 12 for row in result["responses"])
    assert manifest["dataset_commit"] == PIN
    assert live_smoke.run_live_smoke(plan, **args) == result
    assert len(calls) == 2

    smoke_scores = tmp_path / "scores.jsonl"
    smoke_scores.write_text("{}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="compatible grader scores"):
        live_smoke.run_live_smoke(plan, smoke_scores=smoke_scores, **args)
    assert len(calls) == 2
    scores = [
        {**json.loads(line), "schema_valid": True, "exact_scope": False, "numerical_correct": True}
        for line in Path(result["artifact_path"]).read_text(encoding="utf-8").splitlines()
    ]
    smoke_scores.write_text(
        "".join(json.dumps(score) + "\n" for score in scores), encoding="utf-8",
    )
    full_run = live_smoke.run_live_smoke(plan, smoke_scores=smoke_scores, **args)
    assert full_run["run_count"] == len(calls) == 18
    assert len(set(calls)) == 18
    assert live_smoke.run_live_smoke(plan, smoke_scores=smoke_scores, **args) == full_run
    assert len(calls) == 18

    smoke_run_id = scores[0]["run_id"]
    one_terminal_row = live_smoke.AttemptStore(Path(result["manifest_path"]).parent)._run_directory(
        smoke_run_id
    ) / "0.json"
    one_terminal_row.unlink()
    with pytest.raises(ValueError, match="reserved without a terminal artifact"):
        live_smoke.run_live_smoke(plan, **args)
    assert len(calls) == 18
