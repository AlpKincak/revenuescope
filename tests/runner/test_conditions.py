import json

import pytest

from revenuescope.runner.conditions import (
    PROMPT_V2_INSTRUCTIONS, PublicTask, build_condition_a, build_condition_b, build_condition_c,
)
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.records import run_condition_attempt


TASK = PublicTask("dev_world", "dev_world_t01", "dev_pair", "Select the open direct pipeline.")
RAW_RECORDS = [
    {"app": "finance", "record_id": "finance:ref_001", "fields": {"status": "open"}},
    {"app": "crm", "record_id": "crm:opp_002", "fields": {"value_usd_cents": 500}},
    {"app": "crm", "record_id": "crm:opp_001", "fields": {"value_usd_cents": 200}},
]
ORACLE_FACTS = {
    "schema_version": "1.0.0",
    "environment_id": "dev_world",
    "completeness_note": "Includes all facts.",
    "relation_vocabulary": {"end_customer_of": "company to financial record"},
    "entities": [],
    "identity_mappings": [
        {"local_id": "crm:opp_001", "canonical_id": "D001", "kind": "financial_record"},
    ],
    "financial_records": [
        {"oracle_fact_id": "oracle:opp_001", "id": "D001", "status": "open", "value_usd_cents": 200},
        {"oracle_fact_id": "oracle:opp_002", "id": "D002", "status": "open", "value_usd_cents": 500},
    ],
    "relationships": [
        {
            "oracle_fact_id": "oracle:edge_001",
            "source_id": "E001", "relation_type": "end_customer_of", "target_id": "D001",
            "valid_from": None, "valid_to": None,
        },
    ],
}


def test_b_has_stable_app_and_record_order():
    prepared = build_condition_b(TASK, RAW_RECORDS)
    assert prepared == build_condition_b(TASK, reversed(RAW_RECORDS))
    context = json.loads(prepared.prompt.split("Raw application records:\n", 1)[1])
    assert [app["app"] for app in context] == ["crm", "slack", "finance"]
    assert context[0]["records"] == [RAW_RECORDS[2], RAW_RECORDS[1]]
    assert context[1]["records"] == []
    assert context[2]["records"] == [RAW_RECORDS[0]]
    assert "oracle:" not in prepared.prompt


def test_c_preserves_facts_and_distractors():
    prepared = build_condition_c(TASK, ORACLE_FACTS)
    context = json.loads(prepared.prompt.split("Resolved business facts:\n", 1)[1])
    assert context == ORACLE_FACTS
    assert "Raw application records:" not in prepared.prompt


def test_all_conditions_use_the_adr_0003_submission_date_convention():
    expected = (
        "Leave valid_from/valid_to null to mean the relationship holds on the reporting date; "
        "give dates only for specific ownership start/end dates."
    )
    for prepared in (
        build_condition_a(TASK), build_condition_b(TASK, RAW_RECORDS),
        build_condition_c(TASK, ORACLE_FACTS),
    ):
        assert expected in prepared.prompt


def test_only_adr_0005_prompts_share_the_new_instruction():
    new = (
        build_condition_a(TASK, policy="adr-0005"),
        build_condition_b(TASK, RAW_RECORDS, policy="adr-0005"),
        build_condition_c(TASK, ORACLE_FACTS, policy="adr-0005"),
    )
    instruction = "Return only the JSON object, with no Markdown fences."
    assert all(instruction in run.prompt and run.submission_policy == "adr-0005" for run in new)
    assert instruction not in build_condition_b(TASK, RAW_RECORDS).prompt


def test_prompt_v2_adds_the_same_two_lines_without_rewriting_frozen_prompts():
    for build, args in (
        (build_condition_a, (TASK,)),
        (build_condition_b, (TASK, RAW_RECORDS)),
        (build_condition_c, (TASK, ORACLE_FACTS)),
    ):
        frozen = build(*args, policy="adr-0005")
        revised = build(*args, policy="adr-0005", prompt_v2=True)
        lines = revised.prompt.splitlines()
        assert tuple(lines[1:3]) == PROMPT_V2_INSTRUCTIONS
        assert "\n".join(lines[:1] + lines[3:]) == frozen.prompt


@pytest.mark.parametrize("payload", [
    {**ORACLE_FACTS, "included_canonical_ids": ["D001"]},
    {**ORACLE_FACTS, "financial_records": [
        {"oracle_fact_id": "oracle:rec_d001", "id": "D001", "total_usd_cents": 200},
    ]},
    {**ORACLE_FACTS, "financial_records": [
        {"oracle_fact_id": "oracle:rec_d001", "status": {"answer": "D001"}},
    ]},
])
def test_c_rejects_private_answer_shapes(payload):
    with pytest.raises(ValueError):
        build_condition_c(TASK, payload)


def test_b_rejects_private_top_level_fields():
    record = {**RAW_RECORDS[0], "canonical_id": "D001"}
    with pytest.raises(ValueError, match="visible source-record"):
        build_condition_b(TASK, [record])


def test_paired_mock_attempts_share_task_and_response_contract():
    class RecordingMock:
        def __init__(self):
            self.prompts = []

        def run(self, prompt):
            self.prompts.append(prompt)
            is_oracle = "Resolved business facts:" in prompt
            return ProviderResponse(json.dumps({
                "included_record_ids": ["D001" if is_oracle else "crm:opp_001"],
                "total_usd_cents": 200,
                "evidence_record_ids": ["oracle:opp_001" if is_oracle else "crm:opp_001"],
                "task_relevant_relationships": [],
            }))

    provider = RecordingMock()
    prepared_b = build_condition_b(TASK, RAW_RECORDS)
    prepared_c = build_condition_c(TASK, ORACLE_FACTS)
    rows = [
        run_condition_attempt(provider, prepared, batch_id="paired-smoke", model_id="mock")
        for prepared in (prepared_b, prepared_c)
    ]

    assert provider.prompts == [prepared_b.prompt, prepared_c.prompt]
    before_context = [prompt.split(TASK.objective, 1)[0] for prompt in provider.prompts]
    assert before_context[0] == before_context[1]
    assert [row["condition"] for row in rows] == ["B", "C"]
    assert all(row["status"] == "completed" for row in rows)
    assert [row["submission_parsed"]["included_record_ids"] for row in rows] == [
        ["crm:opp_001"], ["D001"],
    ]
    assert all(row["task_id"] == TASK.task_id for row in rows)
    assert all(row["environment_id"] == TASK.environment_id for row in rows)
    assert all(row["pair_group_id"] == TASK.pair_group_id for row in rows)
    assert rows[0]["run_id"] != rows[1]["run_id"]
    assert all(row["tool_trace"] == [] for row in rows)
