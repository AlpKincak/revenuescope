"""v0.2 limits (ADR-0007, A3): context window, cumulative input, output, wall clock; what happens at each."""

from dataclasses import replace
from pathlib import Path

import pytest

from revenuescope.runner.agent_loop import LoopLimits, run_condition_a
from revenuescope.runner.conditions import build_condition_a
from revenuescope.runner.inference import InferenceProfile
from revenuescope.runner.inputs import load_public_task, load_visible_records
from revenuescope.runner.matched import check_token_budgets, largest_request
from revenuescope.runner.protocols import LEGACY, load_protocol
from revenuescope.runner.records import RAW_VALIDATOR
from revenuescope.runner.replay import replay_trace
from revenuescope.runner.scripted import ScriptedClient, Step

ROOT = Path(__file__).resolve().parents[2]
WORLD = ROOT / "datasets/v0.2/data/dev/dev_pinemoor_001"
V02 = load_protocol("v0.2")
BUDGETS = V02.token_budgets
BASE = {"profile_id": "p", "model_id": "m/x", "provider": "openai-compatible", "base_url": "https://x.example/v1"}
GOOD = InferenceProfile(**BASE, max_output_tokens=16384, context_window_tokens=200_000,
                        cumulative_input_token_cap=3_500_000, cumulative_token_cap=4_500_000, run_timeout_seconds=3600)


def test_earlier_profiles_keep_their_fields_and_hash():
    legacy = InferenceProfile(**BASE, max_output_tokens=2048)
    assert set(legacy.to_dict()) == {"profile_id", "model_id", "provider", "base_url", "max_output_tokens", "temperature",
                                     "extra_body", "request_timeout_seconds", "run_timeout_seconds",
                                     "cumulative_token_cap", "gateway_route", "selection_note"}
    assert InferenceProfile.from_dict(GOOD.to_dict()) == GOOD
    assert {"context_window_tokens", "cumulative_input_token_cap"} <= set(GOOD.to_dict())
    with pytest.raises(ValueError):
        InferenceProfile(**BASE, max_output_tokens=10, context_window_tokens=0)


def test_v02_budgets_are_published_in_the_protocol():
    assert BUDGETS["min_cumulative_input_tokens"] == 3_500_000 and BUDGETS["min_max_output_tokens"] == 16384
    assert V02.config()["token_budgets"] == BUDGETS and V02.max_retrieval_calls == 50
    assert all(set(v) == {"A", "B", "C"} for v in BUDGETS["max_request_tokens"].values())
    assert LEGACY.token_budgets is None


def test_a_valid_profile_passes_and_legacy_needs_nothing():
    check_token_budgets(GOOD, V02, ("A", "B", "C"))
    check_token_budgets(InferenceProfile(**BASE, max_output_tokens=10), LEGACY, ("A", "B", "C"))


@pytest.mark.parametrize("change, message", [
    ({"context_window_tokens": None}, "must set context_window_tokens"),
    ({"max_output_tokens": 8192}, "max_output_tokens is below"),
    ({"cumulative_input_token_cap": 1_100_000}, "cumulative_input_token_cap is below"),
    ({"cumulative_token_cap": 3_600_000}, "never binds first"),
    ({"run_timeout_seconds": 900}, "wall clock"),
    ({"context_window_tokens": 128_000}, "cannot hold"),       # unknown tokenizer: measured maximum + 10 %
])
def test_profiles_that_would_cut_a_cell_short_are_refused(change, message):
    with pytest.raises(ValueError, match=message):
        check_token_budgets(replace(GOOD, **change), V02, ("A", "B", "C"))


def test_the_context_check_uses_the_models_tokenizer_when_it_is_measured():
    window = 128_000
    efficient = replace(GOOD, context_window_tokens=window, prompt_tokenizer="o200k_base")
    check_token_budgets(efficient, V02, ("A", "B", "C"))           # 88.7k + 1k + 16k fits 128k
    hungry = replace(efficient, prompt_tokenizer="mistral-nemo")
    with pytest.raises(ValueError, match="cannot hold"):
        check_token_budgets(hungry, V02, ("A", "B", "C"))          # 114k + 1k + 16k does not
    check_token_budgets(hungry, V02, ("A",))                       # A alone fits: about 80k at the end of a sweep
    assert largest_request(BUDGETS, ("B",), None) > largest_request(BUDGETS, ("B",), "mistral-nemo")


def _run(steps, limits):
    task = load_public_task(WORLD, f"{WORLD.name}_t01")
    prompt = build_condition_a(task, policy="adr-0005", prompt_v2=True, environment_card=V02.environment_card())
    records = load_visible_records(WORLD)
    row, transcript = run_condition_a(prompt, records, ScriptedClient(steps), batch_id="b", model_id="m/x",
                                      profile=GOOD, limits=limits, protocol=V02)
    RAW_VALIDATOR.validate(row)
    assert replay_trace(row, records, policy=V02.policy, max_retrieval_calls=50, record_format="tables-v1") == []
    return row, transcript


def test_the_context_guard_ends_the_run_as_a_budget_outcome_before_an_oversized_request():
    limits = replace(LoopLimits.for_profile(GOOD, max_retrieval_calls=50), context_window_tokens=40_000)
    search = Step(calls=(("search_finance", {"query": "agreement"}),), input_tokens=30_000)
    row, transcript = _run([search, search, search], limits)
    assert row["status"] == "budget_exhausted" and "Context window of 40000 tokens" in row["error"]
    assert len(transcript["turns"]) == 1        # the second request would not fit 30k + growth + 16k output


def test_the_cumulative_input_cap_ends_the_run_as_a_budget_outcome():
    limits = replace(LoopLimits.for_profile(GOOD, max_retrieval_calls=50), cumulative_input_token_cap=250_000)
    search = Step(calls=(("search_crm", {"query": "open"}),), input_tokens=100_000)
    row, _ = _run([search, search, search, search], limits)
    assert row["status"] == "budget_exhausted" and "input-token cap of 250000" in row["error"]
    assert row["usage"]["tool_calls"] == 3


def test_tool_messages_use_tables_under_v02():
    search = Step(calls=(("search_finance", {"query": "agreement"}),))
    submit = Step(calls=(("submit_answer", {"answer": {"included_record_ids": [], "total_usd_cents": 0,
                                                       "evidence_record_ids": [], "task_relevant_relationships": []}}),))
    row, transcript = _run([search, submit], LoopLimits.for_profile(GOOD, max_retrieval_calls=50))
    tool = next(m for m in transcript["messages"] if m["role"] == "tool")
    assert row["status"] == "completed" and '"tables":[' in tool["content"] and '"records"' not in tool["content"]
    assert transcript["limits"]["context_window_tokens"] == 200_000
    assert transcript["limits"]["cumulative_input_token_cap"] == 3_500_000
