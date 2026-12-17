"""tables-v1 (ADR-0007, A1): lossless, no new information, the same in A and B, and v0.1.1 unchanged."""

import json
import random
from pathlib import Path

import pytest

from revenuescope.runner.conditions import (
    PublicTask, build_condition_a, build_condition_b, build_condition_c, prompt_template_hash,
)
from revenuescope.runner.encoding import (
    FACTS_NOTE, RECORDS_NOTE, decode_facts, decode_records, record_tables, render_facts, render_records,
    render_tool_content, result_records,
)
from revenuescope.runner.inputs import load_oracle_facts, load_visible_records
from revenuescope.runner.protocols import LEGACY, load_protocol
from revenuescope.runner.tools import ToolEnvironment

ROOT = Path(__file__).resolve().parents[2]
DEV = sorted((ROOT / "datasets" / "v0.2" / "data" / "dev").iterdir())
ATLAS = ROOT / "fixtures" / "atlas"


def _by_id(records):
    return {r["record_id"]: r for r in records}


def _task(env: Path) -> PublicTask:
    return PublicTask(env.name, f"{env.name}_t01", env.name, "Objective text.")


def _data_block(prompt: str, label: str) -> str:
    return prompt.split(f"\n\n{label}:\n", 1)[1]


@pytest.mark.parametrize("env", DEV, ids=lambda p: p.name)
def test_b_tables_round_trip_every_dev_world(env):
    records = load_visible_records(env)
    prompt = build_condition_b(_task(env), records, policy="adr-0005", prompt_v2=True, record_format="tables-v1").prompt
    block = _data_block(prompt, "Raw application records")
    note, data = block.split("\n", 1)
    assert note == RECORDS_NOTE
    assert _by_id(decode_records(json.loads(data))) == _by_id(records)
    assert len(decode_records(json.loads(data))) == len(records)


@pytest.mark.parametrize("env", DEV, ids=lambda p: p.name)
def test_c_tables_round_trip_every_dev_world(env):
    facts = load_oracle_facts(env)
    prompt = build_condition_c(_task(env), facts, policy="adr-0005", prompt_v2=True, record_format="tables-v1").prompt
    note, data = _data_block(prompt, "Resolved business facts").split("\n", 1)
    assert note == FACTS_NOTE
    assert decode_facts(json.loads(data)) == facts      # exact, including the order within every fact group


def test_missing_null_and_types_are_kept_apart():
    records = [
        {"app": "crm", "record_id": "crm:a1", "record_type": "account", "title": "A", "text": "t",
         "created_at": "2025-01-01T00:00:00Z", "fields": {"parent_account": None, "owner": "x"}},
        {"app": "crm", "record_id": "crm:a2", "record_type": "account", "title": "B", "text": "t",
         "created_at": "2025-01-01T00:00:00Z", "fields": {"owner": "y"}},                      # no parent_account
        {"app": "crm", "record_id": "crm:a3", "record_type": "account", "title": "C", "text": "",
         "created_at": "2025-01-01T00:00:00Z", "fields": {"parent_account": "", "owner": "z"}},  # empty string
        {"app": "finance", "record_id": "finance:x1", "record_type": "order_form", "title": 'Q "1", [x]',
         "text": "line one\nline two, ünïcode", "created_at": "2025-01-01T00:00:00Z",
         "fields": {"value": 123, "code": "123", "flag": False, "none": None, "refs": ["crm:a1"],
                    "nested": {"k": [1, {"z": None}]}, "big": 10**15}},
        {"app": "finance", "record_id": "finance:x2", "record_type": "order_form", "title": "no text field",
         "created_at": "2025-01-01T00:00:00Z", "fields": {}},                                  # no text key
    ]
    tables = record_tables(records)
    assert len(tables) == 4                         # missing vs present fields and a missing top-level key split tables
    assert _by_id(decode_records(json.loads(render_records(records, "tables-v1")))) == _by_id(records)
    decoded = _by_id(decode_records(tables))
    assert decoded["crm:a1"]["fields"]["parent_account"] is None
    assert "parent_account" not in decoded["crm:a2"]["fields"]
    assert decoded["crm:a3"]["fields"]["parent_account"] == ""
    assert decoded["finance:x1"]["fields"]["value"] == 123 and decoded["finance:x1"]["fields"]["code"] == "123"
    assert "text" not in decoded["finance:x2"]


def test_field_names_that_clash_with_record_keys_are_refused():
    record = {"app": "crm", "record_id": "crm:a", "record_type": "account", "title": "A", "fields": {"title": "B"}}
    with pytest.raises(ValueError, match="clash"):
        record_tables([record])


def test_encoding_depends_only_on_the_set_of_records():
    records = load_visible_records(DEV[0])
    shuffled = records[:]
    random.Random(7).shuffle(shuffled)
    assert render_records(shuffled, "tables-v1") == render_records(records, "tables-v1")


