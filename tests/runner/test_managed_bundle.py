import json
import os
from pathlib import Path

import pytest

from revenuescope.runner import managed_agent
from revenuescope.runner.adr0005_grader_input import prepare_grader_input
from revenuescope.runner.managed_bundle import build_bundle
from revenuescope.runner.managed_collect import collect_pair, collect_pilot, collect_reportable
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.plan import preview_plan


@pytest.fixture(autouse=True)
def _configured_endpoint(monkeypatch):
    # No endpoint is built into the runner; these tests use a placeholder (see test_managed_bundle_endpoint.py).
    monkeypatch.setenv("REVENUESCOPE_PROVIDER_BASE_URL", "https://provider.example/v1")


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
    monkeypatch.setattr(managed_agent, "HISTORICAL_EXECUTION_ENABLED", True)   # legacy re-check only (A10)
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


@pytest.mark.parametrize("json_mode", [False, True])
def test_calibration_bundle_only_uses_helix_and_excludes_both_rows(tmp_path, monkeypatch, json_mode):
    export = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not export:
        pytest.skip("Requires Alp's pinned export")
    pytest.importorskip("revenuescope.data.io")
    from subprocess import check_output

    root = Path(export)
    pin = check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    path = Path(__file__).resolve().parents[2] / "configs/helix.adr-0005-calibration.json"
    plan = preview_plan(path, split="pilot", condition_list="B,C")
    bundle = tmp_path / "calibration"
    result = build_bundle(
        plan, root=root, destination=bundle, dataset_commit=pin, batch_id="test-calibration",
        request_ceiling_cents=2, calibration=not json_mode, json_calibration=json_mode,
    )
    assert result["task_ids"] == ["pilot_helix_001_t02"]
    assert result["excluded_from_results"]
    assert result["response_format"] == ({"type": "json_object"} if json_mode else None)
    paths = list(bundle.glob("dataset/*/environment/smoke-cell.json"))
    assert len(paths) == 2

    class FakeProvider:
        def __init__(self, **kwargs):
            assert kwargs["json_object"] is json_mode

        def run(self, prompt):
            assert "Return only the JSON object, with no Markdown fences." in prompt
            return ProviderResponse(
                '```json\n{"included_record_ids":[],"total_usd_cents":0,"evidence_record_ids":[],'
                '"task_relevant_relationships":[]}\n```', finish_reason="stop", elapsed_ms=12,
            )

    monkeypatch.setattr(managed_agent, "ChatCompletionsProvider", FakeProvider)
    monkeypatch.setattr(managed_agent, "HISTORICAL_EXECUTION_ENABLED", True)   # legacy re-check only (A10)
    for candidate in paths:
        cell = json.loads(candidate.read_text(encoding="utf-8"))
        managed_agent.run_cell(
            cell, model_id=plan["model_ids"][0], api_key="fake", output=tmp_path / cell["condition"],
        )
    receipt = collect_pair(
        manifest=bundle / "manifest.json", b_artifacts=tmp_path / "B",
        c_artifacts=tmp_path / "C", destination=tmp_path / "handoff",
    )
    assert receipt["ready_for_scoring"]
    assert {row["extraction"] for row in receipt["responses"]} == {"fenced"}

    pilot_plan = preview_plan(path.with_name("pilot.proposed.json"), split="pilot", condition_list="B,C")
    args = {
        "root": root, "dataset_commit": pin, "batch_id": "test-pilot-after-calibration",
        "request_ceiling_cents": 2, "pilot_after_calibration": tmp_path / "handoff",
    }
    destination = tmp_path / "pilot"
    promoted = build_bundle(pilot_plan, destination=destination, **args)
    assert promoted["mode"] == "valkyrie-adr0005-pilot"
    assert promoted["excluded_from_results"] is False
    assert promoted["calibration_batch_id"] == "test-calibration"
    assert promoted["response_format"] == result["response_format"]
    assert len(list(destination.glob("dataset/*/environment/smoke-cell.json"))) == 18
    changed = {**pilot_plan, "limits": {**pilot_plan["limits"], "max_output_tokens": 8192}}
    with pytest.raises(ValueError, match="settings do not match"):
        build_bundle(changed, destination=tmp_path / "mismatched", **args)

    pilot_cells = sorted(destination.glob("dataset/*/environment/smoke-cell.json"))
    download = tmp_path / "pilot-download"

    def simulate(cell_path):
        cell = json.loads(cell_path.read_text(encoding="utf-8"))
        managed_agent.run_cell(
            cell, model_id=pilot_plan["model_ids"][0], api_key="fake",
            output=download / cell_path.parents[1].name / "scope",
        )

    for cell_path in pilot_cells[:3]:
        simulate(cell_path)
    collect_args = {"manifest": destination / "manifest.json", "downloaded": download}
    partial = collect_pilot(**collect_args, destination=tmp_path / "partial")
    assert partial["collected_rows"] == 3 and len(partial["missing_cells"]) == 15
    assert not partial["batch_complete"]
    with pytest.raises(ValueError, match="15 cells missing"):
        collect_pilot(**collect_args, destination=tmp_path / "require-all", require_complete=True)
    for cell_path in pilot_cells[3:]:
        simulate(cell_path)
    full = collect_pilot(**collect_args, destination=tmp_path / "full", require_complete=True)
    assert full["batch_complete"] and full["collected_rows"] == 18
    assert full["missing_cells"] == []
    assert not (tmp_path / "require-all").exists()
    assert len((tmp_path / "partial/raw.jsonl").read_bytes().splitlines()) == 3
    with pytest.raises(ValueError, match="reportable 9-task"):
        collect_pilot(
            manifest=bundle / "manifest.json", downloaded=download, destination=tmp_path / "not-pilot",
        )

    heldout_plan = preview_plan(path.with_name("heldout.adr0005-bc.json"), split="heldout", condition_list="B,C")
    heldout = tmp_path / "heldout"
    heldout_args = {
        "root": root, "dataset_commit": pin, "batch_id": "test-heldout",
        "request_ceiling_cents": 2, "heldout_after_calibration": tmp_path / "handoff",
    }
    heldout_manifest = build_bundle(heldout_plan, destination=heldout, **heldout_args)
    assert heldout_manifest["conditions_omitted"] == ["A"]
    assert heldout_manifest["calibration_dataset_commit"] == pin
    assert heldout_manifest["response_format"] == result["response_format"]
    missing_task = {**heldout_plan, "task_ids": heldout_plan["task_ids"][:-1]}
    with pytest.raises(ValueError, match="all 24 tasks"):
        build_bundle(missing_task, destination=tmp_path / "missing-task", **heldout_args)

    heldout_cells = sorted(heldout.glob("dataset/*/environment/smoke-cell.json"))
    assert len(heldout_cells) == 48
    download = tmp_path / "heldout-download"
    simulate(heldout_cells[0])
    heldout_collect = {
        "manifest": heldout / "manifest.json", "downloaded": download, "split": "heldout",
    }
    partial = collect_reportable(
        **heldout_collect, destination=tmp_path / "heldout-partial", require_complete=False,
    )
    assert partial["expected_rows"] == 48 and len(partial["missing_cells"]) == 47
    for cell_path in heldout_cells[1:]:
        simulate(cell_path)
    heldout_full = tmp_path / "heldout-full"
    full = collect_reportable(**heldout_collect, destination=heldout_full, require_complete=True)
    assert full["batch_complete"] and full["collected_rows"] == 48
    raw = heldout_full / "raw.jsonl"
    original = raw.read_bytes()
    audit = prepare_grader_input(
        raw=raw, manifest=heldout_full / "manifest.json", output=tmp_path / "heldout-grader",
    )
    assert not audit["excluded_from_results"]
    assert len(audit["rows"]) == 48 and raw.read_bytes() == original
