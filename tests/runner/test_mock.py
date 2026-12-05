import json
import subprocess
import sys

import pytest
from jsonschema import Draft202012Validator

from revenuescope.runner.mock import MockProvider, ProviderResponse
from revenuescope.runner.records import RAW_VALIDATOR, SCHEMA, run_mock_attempt


def test_cli_emits_four_schema_valid_atlas_attempts():
    result = subprocess.run(
        [sys.executable, "-m", "revenuescope.runner", "--mock", "--batch-id", "test"],
        check=True, capture_output=True, text=True,
    )
    Draft202012Validator.check_schema(SCHEMA)
    rows = [json.loads(line) for line in result.stdout.splitlines()]
    for row in rows:
        RAW_VALIDATOR.validate(row)
        assert row["attempt_index"] == 0
        assert row["task_id"] == "dev_atlas_001_t02"
        assert row["run_id"].startswith("test/")
        assert row["tool_trace"] == []
    correct, wrong, malformed, error = rows
    assert len({row["run_id"] for row in rows}) == 4
    assert [row["status"] for row in rows] == [
        "completed", "completed", "invalid_output", "provider_error",
    ]
    assert correct["submission_parsed"]["included_record_ids"] == ["crm:opp_001"]
    assert wrong["submission_parsed"]["included_record_ids"] == ["crm:opp_003", "crm:opp_004"]
    assert correct["submission_parsed"]["total_usd_cents"] == 12000000
    assert wrong["submission_parsed"]["total_usd_cents"] == 12000000
    assert malformed["submission_raw"] == '{"included_record_ids":'
    assert malformed["submission_parsed"] is None
    assert error["submission_raw"] is None
    assert error["error"] == "Simulated provider error"


@pytest.mark.parametrize("amount", ["1.0", "true", "NaN", "1, \"total_usd_cents\": 2"])
def test_invalid_monetary_input_is_preserved(amount):
    original = MockProvider("correct").run("").submission_raw
    raw = original.replace("12000000", amount)

    class InvalidProvider:
        def run(self, objective):
            return ProviderResponse(raw)

    row = run_mock_attempt(InvalidProvider(), batch_id="test", case="correct")
    assert row["status"] == "invalid_output"
    assert row["submission_raw"] == raw
    assert row["submission_parsed"] is None