@pytest.mark.parametrize("env", DEV, ids=lambda p: p.name)
def test_tables_add_no_strings_of_their_own(env):
    """Every string in the rendering is a record value, a record key, an application or a record type."""
    records = load_visible_records(env)
    allowed = set()

    def collect(value):
        if isinstance(value, str):
            allowed.add(value)
        elif isinstance(value, list):
            for item in value:
                collect(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                allowed.add(key)
                collect(item)

    for record in records:
        collect(record)
        allowed.update(record["fields"])
    found = set()

    def gather(value):
        if isinstance(value, str):
            found.add(value)
        elif isinstance(value, list):
            for item in value:
                gather(item)
        elif isinstance(value, dict):
            for key, item in value.items():
                found.add(key)
                gather(item)

    gather(json.loads(render_records(records, "tables-v1")))
    assert found - allowed <= {"app", "record_type", "columns", "rows", "record_id", "created_at", "title", "text"}


def test_json_format_is_the_v011_rendering_byte_for_byte():
    records = load_visible_records(ATLAS)
    legacy = json.dumps(
        [{"app": app, "records": [r for r in sorted(records, key=lambda r: r["record_id"]) if r["app"] == app]}
         for app in ("crm", "slack", "finance")],
        sort_keys=True, ensure_ascii=False, allow_nan=False)
    assert render_records(records, "json") == legacy
    task = PublicTask("dev_atlas_001", "dev_atlas_001_t02", "dev_atlas_001", "Objective.")
    assert build_condition_b(task, records).prompt.endswith(legacy)
    assert prompt_template_hash("B") == prompt_template_hash("B", record_format="json")
    assert prompt_template_hash("B", record_format="tables-v1") != prompt_template_hash("B")


def test_conditions_stay_distinct_under_tables():
    env = DEV[0]
    records, facts = load_visible_records(env), load_oracle_facts(env)
    task = _task(env)
    kwargs = {"policy": "adr-0005", "prompt_v2": True}
    a = build_condition_a(task, environment_card=load_protocol("v0.2").environment_card(), **kwargs).prompt
    b = build_condition_b(task, records, record_format="tables-v1", **kwargs).prompt
    c = build_condition_c(task, facts, record_format="tables-v1", **kwargs).prompt
    some_id = records[0]["record_id"]
    assert some_id not in a                         # A sees records only through its tools
    b_data, c_data = _data_block(b, "Raw application records"), _data_block(c, "Resolved business facts")
    assert '"oracle:' not in b_data and some_id in b_data        # B: raw records, no resolved facts
    assert '"oracle:' in c_data and RECORDS_NOTE not in c        # C: resolved facts


@pytest.mark.parametrize("env", DEV, ids=lambda p: p.name)
def test_tool_results_carry_the_same_records_in_both_formats(env):
    records = load_visible_records(env)
    policy = load_protocol("v0.2").policy
    calls = [("search_finance", {"query": "agreement"}), ("search_crm", {"query": "open"}),
             ("search_slack", {"query": "renewal"}), ("get_record", {"app": "crm", "record_id": records[0]["record_id"]}),
             ("get_record", {"app": "crm", "record_id": "crm:missing"}), ("search_crm", {"query": "zzzz"})]
    old = ToolEnvironment(records, policy=policy, max_retrieval_calls=50)
    new = ToolEnvironment(records, policy=policy, max_retrieval_calls=50, record_format="tables-v1")
    for name, args in calls:
        a, b = old.call(name, args), new.call(name, args)
        legacy = a.get("records") if "records" in a else ([a["record"]] if a.get("record") else [])
        decoded = decode_records(b["tables"])
        assert len(decoded) == len(legacy) and _by_id(decoded) == _by_id(legacy)
        assert a.get("next_cursor") == b.get("next_cursor") and a["error"] == b["error"]
        assert json.loads(render_tool_content(b, "tables-v1")) == b
        assert old.trace[-1]["result_record_ids"] == new.trace[-1]["result_record_ids"]
        if a.get("next_cursor"):                    # page two is the same in both formats
            a2 = old.call(name, {**args, "cursor": a["next_cursor"]})
            b2 = new.call(name, {**args, "cursor": b["next_cursor"]})
            assert _by_id(decode_records(b2["tables"])) == _by_id(a2["records"])


def test_tool_content_json_is_the_legacy_canonical_text():
    result = {"records": [{"b": 1, "a": "é"}], "next_cursor": None, "error": None}
    assert render_tool_content(result, "json") == json.dumps(result, sort_keys=True, ensure_ascii=False)
    assert result_records([], "json", single=True) == {"record": None}


def test_protocols_carry_the_format():
    v02 = load_protocol("v0.2")
    assert v02.record_format == "tables-v1" and v02.config()["record_format"] == "tables-v1"
    assert "record_format" not in LEGACY.config() and "token_budgets" not in LEGACY.config()
    assert "Records come as tables" in v02.environment_card()
    assert "Records come as tables" not in LEGACY.environment_card()
    assert all("Records come as tables" in spec["function"]["description"]
               for spec in v02.tool_specs() if spec["function"]["name"] != "submit_answer")
