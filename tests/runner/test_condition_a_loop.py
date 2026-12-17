"""The Condition A agent loop with scripted clients: statuses, caps, reminders, parallel calls, isolation, replay."""

import json
from itertools import count
from pathlib import Path

from revenuescope.runner.agent_loop import REMINDER, LoopLimits, canonical, run_condition_a, sha256_text
from revenuescope.runner.conditions import build_condition_a
from revenuescope.runner.inference import InferenceProfile
from revenuescope.runner.inputs import load_public_task, load_visible_records
from revenuescope.runner.mock import ProviderError, ProviderTimeout
from revenuescope.runner.records import RAW_VALIDATOR
from revenuescope.runner.replay import replay_trace
from revenuescope.runner.scripted import ScriptedClient, Step, returned_records
from revenuescope.runner.tools import environment_card

ROOT = Path(__file__).resolve().parents[2]
ATLAS = ROOT / "fixtures/atlas"
TASK = load_public_task(ATLAS, "dev_atlas_001_t01")
RECORDS = load_visible_records(ATLAS)
PROMPT = build_condition_a(TASK, policy="adr-0005", prompt_v2=True, environment_card=environment_card())
ANSWER = {"included_record_ids": ["crm:opp_001"], "total_usd_cents": 12000000, "evidence_record_ids": ["crm:opp_001"],
          "task_relevant_relationships": []}
SUBMIT = Step(calls=(("submit_answer", {"answer": ANSWER}),))
PROFILE = InferenceProfile(profile_id="p", model_id="scripted/m", provider="openai-compatible",
                           base_url="https://example.invalid/v1", max_output_tokens=2048)


def run(steps, **kwargs):
    client = ScriptedClient(steps)
    row, transcript = run_condition_a(PROMPT, RECORDS, client, batch_id="b", model_id="scripted/m", profile=PROFILE,
                                      **kwargs)
    RAW_VALIDATOR.validate(row)
    assert replay_trace(row, RECORDS, max_retrieval_calls=kwargs.get("limits", LoopLimits()).max_retrieval_calls) == []
    return row, transcript, client


def test_complete_run_produces_a_contract_row_and_transcript():
    row, transcript, client = run([Step(calls=(("search_crm", {"query": "Atlas"}),)), SUBMIT])
    assert row["status"] == "completed" and row["condition"] == "A" and "extraction" not in row
    assert row["submission_parsed"] == ANSWER and json.loads(row["submission_raw"]) == ANSWER
    assert row["usage"]["tool_calls"] == 2 and row["usage"]["input_tokens"] == 200
    assert transcript["raw_row_sha256"] == sha256_text(canonical(row))
    assert transcript["inference_profile_sha256"] == PROFILE.sha256 and transcript["search_policy"]["policy_id"] == "strict-and-v1"
    assert transcript["prompt_sha256"] == sha256_text(PROMPT.prompt)
    assert [m["role"] for m in transcript["messages"]] == ["user", "assistant", "tool", "assistant", "tool"]
    assert client.requests[0]["tools"] and client.requests[0]["messages"] == [{"role": "user", "content": PROMPT.prompt}]


def test_parallel_calls_run_in_order_and_each_counts():
    calls = (("search_crm", {"query": "Atlas"}), ("search_finance", {"query": "Atlas"}),
             ("get_record", {"app": "crm", "record_id": "crm:opp_001"}))
    row, transcript, _ = run([Step(calls=calls), SUBMIT])
    assert [t["tool_name"] for t in row["tool_trace"]] == ["search_crm", "search_finance", "get_record", "submit_answer"]
    assert transcript["accounting"]["retrieval_calls_counted"] == 3
    assert transcript["turns"][0]["trace_indexes"] == [0, 1, 2]
    assert [m["tool_call_id"] for m in transcript["messages"] if m["role"] == "tool"][:3] == ["call_0_0", "call_0_1", "call_0_2"]


def test_budget_is_exact_and_submission_still_works_after_it():
    burst = Step(calls=tuple(("search_crm", {"query": "Atlas"}) for _ in range(12)))
    row, transcript, client = run([burst, burst, burst, SUBMIT])           # 36 retrieval calls requested
    acct = transcript["accounting"]
    assert row["status"] == "completed"
    assert acct["retrieval_calls_counted"] == 30 and acct["over_budget_calls"] == 6
    assert [t["error"] for t in row["tool_trace"][30:36]] == ["tool_budget_exhausted"] * 6
    assert len(client.requests) == 4


