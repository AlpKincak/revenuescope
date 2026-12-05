import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


def test_fixture_batch_cli_writes_replayable_atlas_artifacts(tmp_path):
    root = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not root:
        pytest.skip("Requires Alp's shared data loaders and the Atlas export")
    config = json.loads(
        (Path(__file__).resolve().parents[2] / "configs/atlas.smoke.json").read_text(encoding="utf-8")
    )
    config_path = tmp_path / "smoke.json"
    artifact = tmp_path / "rows.jsonl"
    config["artifact_path"] = str(artifact)
    config_path.write_text(json.dumps(config), encoding="utf-8")
    command = [
        sys.executable, "-m", "revenuescope.runner", "--mock-batch", "--dataset-root", root,
        "--config", str(config_path), "--split", "dev", "--conditions", "B,C",
        "--batch-id", "atlas-smoke",
    ]
    result = subprocess.run(command, check=True, capture_output=True, text=True)
    summary = json.loads(result.stdout)
    assert summary["mode"] == "offline-mock" and summary["run_count"] == 6
    manifest = Path(summary["manifest_path"])
    assert json.loads(manifest.read_bytes())["dataset_version"] == "visible-prompt-snapshot"
    before = artifact.read_bytes()
    assert len(before.splitlines()) == 6
    assert {json.loads(row)["condition"] for row in before.splitlines()} == {"B", "C"}
    assert all(json.loads(row)["status"] == "completed" for row in before.splitlines())

    repeated = subprocess.run(command, check=True, capture_output=True, text=True)
    assert json.loads(repeated.stdout) == summary
    assert artifact.read_bytes() == before
    changed = subprocess.run([*command, "--seed", "1"], capture_output=True, text=True)
    assert changed.returncode != 0
    assert artifact.read_bytes() == before


def test_atlas_grader_handoff_uses_each_conditions_id_namespace(tmp_path):
    root = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not root:
        pytest.skip("Requires Alp's shared data loaders and the Atlas export")
    config = json.loads(
        (Path(__file__).resolve().parents[2] / "configs/atlas.grader-smoke.json").read_text(
            encoding="utf-8",
        )
    )
    artifact = tmp_path / "grader-smoke.jsonl"
    config["artifact_path"] = str(artifact)
    config_path = tmp_path / "grader-smoke.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    subprocess.run([
        sys.executable, "-m", "revenuescope.runner", "--mock-batch", "--dataset-root", root,
        "--config", str(config_path), "--split", "dev", "--conditions", "B,C",
        "--batch-id", "atlas-grader-smoke",
    ], check=True, capture_output=True, text=True)
    rows = {row["condition"]: row for row in map(json.loads, artifact.read_bytes().splitlines())}
    assert set(rows) == {"B", "C"}
    for condition, record, evidence in [
        ("B", "crm:opp_001", "crm:opp_001"),
        ("C", "D001", "oracle:rec_d001"),
    ]:
        assert rows[condition]["status"] == "completed"
        assert rows[condition]["submission_parsed"] == {
            "included_record_ids": [record],
            "evidence_record_ids": [evidence],
            "total_usd_cents": 12000000,
            "task_relevant_relationships": [],
        }
