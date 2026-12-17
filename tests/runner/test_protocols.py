"""Dataset-versioned Condition A protocols (ADR-0006 for v0.1.1, ADR-0007 for v0.2)."""

import hashlib
import json
from pathlib import Path

import pytest

from revenuescope.diagnostics.worlds import World, world_dirs
from revenuescope.runner.matched import load_plan
from revenuescope.runner.protocols import LEGACY, load_protocol, protocol_from_config
from revenuescope.runner.search import POLICIES, STRICT_AND_V1, STRICT_AND_V2, policy_by_sha256
from revenuescope.runner.tools import ToolEnvironment, environment_card, tool_specs, tool_specs_sha256

ROOT = Path(__file__).resolve().parents[2]
# Recorded before v0.2 support was added: legacy tool definitions and card must never change.
LEGACY_TOOL_SPECS_SHA256 = "8f3646afd04cff1801e2454f5f5e64623b81d785093f09094afa5f9679db9cbc"
LEGACY_CARD_SHA256 = "9683829bf12c9d5036d2f14719542d02a4322c357720736fe6549437676e9ebb"


def test_legacy_definitions_are_byte_identical():
    assert tool_specs_sha256() == LEGACY_TOOL_SPECS_SHA256 == LEGACY.tool_specs_sha256()
    assert hashlib.sha256(environment_card().encode()).hexdigest() == LEGACY_CARD_SHA256
    assert LEGACY.environment_card() == environment_card()


def test_v1_and_v2_behave_identically_on_every_legacy_world():
    for path in world_dirs(ROOT):
        records = list(World.load(path).records.values())
        v1, v2 = ToolEnvironment(records, policy=STRICT_AND_V1), ToolEnvironment(records, policy=STRICT_AND_V2)
        words = sorted({w for r in records for w in r["title"].split()[:2]})[:12] + ["open", "2026", "signed", "crm"]
        for app in ("crm", "slack", "finance"):
            for word in words:
                a = v1.call(f"search_{app}", {"query": word})
                b = v2.call(f"search_{app}", {"query": word})
                assert a == b, (path.name, app, word)


def test_v2_pages_past_fifty_results():
    records = [{"app": "crm", "record_id": f"crm:opp_{i:03d}", "record_type": "opportunity", "title": "Deal", "text": "open",
                "fields": {}, "created_at": "2026-01-01T00:00:00Z"} for i in range(73)]

    def drain(policy):
        env, got, cursor = ToolEnvironment(records, policy=policy, max_retrieval_calls=100), [], None
        while True:
            page = env.call("search_crm", {"query": "open", "cursor": cursor})
            got += [r["record_id"] for r in page["records"]]
            cursor = page["next_cursor"]
            if not cursor:
                return got, env.accounting()["retrieval_calls_counted"]
    assert drain(STRICT_AND_V1) == ([f"crm:opp_{i:03d}" for i in range(50)], 5)
    assert drain(STRICT_AND_V2) == ([f"crm:opp_{i:03d}" for i in range(73)], 8)
    assert STRICT_AND_V2.config()["max_results"] == "unlimited" and STRICT_AND_V1.sha256 != STRICT_AND_V2.sha256
    assert policy_by_sha256(STRICT_AND_V2.sha256) is POLICIES["strict-and-v2"]


def test_v02_protocol_comes_from_the_dataset_file():
    v02 = load_protocol("v0.2")
    data = json.loads((ROOT / "datasets/v0.2/protocol.json").read_text())
    assert v02.policy is STRICT_AND_V2 and v02.max_retrieval_calls == data["max_retrieval_calls"]
    assert v02.limits["max_turns"] == v02.max_retrieval_calls + 10
    specs = json.dumps(v02.tool_specs())
    assert "no limit on the number of results" in specs and "at most 50" not in specs
    assert "name-change notices" in v02.environment_card() and "no limit" in v02.environment_card()
    assert protocol_from_config(v02.config()) == v02
    with pytest.raises(ValueError):
        protocol_from_config({**v02.config(), "search_policy_sha256": "0" * 64})
    with pytest.raises(ValueError):
        load_protocol("v9")


def test_plans_select_their_dataset_protocol():
    base = {"schema": "revenuescope-matched-plan-1", "split": "dev", "task_ids": ["dev_atlas_001_t01"], "conditions": ["A"],
            "repetitions": 1, "schedule_seed": 1, "purpose": "verification", "prompt": {"submission_policy": "adr-0005", "prompt_v2": True},
            "profiles": [{"profile_id": "p", "model_id": "m/x", "provider": "openai-compatible", "base_url": "https://x.example/v1",
                          "max_output_tokens": 100}]}
    legacy = load_plan({**base, "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3}})
    assert legacy.protocol is LEGACY
    cap = load_protocol("v0.2").max_retrieval_calls
    v02_profile = {**base["profiles"][0], "max_output_tokens": 16384, "context_window_tokens": 200000,
                   "cumulative_input_token_cap": 3500000, "cumulative_token_cap": 4500000, "run_timeout_seconds": 3600}
    with pytest.raises(ValueError, match="must set context_window_tokens"):
        load_plan({**base, "dataset": "v0.2",
                   "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": cap, "max_submissions": 3}})
    v02 = load_plan({**base, "dataset": "v0.2", "profiles": [v02_profile],
                     "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": cap, "max_submissions": 3}})
    assert v02.protocol.dataset == "v0.2" and v02.as_schedule_plan()["limits"]["max_retrieval_calls"] == cap
    with pytest.raises(ValueError, match="v0.2 protocol fixes"):
        load_plan({**base, "dataset": "v0.2",
                   "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3}})
