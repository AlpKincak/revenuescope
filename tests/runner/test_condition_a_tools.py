"""Condition A search policy and tool environment (ADR-0006, D1/D3/D5/D7/D8)."""

import json
import random
from collections import Counter
from pathlib import Path

import pytest

from revenuescope.runner.inputs import load_visible_records
from revenuescope.runner.records import RAW_VALIDATOR
from revenuescope.diagnostics.attribution import retrieval_metrics
from revenuescope.diagnostics.worlds import World
from revenuescope.runner.search import STRICT_AND_V1, STRICT_AND_V2, query_terms, record_tokens
from revenuescope.runner.tools import (
    RETRIEVAL_BUDGET, SUBMISSION_ATTEMPTS, ToolEnvironment, environment_card, replay_arguments, tool_specs,
    trace_arguments,
)

ROOT = Path(__file__).resolve().parents[2]
COBALT = load_visible_records(ROOT / "data/heldout/heldout_cobalt_001")
ANSWER = {"included_record_ids": ["crm:opp_c02"], "total_usd_cents": 4500000, "evidence_record_ids": [],
          "task_relevant_relationships": []}


def ids(result):
    return [r["record_id"] for r in result["records"]]


def search(env, app, query, cursor=None):
    return env.call(f"search_{app}", json.dumps({"query": query, "cursor": cursor}))


# ---- search policy -------------------------------------------------------------------------------------------------

def test_policy_is_fixed_and_hashed():
    assert STRICT_AND_V1.policy_id == "strict-and-v1"
    assert (STRICT_AND_V1.page_size, STRICT_AND_V1.max_results) == (10, 50)
    assert len(STRICT_AND_V1.sha256) == 64 and STRICT_AND_V1.sha256 == STRICT_AND_V1.sha256


def test_query_normalisation_drops_stopwords_and_single_characters():
    assert query_terms("The Cobalt of A Imaging", STRICT_AND_V1) == {"cobalt", "imaging"}
    assert query_terms("the of a", STRICT_AND_V1) is None
    assert query_terms("   ", STRICT_AND_V1) is None
    assert query_terms("x" * 513, STRICT_AND_V1) is None


def test_values_are_indexed_but_field_names_record_type_and_ids_are_not():
    record = {"record_id": "crm:acct_bay", "record_type": "account", "title": "Bayview MRI", "text": "",
              "fields": {"parent_account": "crm:acct_cih", "tags": ["Radiology", {"code": 7}], "flag": True, "none": None}}
    toks = record_tokens(record)
    assert {"bayview", "mri", "crm", "acct_cih", "radiology", "7", "true"} <= toks
    assert not {"parent_account", "account", "acct_bay", "tags", "none"} & toks


def test_conjunctive_matching_and_id_order():
    env = ToolEnvironment(COBALT)
    both = ids(search(env, "crm", "Cobalt Imaging"))
    either = set(ids(search(env, "crm", "Cobalt"))) | set(ids(search(env, "crm", "Imaging")))
    assert both and set(both) < either and both == sorted(both)
    assert ids(search(env, "crm", "account_name")) == []          # field names are not searchable


def test_reference_following_finds_every_record_naming_an_id():
    env = ToolEnvironment(COBALT)
    children = ids(search(env, "crm", "acct_cih"))
    assert "crm:acct_bay" in children                               # Bayview's parent_account
    assert all("crm:acct_cih" in json.dumps(r) for r in search(env, "crm", "acct_cih")["records"])


def test_pagination_and_session_bound_cursors():
    records = [{"app": "crm", "record_id": f"crm:opp_{i:03d}", "record_type": "opportunity", "title": "Deal",
                "text": "open", "fields": {}, "created_at": "2026-01-01T00:00:00Z"} for i in range(60)]
    env = ToolEnvironment(records)
    first = search(env, "crm", "open")
    assert len(first["records"]) == 10 and first["next_cursor"]
    pages, cursor = [ids(first)], first["next_cursor"]
    while cursor:
        page = search(env, "crm", "open", cursor)
        pages.append(ids(page))
        cursor = page["next_cursor"]
    flat = [i for p in pages for i in p]
    assert len(flat) == 50 and flat == sorted(flat)                 # capped at 50, in ID order
    assert search(env, "crm", "deal", first["next_cursor"])["error"] == "invalid_cursor"   # bound to the query
    assert search(env, "slack", "open", first["next_cursor"])["error"] == "invalid_cursor"  # bound to the app
    other = ToolEnvironment(records)
    assert search(other, "crm", "open", first["next_cursor"])["error"] == "invalid_cursor"  # bound to the session


