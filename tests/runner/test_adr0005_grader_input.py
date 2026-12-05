import json
import os
from pathlib import Path

import pytest

from revenuescope.runner.adr0005_grader_input import prepare_grader_input
from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.records import run_condition_attempt


def artifacts(tmp_path):
    task = PublicTask(
        "pilot_helix_001", "pilot_helix_001_t02", "pilot_helix_001", "Synthetic grader check.",
    )
    inner = '{"included_record_ids":[],"total_usd_cents":0,"evidence_record_ids":[],"task_relevant_relationships":[]}'
    responses = {"B": f"```json\n{inner}\n```", "C": inner}

    class Provider:
        def __init__(self, condition):
            self.condition = condition

        def run(self, prompt):
            return ProviderResponse(responses[self.condition], finish_reason="stop")

    rows = [
        run_condition_attempt(
            Provider(condition), PreparedCondition(condition, task, task.objective, "adr-0005"),
            batch_id="synthetic-adr0005", model_id="mock",
        )
        for condition in responses
    ]
    manifest = {
        "batch_id": "synthetic-adr0005", "submission_policy": "adr-0005",
        "mode": "valkyrie-adr0005-calibration", "excluded_from_results": True,
        "planned_cells": [
            {"task_id": task.task_id, "model_id": "mock", "condition": condition, "repeat_index": 0}
            for condition in responses
        ],
    }
    raw = tmp_path / "raw.jsonl"
    raw.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return raw, manifest_path, inner


def test_frozen_grader_view_preserves_original_raw_text_and_records_provenance(tmp_path):
    raw, manifest, inner = artifacts(tmp_path)
    before = raw.read_bytes()
    destination = tmp_path / "derived"
    args = {"raw": raw, "manifest": manifest, "output": destination}
    audit = prepare_grader_input(**args)
    assert prepare_grader_input(**args) == audit
    derived = list(map(json.loads, (destination / "grader-input.jsonl").read_bytes().splitlines()))
    assert [row["submission_raw"] for row in derived] == [inner, inner]
    assert [row["extraction"] for row in audit["rows"]] == ["fenced", "bare"]
    assert all("extraction" not in row for row in derived)
    assert audit["excluded_from_results"]
    assert raw.read_bytes() == before


def test_adapter_refuses_legacy_smoke_and_inconsistent_extraction(tmp_path):
    raw, manifest, _ = artifacts(tmp_path)
    rows = list(map(json.loads, raw.read_bytes().splitlines()))
    rows[0]["extraction"] = "bare"
    raw.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    with pytest.raises(ValueError, match="extraction method|Extraction method"):
        prepare_grader_input(raw=raw, manifest=manifest, output=tmp_path / "bad")
    original = json.loads(manifest.read_text(encoding="utf-8"))
    manifest.write_text(json.dumps({**original, "mode": "valkyrie-live-smoke"}), encoding="utf-8")
    with pytest.raises(ValueError, match="never the original strict smoke"):
        prepare_grader_input(raw=raw, manifest=manifest, output=tmp_path / "strict")
    assert not (tmp_path / "bad").exists() and not (tmp_path / "strict").exists()


def test_frozen_luc_grader_accepts_derived_rows_on_synthetic_calibration(tmp_path):
    export = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not export:
        pytest.skip("Requires the pinned export and Luc's grader")
    grader = pytest.importorskip("revenuescope.grading.io")
    context = pytest.importorskip("revenuescope.grading.context")
    raw, manifest, _ = artifacts(tmp_path)
    output = tmp_path / "derived"
    prepare_grader_input(raw=raw, manifest=manifest, output=output)
    rows = grader.read_jsonl(output / "grader-input.jsonl")
    pinned = Path(export) / "data" / "pilot" / "pilot_helix_001"
    scores = grader.grade_rows(rows, context.load_environment(pinned))
    assert {row["condition"] for row in scores} == {"B", "C"}
    assert all(row["schema_valid"] is True and row["exact_scope"] is False for row in scores)
