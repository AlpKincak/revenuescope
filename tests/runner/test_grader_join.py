"""Exercise Luc's real grader when both teammate packages are available."""

import os
from pathlib import Path

import pytest

from revenuescope.runner.conditions import build_condition_c
from revenuescope.runner.inputs import load_oracle_facts, load_public_task, load_visible_records
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.offline import run_mock_search_attempt
from revenuescope.runner.records import run_condition_attempt


def test_luc_grader_joins_oracle_scope_and_tool_retrieval():
    root = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not root:
        pytest.skip("Requires Alp's Atlas export and Luc's grader")
    grader = pytest.importorskip("revenuescope.grading.io")
    context = pytest.importorskip("revenuescope.grading.context")
    atlas = Path(root) / "fixtures" / "atlas"
    task = load_public_task(atlas, "dev_atlas_001_t02")
    records = load_visible_records(atlas)
    oracle = load_oracle_facts(atlas)
    common = {"batch_id": "scope-handoff", "model_id": "mock"}

    def retrieve_and_submit(prompt, session):
        assert session.get_record("crm", "crm:opp_001")["error"] is None
        assert session.submit_answer({
            "included_record_ids": ["crm:opp_001"],
            "total_usd_cents": 12000000,
            "evidence_record_ids": ["crm:opp_001"],
            "task_relevant_relationships": [],
        })["accepted"]

    def exhaust_without_submitting(prompt, session):
        session.get_record("crm", "crm:opp_001")

    rows = [
        run_mock_search_attempt(task, records, retrieve_and_submit, max_tool_calls=2, **common),
        run_condition_attempt(MockProvider("correct", condition="C"), build_condition_c(task, oracle), **common),
        run_mock_search_attempt(
            task, records, exhaust_without_submitting, max_tool_calls=1,
            batch_id="budget-failure", model_id="mock",
        ),
    ]

    # Only the offline grader opens answer keys. The prompts above use public inputs.
    bundle = context.load_environment(atlas)
    scores = grader.grade_rows(rows, bundle, score_relationships=False)
    by_id = {score["run_id"]: score for score in scores}
    for row in rows[:2]:
        score = by_id[row["run_id"]]
        assert score["exact_scope"] is True and score["numerical_correct"] is True
    assert by_id[rows[0]["run_id"]]["retrieved_source_ids"] == ["crm:opp_001"]
    exhausted = by_id[rows[2]["run_id"]]
    assert exhausted["operational_category"] == "model_attempt"
    assert exhausted["exact_scope"] is False
    assert exhausted["failure_tags"] == ["budget_exhausted"]