def test_results_are_deterministic_and_independent_of_input_order():
    shuffled = list(COBALT)
    random.Random(4).shuffle(shuffled)
    a, b = ToolEnvironment(COBALT), ToolEnvironment(shuffled)
    for app, query in (("crm", "Cobalt"), ("finance", "2026"), ("slack", "Northside")):
        assert search(a, app, query) == search(b, app, query)
    assert a.trace == b.trace


# ---- tools and leakage ---------------------------------------------------------------------------------------------

def test_tool_specs_and_card_are_task_independent():
    specs = tool_specs()
    assert [s["function"]["name"] for s in specs] == [
        "search_crm", "search_slack", "search_finance", "get_record", "submit_answer"]
    text = json.dumps(specs) + environment_card()
    for leak in ("D00", "E00", "included_canonical_ids", "private", "cobalt", "atlas", "rule_spec"):
        assert leak not in text.lower() if leak.islower() else leak not in text
    assert "30 search or get_record calls" in environment_card()


def test_results_contain_only_visible_records_and_schema_level_errors():
    env = ToolEnvironment(COBALT)
    visible = {r["record_id"]: r for r in COBALT}
    for result in (search(env, "crm", "Cobalt"), env.call("get_record", {"app": "finance", "record_id": "finance:reg_c2026"})):
        for record in result.get("records") or [result.get("record")]:
            assert record == visible[record["record_id"]]
    wrong = env.call("submit_answer", {"answer": {**ANSWER, "included_record_ids": ["crm:opp_c07"]}})
    assert wrong == {"accepted": True, "error": None, "schema_errors": []}     # no correctness signal


def test_rejects_records_with_non_visible_fields():
    with pytest.raises(ValueError):
        ToolEnvironment([{**COBALT[0], "answer_key": "D001"}])


def test_returned_records_are_copies():
    env = ToolEnvironment(COBALT)
    result = env.call("get_record", {"app": "crm", "record_id": "crm:acct_bay"})
    result["record"]["title"] = "tampered"
    assert env.call("get_record", {"app": "crm", "record_id": "crm:acct_bay"})["record"]["title"] == "Bayview MRI"


def test_get_record_exact_lookup():
    env = ToolEnvironment(COBALT)
    assert env.call("get_record", {"app": "crm", "record_id": "crm:acct_bay"})["record"]["title"] == "Bayview MRI"
    assert env.call("get_record", {"app": "finance", "record_id": "crm:acct_bay"})["error"] == "record_not_found"
    assert env.call("get_record", {"app": "crm", "record_id": "crm:nope"})["error"] == "record_not_found"


# ---- accounting (ADR-0006) -----------------------------------------------------------------------------------------

def test_exact_budget_counts_repeats_errors_and_unknown_tools():
    env = ToolEnvironment(COBALT)
    calls = [("search_crm", {"query": "Cobalt"})] * 10                       # repeated identical calls count
    calls += [("search_crm", "{not json")] * 5                              # malformed JSON counts
    calls += [("search_crm", {"query": "Cobalt", "extra": 1})] * 5          # schema violations count
    calls += [("browse_everything", {})] * 5                                # unknown tools count
    calls += [("get_record", {"app": "crm", "record_id": "crm:nope"})] * 5  # failed lookups count
    for name, args in calls:
        env.call(name, args if isinstance(args, str) else json.dumps(args))
    acct = env.accounting()
    assert acct["retrieval_calls_counted"] == RETRIEVAL_BUDGET == 30 and env.retrieval_exhausted
    over = env.call("search_crm", json.dumps({"query": "Cobalt"}))
    assert over["error"] == "tool_budget_exhausted" and "submit_answer" in over["message"]
    acct = env.accounting()
    assert acct["retrieval_calls_counted"] == 30 and acct["over_budget_calls"] == 1 and acct["total_calls"] == 31
    assert acct["calls"][-1] == {"index": 30, "tool_name": "search_crm", "counted_against": None,
                                 "executed": False, "over_budget": True, "error": "tool_budget_exhausted"}
    errors = [c["error"] for c in acct["calls"][:30]]
    assert errors.count(None) == 10 and errors.count("invalid_tool_arguments") == 10
    assert errors.count("unknown_tool") == 5 and errors.count("record_not_found") == 5


