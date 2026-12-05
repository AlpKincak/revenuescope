"""Optional runner smoke test against a checkout of Alp's exported fixtures."""

import json
import os
from pathlib import Path

import pytest

from revenuescope.runner.conditions import build_condition_b, build_condition_c
from revenuescope.runner.inputs import load_oracle_facts, load_public_task, load_visible_records
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.offline import run_mock_search_attempt
from revenuescope.runner.records import run_condition_attempt


def test_atlas_pilot_and_heldout_export_smoke():
    root_path = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not root_path:
        pytest.skip("Set REVENUESCOPE_EXPORT_ROOT to a checkout containing Alp's exports")
    root = Path(root_path)
    empty_submission = {
        "included_record_ids": [], "total_usd_cents": 0,
        "evidence_record_ids": [], "task_relevant_relationships": [],
    }

    class ExportMock:
        def run(self, prompt):
            return ProviderResponse(json.dumps(empty_submission))

    def atlas_search(prompt, tools):
        for app in ("crm", "slack", "finance"):
            found = tools.search(app, "Atlas")
            assert found["records"], app
            assert tools.get_record(app, found["records"][0]["record_id"])["error"] is None
        assert tools.submit_answer(empty_submission)["accepted"]

    counts = {"A": 0, "B": 0, "C": 0}
    pilot = sorted(path for path in (root / "data/pilot").iterdir() if path.is_dir())
    heldout = sorted(path for path in (root / "data/heldout").iterdir() if path.is_dir())
    assert len(pilot) == 3 and len(heldout) >= 5
    environments = [root / "fixtures/atlas", *pilot, *heldout]
    for environment in environments:
        records = load_visible_records(environment)
        oracle = load_oracle_facts(environment)
        paths = sorted((environment / "visible/tasks").glob("*.json"))
        assert len(paths) == 3
        for path in paths:
            task = load_public_task(environment, path.stem)
            for prepared in (build_condition_b(task, records), build_condition_c(task, oracle)):
                row = run_condition_attempt(
                    ExportMock(), prepared, batch_id="export-smoke", model_id="mock",
                )
                assert row["status"] == "completed"
                counts[row["condition"]] += 1
            if environment.name == "atlas":
                row = run_mock_search_attempt(
                    task, records, atlas_search, max_tool_calls=7,
                    batch_id="export-smoke", model_id="mock",
                )
                assert row["status"] == "completed"
                assert row["usage"]["tool_calls"] == 7
                counts["A"] += 1
    assert counts == {"A": 3, "B": 3 * len(environments), "C": 3 * len(environments)}