def test_whole_world_retrieval_is_valid_behaviour():
    visible = sorted(r["record_id"] for r in RECORDS)
    steps = [Step(calls=tuple(("get_record", {"app": rid.split(":")[0], "record_id": rid}) for rid in visible)), SUBMIT]
    row, transcript, _ = run(steps)
    assert row["status"] == "completed"
    assert {e["result_record_ids"][0] for e in row["tool_trace"] if e["tool_name"] == "get_record"} == set(visible)


def test_one_reminder_then_no_submission_is_invalid():
    row, transcript, client = run([Step(content="Thinking."), Step(content="Done.")])
    assert row["status"] == "invalid_output" and row["error"].startswith("no_submission")
    assert client.requests[1]["messages"][-1] == {"role": "user", "content": REMINDER}
    assert transcript["accounting"]["reminders"] == 1


def test_reminder_then_submission_completes():
    row, transcript, _ = run([Step(content=json.dumps(ANSWER)), SUBMIT])
    assert row["status"] == "completed" and transcript["accounting"]["reminders"] == 1


def test_three_rejected_submissions_end_the_run():
    bad = Step(calls=(("submit_answer", {"answer": {"included_record_ids": "crm:opp_001"}}),))
    row, transcript, client = run([bad, bad, bad, SUBMIT])
    assert row["status"] == "invalid_output" and len(client.requests) == 3
    assert transcript["accounting"]["submission_attempts"] == 3


def test_malformed_and_unsupported_calls_are_recorded_and_counted():
    steps = [Step(calls=(("search_crm", "{broken"), ("drop_table", {}), ("get_record", {"app": "erp", "record_id": "x"}))),
             SUBMIT]
    row, transcript, _ = run(steps)
    assert [t["error"] for t in row["tool_trace"][:3]] == ["invalid_tool_arguments", "unknown_tool", "invalid_tool_arguments"]
    assert transcript["accounting"]["retrieval_calls_counted"] == 3 and row["status"] == "completed"


def test_truncation_without_a_tool_call_is_invalid():
    row, _, _ = run([Step(content='{"included_record_ids": [', finish_reason="length")])
    assert row["status"] == "invalid_output" and "output token limit" in row["error"]


def test_turn_and_token_caps_and_wall_clock():
    search = Step(calls=(("search_crm", {"query": "Atlas"}),))
    row, _, _ = run([search] * 5, limits=LoopLimits(max_turns=3))
    assert row["status"] == "budget_exhausted" and "Turn limit" in row["error"]
    big = Step(calls=(("search_crm", {"query": "Atlas"}),), input_tokens=300_000, output_tokens=200_000)
    row, _, _ = run([big, SUBMIT])
    assert row["status"] == "budget_exhausted" and "token cap" in row["error"]
    ticks = count(step=500)
    row, _, _ = run([search] * 5, clock=lambda: next(ticks))
    assert row["status"] == "timeout"


def test_provider_failures_are_infrastructure():
    class Failing:
        def __init__(self, exc):
            self.exc = exc

        def complete(self, messages, tools):
            raise self.exc
    for exc in (ProviderError("down"), ProviderTimeout("slow")):
        row, _ = run_condition_a(PROMPT, RECORDS, Failing(exc), batch_id="b", model_id="m")
        assert row["status"] == "provider_error" and row["submission_parsed"] is None


def test_runs_are_isolated():
    """Two runs with the same script see identical fresh state; nothing leaks from the first into the second."""
    def reactive(messages):
        seen = returned_records(messages)
        return SUBMIT if seen else Step(calls=(("search_crm", {"query": "Atlas"}),))
    first, t1, c1 = run([reactive, reactive])
    second, t2, c2 = run([reactive, reactive])
    assert first["tool_trace"] == second["tool_trace"] and t1["messages"] == t2["messages"]
    assert c2.requests[0]["messages"] == [{"role": "user", "content": PROMPT.prompt}]


def test_replay_detects_a_tampered_trace():
    row, _, _ = run([Step(calls=(("search_crm", {"query": "Atlas"}),)), SUBMIT])
    row["tool_trace"][0]["result_record_ids"] = ["crm:opp_001"]
    assert replay_trace(row, RECORDS) == ["call 0: result_record_ids differs on replay"]