def test_submission_remains_available_after_the_retrieval_budget():
    env = ToolEnvironment(COBALT, max_retrieval_calls=2)
    search(env, "crm", "Cobalt")
    search(env, "crm", "Cobalt")
    assert search(env, "crm", "Cobalt")["error"] == "tool_budget_exhausted"
    assert env.call("submit_answer", {"answer": ANSWER})["accepted"] is True
    assert env.submission == ANSWER and env.accounting()["submission_attempts"] == 1


def test_three_submission_attempts_then_nothing():
    env = ToolEnvironment(COBALT)
    bad = [{"answer": {**ANSWER, "total_usd_cents": "4500000"}}, "{", {"answer": {**ANSWER, "total_usd_cents": True}}]
    for args in bad:
        result = env.call("submit_answer", args if isinstance(args, str) else json.dumps(args))
        assert result["accepted"] is False and result["error"] == "invalid_submission_schema"
        assert result["schema_errors"] and all(":" in e for e in result["schema_errors"])
    assert env.submissions_exhausted
    assert env.call("submit_answer", {"answer": ANSWER})["error"] == "submission_attempts_exhausted"
    assert env.accounting()["submission_attempts"] == SUBMISSION_ATTEMPTS == 3


def test_invalid_dates_are_schema_errors_with_their_own_path():
    env = ToolEnvironment(COBALT)
    rel = {"source_id": "crm:acct_cih", "relation_type": "owns", "target_id": "crm:acct_bay",
           "valid_from": "2026-13-45", "valid_to": None, "supporting_record_ids": []}
    result = env.call("submit_answer", {"answer": {**ANSWER, "task_relevant_relationships": [rel]}})
    assert result["accepted"] is False
    assert any(e.startswith("answer/task_relevant_relationships/0/valid_from") for e in result["schema_errors"])


def test_calls_after_acceptance_count_against_nothing():
    env = ToolEnvironment(COBALT)
    env.call("submit_answer", {"answer": ANSWER})
    assert search(env, "crm", "Cobalt")["error"] == "already_submitted"
    assert env.call("submit_answer", {"answer": ANSWER})["error"] == "already_submitted"
    acct = env.accounting()
    assert (acct["retrieval_calls_counted"], acct["submission_attempts"], acct["calls_after_acceptance"]) == (0, 1, 2)


def test_trace_entries_match_the_run_contract_and_replay_form():
    env = ToolEnvironment(COBALT)
    search(env, "crm", "Cobalt")
    env.call("search_crm", "{oops")
    env.call("", "{}")
    trace = env.trace
    row_schema = RAW_VALIDATOR.schema["properties"]["tool_trace"]["items"]
    from jsonschema import Draft202012Validator
    validator = Draft202012Validator({**row_schema, "$defs": RAW_VALIDATOR.schema["$defs"]})
    assert all(validator.is_valid(entry) for entry in trace)
    assert trace[1]["arguments"] == {"__invalid_json__": "{oops"} and trace[2]["tool_name"] == "invalid_tool_name"
    assert replay_arguments(trace_arguments("{oops")) == "{oops"
    assert json.loads(replay_arguments(trace_arguments('{"query": "x"}'))) == {"query": "x"}


# ---- ADR-0006 accounting at the frozen v0.2 settings (regression tests added by ADR-0007 A8) ---------------------
# ADR-0006's table and the dispatcher agree: unknown tools and malformed or schema-invalid retrieval calls count
# against the retrieval budget and are not executed. These tests pin that, plus the cases the table leaves implicit.

V02_DEV = ROOT / "datasets/v0.2/data/dev/dev_corvane_001"
MIXED = ([("search_crm", {"query": "Corvane"})] * 10 + [("search_crm", "{not json")] * 10
         + [("search_crm", {"query": "Corvane", "extra": 1})] * 10 + [("browse_everything", {})] * 10
         + [("get_record", {"app": "crm", "record_id": "crm:nope"})] * 10)


def v02_env(cap=50):
    return ToolEnvironment(load_visible_records(V02_DEV), policy=STRICT_AND_V2, max_retrieval_calls=cap,
                           record_format="tables-v1")


def play(env, calls):
    return [env.call(name, args if isinstance(args, str) else json.dumps(args)) for name, args in calls]


