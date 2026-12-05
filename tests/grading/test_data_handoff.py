"""Optional, read-only cross-contract tests against an explicit Alp checkout.

REVENUESCOPE_DATA_ROOT=/path/to/alp/checkout uv run --locked python -m pytest -q tests/grading/test_data_handoff.py
"""

import copy
import json
import os
from pathlib import Path

import pytest

from revenuescope.grading.context import load_environment
from revenuescope.grading.io import grade_rows
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.records import run_mock_attempt


DATA_ROOT = os.environ.get("REVENUESCOPE_DATA_ROOT")
pytestmark = pytest.mark.skipif(not DATA_ROOT, reason="Explicit Alp checkout not supplied")
REVIEW = json.loads((Path(__file__).resolve().parents[2] /
                     "fixtures/atlas/expected/independent-review.json").read_text())


@pytest.mark.parametrize("answer", REVIEW["tasks"], ids=lambda answer: answer["task_id"])
@pytest.mark.parametrize("condition", ["A", "B", "C"])
def test_blind_team_answers_against_alp_artifacts(answer, condition):
    env = answer["task_id"].rsplit("_t", 1)[0]
    relative = "fixtures/atlas" if env == "dev_atlas_001" else f"data/pilot/{env}"
    bundle = load_environment(Path(DATA_ROOT) / relative)
    mapping = {item["local_id"]: item["canonical_id"] for item in bundle["id_map"]["mappings"]}
    key = next(key for key in bundle["keys"] if key["task_id"] == answer["task_id"])
    assert sorted({mapping[rid] for rid in answer["included_record_ids"]}) == key["included_canonical_ids"]
    assert answer["total_usd_cents"] == key["total_usd_cents"]
    run = run_mock_attempt(MockProvider("correct"), batch_id="offline-grader-fixture", case="correct")
    run.update(environment_id=env, task_id=answer["task_id"], pair_group_id=env, condition=condition,
               run_id=f"offline-grader-fixture/{answer['task_id']}/mock:hand-review/{condition}/0")
    submission = copy.deepcopy(run["submission_parsed"])
    submission["included_record_ids"] = [mapping[rid] for rid in answer["included_record_ids"]] if condition == "C" else answer["included_record_ids"]
    submission["total_usd_cents"] = answer["total_usd_cents"]
    submission["evidence_record_ids"] = key["oracle_sufficient_evidence_sets" if condition == "C" else "sufficient_evidence_sets"][0]
    run.update(submission_parsed=submission, submission_raw=json.dumps(submission))
    if condition == "A":
        # Supplied trace fixture, not a claim that Layla's search wrapper exists or retrieves these.
        run["tool_trace"] = [dict(tool_name="search_crm", result_record_ids=bundle["visibility"]["A"]["source_ids"], error=None)]
    result, = grade_rows([run], bundle)
    assert result["exact_scope"] is True and result["strict_success"] is True
    assert result["gross_scope_error_cents"] == 0
    assert result["evidence_complete"] is True
    assert result["required_relationship_recall"] == 0  # No relationships submitted for these scope fixtures.


def test_adr0003_accepts_all_task_key_annotations():
    root = Path(DATA_ROOT)
    environments = [root / "fixtures/atlas", *sorted((root / "data/pilot").iterdir()),
                    *sorted((root / "data/heldout").iterdir())]
    checked = []
    for env in environments:
        bundle = load_environment(env)
        for key in bundle["keys"]:
            eid, tid = key["environment_id"], key["task_id"]
            run = run_mock_attempt(MockProvider("correct"), batch_id="key-annotations", case="correct")
            run.update(environment_id=eid, task_id=tid, pair_group_id=eid, condition="C",
                       run_id=f"key-annotations/{tid}/mock:annotations/C/0")
            assertions = [dict(edge, supporting_record_ids=[])
                          for group in key["required_relationship_groups"]
                          for alternative in group["alternatives"] for edge in alternative]
            assertions.extend(dict(edge, supporting_record_ids=[]) for edge in key.get("optional_relationships", []))
            submission = dict(included_record_ids=key["included_canonical_ids"],
                              total_usd_cents=key["total_usd_cents"], evidence_record_ids=[],
                              task_relevant_relationships=assertions)
            run.update(submission_parsed=submission, submission_raw=json.dumps(submission))
            result, = grade_rows([run], bundle)
            assert result["required_relationship_recall"] == 1, tid
            assert result["factual_relationship_precision"] == 1, tid
            assert result["irrelevant_assertion_count"] == 0, tid
            checked.append(tid)
    assert len(checked) == len(set(checked)) > 0
