import json

import pytest

from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.extraction import extract_submission
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.records import run_condition_attempt


@pytest.mark.parametrize(("text", "method"), [
    (' {"a": 1}\n', "bare"),
    ('```json\n{"a": 1}\n```', "fenced"),
    ('  ~~~JSON\r\n{"a": 1}\r\n~~~\r\n', "fenced"),
    ('````\n{"a": 1}\n````', "fenced"),
])
def test_extract_exactly_one_json_object(text, method):
    assert extract_submission(text) == ({"a": 1}, method)


@pytest.mark.parametrize("text", [
    '[{"a": 1}]',
    'Here it is:\n```json\n{"a": 1}\n```',
    '```json\n{"a": 1}\n```\nThanks',
    '```json\n{"a": 1}\n```\n```json\n{"a": 2}\n```',
    '```json\n{"a": 1}\n~~~',
    '```json\n{"a": 1,}\n```',
    '```json\n{"a": 1, "a": 2}\n```',
    '```json\n{"a": NaN}\n```',
    '{"a": 1} {"b": 2}',
])
def test_extraction_rejects_ambiguous_or_malformed_contents(text):
    with pytest.raises(ValueError):
        extract_submission(text)


@pytest.mark.parametrize(("policy", "amount", "status", "extraction"), [
    ("strict-json", 12, "invalid_output", None),
    ("adr-0005", 12, "completed", "fenced"),
    ("adr-0005", "12", "invalid_output", "fenced"),
])
def test_runner_preserves_raw_and_never_repairs_totals(policy, amount, status, extraction):
    answer = {
        "included_record_ids": ["crm:opp_001"], "total_usd_cents": amount,
        "evidence_record_ids": [], "task_relevant_relationships": [],
    }
    raw = f"```json\n{json.dumps(answer)}\n```"

    class Provider:
        def run(self, prompt):
            return ProviderResponse(raw, finish_reason="stop")

    task = PublicTask("pilot_world", "pilot_world_t01", "pilot_world", "Select records.")
    row = run_condition_attempt(
        Provider(), PreparedCondition("B", task, task.objective, policy),
        batch_id="synthetic", model_id="mock",
    )
    assert row["status"] == status and row["submission_raw"] == raw
    assert row.get("extraction") == extraction
    if policy == "strict-json":
        assert "extraction" not in row
    assert row["submission_parsed"] == (answer if status == "completed" else None)