def test_v02_budget_charges_invalid_and_unknown_calls_as_adr_0006_states():
    env = v02_env()
    play(env, MIXED)
    acct = env.accounting()
    assert acct["retrieval_calls_counted"] == 50 and env.retrieval_exhausted and acct["over_budget_calls"] == 0
    charged = Counter(c["error"] for c in acct["calls"] if c["counted_against"] == "retrieval")
    assert charged == {None: 10, "invalid_tool_arguments": 20, "unknown_tool": 10, "record_not_found": 10}
    assert not any(c["executed"] for c in acct["calls"] if c["error"] in ("invalid_tool_arguments", "unknown_tool"))
    assert all(c["executed"] for c in acct["calls"] if c["error"] in (None, "record_not_found"))


def test_invalid_and_unknown_calls_after_the_budget_are_over_budget_not_counted():
    """Once the budget is spent the budget check comes first: whatever the tool name or arguments, a non-submit call
    returns tool_budget_exhausted, is not executed and is not counted (ADR-0007 A8 records this precedence)."""
    env = v02_env(cap=2)
    play(env, [("search_crm", {"query": "Corvane"})] * 2)
    late = play(env, [("browse_everything", {}), ("search_crm", "{bad"), ("search_crm", {"query": "x", "extra": 1}),
                      ("get_record", {"app": "crm", "record_id": "crm:nope"}), ("search_crm", {"query": "Corvane"})])
    assert {r["error"] for r in late} == {"tool_budget_exhausted"}
    acct = env.accounting()
    assert (acct["retrieval_calls_counted"], acct["over_budget_calls"], acct["total_calls"]) == (2, 5, 7)
    assert all((c["counted_against"], c["executed"], c["over_budget"]) == (None, False, True) for c in acct["calls"][2:])


def test_malformed_submissions_charge_only_submission_attempts():
    env = v02_env(cap=3)
    play(env, [("search_crm", {"query": "Corvane"})])
    bad = play(env, [("submit_answer", "{"), ("submit_answer", {"answer": {**ANSWER, "total_usd_cents": "1"}})])
    assert [r["error"] for r in bad] == ["invalid_submission_schema"] * 2
    assert (env.accounting()["retrieval_calls_counted"], env.accounting()["submission_attempts"]) == (1, 2)
    play(env, [("search_crm", {"query": "Corvane"})] * 2)
    assert env.retrieval_exhausted
    assert play(env, [("submit_answer", "{")])[0]["error"] == "invalid_submission_schema"    # not tool_budget_exhausted
    assert play(env, [("submit_answer", {"answer": ANSWER})])[0]["error"] == "submission_attempts_exhausted"
    acct = env.accounting()
    assert (acct["retrieval_calls_counted"], acct["submission_attempts"], acct["over_budget_calls"]) == (3, 3, 0)
    assert all(c["counted_against"] == "submission" for c in acct["calls"] if c["tool_name"] == "submit_answer"
               and c["error"] == "invalid_submission_schema")


def test_unnamed_or_invalid_tool_names_are_charged_as_unknown_tools():
    env = v02_env()
    results = [env.call(None, "{}"), env.call("", "{}"), env.call("x" * 65, "{}"), env.call(7, "{}")]
    assert {r["error"] for r in results} == {"unknown_tool"}
    acct = env.accounting()
    assert acct["retrieval_calls_counted"] == 4 and {c["tool_name"] for c in acct["calls"]} == {"invalid_tool_name"}


def test_attribution_counts_the_same_charged_calls_as_the_runtime():
    env = v02_env()
    play(env, MIXED + [("browse_everything", {}), ("search_crm", "{bad"), ("submit_answer", "{"),
                       ("submit_answer", {"answer": ANSWER}), ("search_crm", {"query": "Corvane"})])
    acct = env.accounting()
    world = World.load(V02_DEV)
    metrics = retrieval_metrics({"task_id": sorted(world.keys)[0], "tool_trace": env.trace}, world)
    assert metrics["retrieval_calls"] == acct["retrieval_calls_counted"] == 50
    assert metrics["invalid_calls"] == 30                       # 20 malformed + 10 unknown: charged, not executed
    assert metrics["over_budget_calls"] == acct["over_budget_calls"] == 2
    assert acct["calls_after_acceptance"] == 1 and acct["submission_attempts"] == 2
