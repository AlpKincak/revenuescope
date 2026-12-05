import json
import os
from pathlib import Path

import pytest

from revenuescope.runner import managed_agent
from revenuescope.runner.managed_bundle import build_bundle
from revenuescope.runner.managed_collect import collect_pair
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.plan import preview_plan


def test_hosted_bundle_uses_one_managed_request_per_condition(tmp_path, monkeypatch):
    export = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not export:
        pytest.skip("Requires Alp's pinned export")
    pytest.importorskip("revenuescope.data.io")
    root = Path(export)
    from subprocess import check_output

    pin = check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    plan_path = Path(__file__).resolve().parents[2] / "configs/pilot.proposed.json"
    plan = preview_plan(plan_path, split="pilot", condition_list="B,C")
    bundle = tmp_path / "smoke"
    result = build_bundle(
        plan, root=root, destination=bundle, dataset_commit=pin,
        batch_id="test-helix", request_ceiling_cents=2,
    )
    assert result["dataset_commit"] == pin
    assert result["reserved_smoke_usd_cents"] == 4
    paths = list(bundle.glob("dataset/*/environment/smoke-cell.json"))
    assert len(paths) == 2
    assert not list(bundle.rglob("private"))
    assert "OPENAI_API_KEY: modal-model-key" in (
        bundle / "revenuescope-helix-smoke/contract.yaml"
    ).read_text(encoding="utf-8")
    calls = []

    class FakeProvider:
        def __init__(self, **kwargs):
            assert kwargs["api_key"] == "fake"

        def run(self, prompt):
            calls.append(prompt)
            return ProviderResponse(
                '{"included_record_ids":[],"total_usd_cents":0,"evidence_record_ids":[],'
                '"task_relevant_relationships":[]}', finish_reason="stop", elapsed_ms=12,
            )

    monkeypatch.setattr(managed_agent, "ChatCompletionsProvider", FakeProvider)
    rows = []
    for path in paths:
        cell = json.loads(path.read_text(encoding="utf-8"))
        assert "holds on the reporting date" in cell["prompt"]
        output = tmp_path / cell["condition"]
        managed_agent.run_cell(cell, model_id=plan["model_ids"][0], api_key="fake", output=output)
        with pytest.raises(FileExistsError):
            managed_agent.run_cell(cell, model_id=plan["model_ids"][0], api_key="fake", output=output)
        rows.append(json.loads((output / "raw.jsonl").read_text(encoding="utf-8")))
    assert {row["condition"] for row in rows} == {"B", "C"}
    assert len({row["run_id"] for row in rows}) == len(calls) == 2
    assert all(row["usage"]["finish_reason"] == "stop" for row in rows)
    combined = tmp_path / "combined"
    args = {
        "manifest": bundle / "manifest.json", "b_artifacts": tmp_path / "B",
        "c_artifacts": tmp_path / "C", "destination": combined,
    }
    receipt = collect_pair(**args)
    assert receipt["ready_for_scoring"]
    assert [entry["condition"] for entry in receipt["responses"]] == ["B", "C"]
    assert (combined / "raw.jsonl").read_bytes() == (
        (tmp_path / "B/raw.jsonl").read_bytes() + (tmp_path / "C/raw.jsonl").read_bytes()
    )
    assert (combined / "manifest.json").read_bytes() == (bundle / "manifest.json").read_bytes()
    assert collect_pair(**args) == receipt
    with pytest.raises(ValueError, match="raw identity"):
        collect_pair(**{**args, "c_artifacts": tmp_path / "B", "destination": tmp_path / "rejected"})
    assert not (tmp_path / "rejected").exists()
