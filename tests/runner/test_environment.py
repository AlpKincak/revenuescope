import pytest

from revenuescope.runner.environment import SearchSession
from revenuescope.runner.conditions import PublicTask
from revenuescope.runner.offline import run_mock_search_attempt


RECORDS = [
    {"app": "crm", "record_id": "crm:002", "title": "Atlas"},
    {"app": "crm", "record_id": "crm:003", "title": "Atlas Europe"},
    {"app": "crm", "record_id": "crm:001", "title": "Atlas US", "fields": {"status": "open"}},
    {"app": "finance", "record_id": "finance:001", "title": "Atlas Europe"},
]


def test_search_ranks_pages_and_logs_every_returned_record():
    session = SearchSession(RECORDS, max_tool_calls=6, page_size=1, max_results=2)
    first = session.search("crm", "ATLAS Europe")
    assert [record["record_id"] for record in first["records"]] == ["crm:003"]
    cursor = first["next_cursor"]
    assert session.search("finance", "atlas europe", cursor)["error"] == "invalid_cursor"
    assert session.search("crm", "atlas", cursor)["error"] == "invalid_cursor"
    second = session.search("crm", "europe atlas", cursor)
    assert [record["record_id"] for record in second["records"]] == ["crm:001"]
    assert second["next_cursor"] is None
    assert [row["result_record_ids"] for row in session.trace] == [
        ["crm:003"], [], [], ["crm:001"],
    ]
    reversed_input = SearchSession(reversed(RECORDS), max_tool_calls=1, page_size=1, max_results=2)
    assert reversed_input.search("crm", "europe atlas") == first


def test_get_only_returns_visible_records_and_copies_results():
    session = SearchSession(RECORDS, max_tool_calls=5)
    assert session.get_record("finance", "crm:001")["error"] == "record_not_found"
    assert session.get_record("crm", "../answer.json")["error"] == "record_not_found"
    assert session.get_record([], [])["error"] == "record_not_found"
    record = session.get_record("crm", "crm:001")["record"]
    record["fields"]["status"] = "closed"
    assert session.get_record("crm", "crm:001")["record"]["fields"] == {"status": "open"}


def test_search_empty_invalid_and_budget_exhaustion():
    session = SearchSession(RECORDS, max_tool_calls=4)
    assert session.search("slack", "Atlas") == {"records": [], "next_cursor": None, "error": None}
    assert session.search("crm", "!!!")["error"] == "invalid_query"
    assert session.search("crm", "atlas", [])["error"] == "invalid_cursor"
    assert session.search([], "atlas")["error"] == "unknown_app"
    assert session.get_record("crm", "crm:001")["error"] == "tool_budget_exhausted"
    assert len(session.trace) == 4


def test_submit_validates_shape_and_terminates_one_session():
    session = SearchSession(RECORDS, max_tool_calls=4)
    assert session.submit_answer({})["error"] == "invalid_submission_schema"
    answer = {
        "included_record_ids": [],
        "total_usd_cents": 0,
        "evidence_record_ids": [],
        "task_relevant_relationships": [],
    }
    assert session.submit_answer(answer) == {"accepted": True, "error": None}
    answer["total_usd_cents"] = 5
    assert session.submission["total_usd_cents"] == 0
    assert session.search("crm", "Atlas")["error"] == "already_submitted"
    assert SearchSession(RECORDS, max_tool_calls=1).submission is None


def test_private_field_rejected_at_index_boundary():
    with pytest.raises(ValueError, match="visible source-record"):
        SearchSession([dict(RECORDS[0], answer_key={})], max_tool_calls=1)


def test_mock_a_attempt_emits_submission_and_trace():
    def drive_tools(prompt, tools):
        assert "Select the Atlas opportunity." in prompt
        assert "Atlas Europe" not in prompt
        result = tools.search("crm", "Atlas Europe")
        record_id = result["records"][0]["record_id"]
        assert tools.get_record("crm", record_id)["error"] is None
        tools.submit_answer({
            "included_record_ids": [record_id],
            "total_usd_cents": 200,
            "evidence_record_ids": [record_id],
            "task_relevant_relationships": [],
        })

    row = run_mock_search_attempt(
        PublicTask("world", "t1", "pair", "Select the Atlas opportunity."),
        RECORDS, drive_tools, max_tool_calls=3, batch_id="test", model_id="mock",
    )
    assert row["condition"] == "A"
    assert row["status"] == "completed"
    assert row["submission_parsed"]["included_record_ids"] == ["crm:003"]
    assert row["usage"]["tool_calls"] == 3
    assert [entry["tool_name"] for entry in row["tool_trace"]] == [
        "search_crm", "get_record", "submit_answer",
    ]


def test_mock_a_attempt_records_exhaustion_without_a_submission():
    def drive_tools(prompt, tools):
        tools.search("crm", "Atlas")
        assert tools.search("crm", "Europe")["error"] == "tool_budget_exhausted"

    row = run_mock_search_attempt(
        PublicTask("world", "t1", "pair", "Select the Atlas opportunity."),
        RECORDS, drive_tools, max_tool_calls=1, batch_id="test", model_id="mock",
    )
    assert row["status"] == "budget_exhausted"
    assert row["submission_raw"] is None
    assert row["usage"]["tool_calls"] == 1
    assert row["tool_trace"][0]["result_record_ids"]
