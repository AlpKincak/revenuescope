"""ADR-0007 A8 runtime changes: malformed tool calls end the attempt as ambiguous infrastructure (A8.7), and a
spending-guard refusal interrupts the batch without creating an attempt (A8.9). Simulated endpoints only."""

import json
import subprocess
import sys

import pytest

from revenuescope.analysis import inference as inf
from revenuescope.analysis.reconcile import reconcile
from revenuescope.runner.matched import export_batch, load_plan, run_matched_batch
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input
from revenuescope.runner.qualify import criteria
from revenuescope.runner.spend import SpendLimitReached
from revenuescope.runner.tool_client import TOOL_CALL_POLICY, ChatCompletionsClient
from tests.runner.test_matched import ANSWER, ROOT, factory, plan_data

USAGE = {"prompt_tokens": 50, "completion_tokens": 5}


def http(messages):
    """A scripted OpenAI-compatible endpoint returning the given assistant messages in order."""
    sequence = iter(messages)

    def transport(body):
        message = next(sequence)
        return {"id": "gen_x", "choices": [{"message": message, "finish_reason": "tool_calls"}], "usage": USAGE}
    return transport


def call(name, arguments, call_id="c1"):
    return {"id": call_id, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}


SEARCH = {"role": "assistant", "content": None, "tool_calls": [call("search_crm", {"query": "Atlas"})]}
SUBMIT = {"role": "assistant", "content": None, "tool_calls": [call("submit_answer", {"answer": ANSWER}, "c2")]}
MALFORMED = {"role": "assistant", "content": None,
             "tool_calls": [call("search_crm", {"query": "Atlas"}, "ok"),
                            {"id": "bad", "type": "function", "function": {"name": None, "arguments": "{}"}}]}


def clients(*scripts):
    """A client factory whose n-th client follows the n-th script."""
    pending = iter(scripts)
    return lambda profile: ChatCompletionsClient(profile, transport=http(next(pending)))


def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_a_malformed_tool_call_ends_the_attempt_as_ambiguous_infrastructure_and_gets_one_reattempt(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["A"], repetitions=1))
    make = clients([MALFORMED], [SEARCH, SUBMIT])
    first = run_matched_batch(plan, ROOT, batch_id="m1", store_root=tmp_path / "s", client_factory=make,
                              git_commit="0" * 40)
    assert first["statuses"] == {"provider_error": 1}
    second = run_matched_batch(plan, ROOT, batch_id="m1", store_root=tmp_path / "s", client_factory=make,
                               git_commit="0" * 40)
    assert second["executed_attempts"] == 1 and second["statuses"] == {"completed": 1}
    export_batch(tmp_path / "s", plan, "m1", tmp_path / "out")
    rows, transcripts = read(tmp_path / "out/raw/raw.jsonl"), read(tmp_path / "out/raw/transcripts.jsonl")
    bad, good = rows
    assert bad["status"] == "provider_error" and bad["error"] == "malformed_tool_call: name_null"
    assert bad["tool_trace"] == []                       # the valid call in the same turn was never executed
    failure = transcripts[0]["failure"]
    assert transcripts[0]["schema"] == "revenuescope-transcript-3" and transcripts[0]["tool_call_policy"] == TOOL_CALL_POLICY
    assert failure["kind"] == "malformed_tool_call" and failure["classification"] == "ambiguous_infrastructure"
    assert [d["defect"] for d in failure["defects"]] == ["name_null"] and failure["turn"] == 0
    assert transcripts[0]["accounting"]["retrieval_calls_counted"] == 0
    assert good["attempt_index"] == 1 and transcripts[1]["failure"] is None
    manifest = json.loads((tmp_path / "out/raw/manifest.json").read_text())
    assert manifest["tool_call_policy"] == TOOL_CALL_POLICY
    audit = prepare_matched_grader_input(raw=tmp_path / "out/raw/raw.jsonl", manifest=tmp_path / "out/raw/manifest.json",
                                         output=tmp_path / "adapted")
    assert [(r["attempt_index"], r["infrastructure_provenance"]) for r in audit["rows"]] == \
        [(0, "ambiguous_malformed_tool_call"), (1, None)]
    assert audit["ambiguous_first_attempts"] == [bad["run_id"]] and audit["ambiguous_reattempts"] == []
    graded = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp_path / "adapted/grader-input.jsonl"),
                             "--environment", str(ROOT / "fixtures/atlas"), "--output", str(tmp_path / "scores.jsonl")],
                            capture_output=True, text=True)
    assert graded.returncode == 0, graded.stderr
    scores = read(tmp_path / "scores.jsonl")
    rep = inf.report(scores, {}, resamples=50, manifest=manifest, input_audit=audit)
    assert rep["reconciliation"]["final"] and rep["ambiguous_tool_calls"]["ambiguous_first_attempts"] == 1
    assert rep["ambiguous_tool_calls"]["by_model_condition"]["scripted/agent|A"] == {f"re-attempt model outcome, {'exact' if scores[0]['exact_scope'] else 'not exact'}": 1}
    primary = rep["cells"]["scripted/agent|A"]["exact_scope"]["mean"]
    assert rep["ambiguous_tool_calls"]["sensitivity"]["cells"]["scripted/agent|A"]["exact_scope"]["mean"] == 0.0
    assert primary == float(scores[0]["exact_scope"])   # the primary analysis uses the re-attempt's outcome


def test_a_malformed_retry_after_a_malformed_first_attempt_stays_excluded_in_the_primary(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["A"], repetitions=1))
    make = clients([MALFORMED], [MALFORMED])
    for _ in range(3):
        run_matched_batch(plan, ROOT, batch_id="m2", store_root=tmp_path / "s", client_factory=make, git_commit="0" * 40)
    export_batch(tmp_path / "s", plan, "m2", tmp_path / "out")
    audit = prepare_matched_grader_input(raw=tmp_path / "out/raw/raw.jsonl", manifest=tmp_path / "out/raw/manifest.json",
                                         output=tmp_path / "adapted")
    assert len(audit["ambiguous_first_attempts"]) == 1 and len(audit["ambiguous_reattempts"]) == 1
    manifest = json.loads((tmp_path / "out/raw/manifest.json").read_text())
    rec = reconcile(manifest, [{**r, "operational_category": "infrastructure_missing"} for r in
                               read(tmp_path / "adapted/grader-input.jsonl")])
    assert rec["outcomes"]["infrastructure_after_reattempt"] == 1 and rec["final"]


def test_b_and_c_treat_a_malformed_tool_call_the_same_way(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t02"], conditions=["B"], repetitions=1))
    run_matched_batch(plan, ROOT, batch_id="m3", store_root=tmp_path / "s", client_factory=clients([MALFORMED]),
                      git_commit="0" * 40)
    export_batch(tmp_path / "s", plan, "m3", tmp_path / "out")
    row, transcript = read(tmp_path / "out/raw/raw.jsonl")[0], read(tmp_path / "out/raw/transcripts.jsonl")[0]
    assert row["status"] == "provider_error" and row["error"] == "malformed_tool_call: name_null"
    assert transcript["failure"]["classification"] == "ambiguous_infrastructure"


class Budget:
    """A client whose requests are refused by the spending guard from the n-th request on (nothing is sent)."""

    def __init__(self, inner, refuse_from, counter):
        self.inner, self.refuse_from, self.counter = inner, refuse_from, counter

    def complete(self, messages, tools):
        self.counter[0] += 1
        if self.counter[0] >= self.refuse_from:
            raise SpendLimitReached("Spending guard: the model's share would be exceeded; nothing was sent")
        return self.inner.complete(messages, tools)


def test_a_spending_interruption_keeps_completed_outcomes_and_resumes_only_outstanding_cells(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t02"], conditions=["B"], repetitions=3))
    counter = [0]
    summary = run_matched_batch(plan, ROOT, batch_id="s1", store_root=tmp_path / "s",
                                client_factory=lambda p: Budget(factory(p), 2, counter), git_commit="0" * 40)
    assert summary["interrupted"]["reason"] == "spending_guard" and summary["executed_attempts"] == 1
    assert summary["terminal_cells"] == 1 and summary["statuses"] == {"completed": 1}
    interrupted = summary["interrupted"]["run_id"]
    receipt = export_batch(tmp_path / "s", plan, "s1", tmp_path / "out")
    assert not receipt["batch_complete"] and len(receipt["missing_cells"]) == 2 and len(receipt["interruptions"]) == 1
    audit = prepare_matched_grader_input(raw=tmp_path / "out/raw/raw.jsonl", manifest=tmp_path / "out/raw/manifest.json",
                                         output=tmp_path / "adapted")
    assert interrupted in audit["missing_planned_cells"] and len(audit["missing_planned_cells"]) == 2
    manifest = json.loads((tmp_path / "out/raw/manifest.json").read_text())
    rows = read(tmp_path / "adapted/grader-input.jsonl")
    rec = reconcile(manifest, [{**r, "operational_category": "model_attempt"} for r in rows])
    assert not rec["final"] and rec["outcomes"]["unrecorded"] == 2            # the grid never shrinks silently
    done = run_matched_batch(plan, ROOT, batch_id="s1", store_root=tmp_path / "s", client_factory=factory,
                             git_commit="0" * 40)
    assert done["interrupted"] is None and done["executed_attempts"] == 2 and done["statuses"] == {"completed": 3}
    receipt = export_batch(tmp_path / "s", plan, "s1", tmp_path / "out2")
    rows = read(tmp_path / "out2/raw/raw.jsonl")
    assert receipt["batch_complete"] and all(r["attempt_index"] == 0 for r in rows) and len(rows) == 3


def test_an_interruption_inside_a_condition_a_run_leaves_no_attempt(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["A"], repetitions=1))
    counter = [0]
    summary = run_matched_batch(plan, ROOT, batch_id="s2", store_root=tmp_path / "s",
                                client_factory=lambda p: Budget(factory(p), 2, counter), git_commit="0" * 40)
    assert summary["interrupted"] is not None and summary["terminal_cells"] == 0     # turn 1 ran, turn 2 was refused
    done = run_matched_batch(plan, ROOT, batch_id="s2", store_root=tmp_path / "s", client_factory=factory,
                             git_commit="0" * 40)
    assert done["statuses"] == {"completed": 1}
    export_batch(tmp_path / "s", plan, "s2", tmp_path / "out")
    assert [r["attempt_index"] for r in read(tmp_path / "out/raw/raw.jsonl")] == [0]


def test_stage1_criteria_send_any_malformed_tool_call_for_investigation():
    from revenuescope.runner.inference import InferenceProfile
    profile = InferenceProfile.from_dict({"profile_id": "p", "model_id": "v/m", "provider": "vercel-gateway",
                                          "base_url": "https://ai-gateway.vercel.sh/v1", "gateway_route": "v",
                                          "max_output_tokens": 4096})
    cell = {"status": "completed", "usage_reported_every_turn": True, "tool_calls": 3, "error": None,
            "served_by": ["v"], "gateway_providers": []}
    cells = [{**cell, "condition": c} for c in "ABC"]
    replaced = {**cells[0], "status": "provider_error", "error": "malformed_tool_call: name_empty", "attempt_index": 0}
    ok = criteria(profile, {"ok": True}, cells, [], True)
    assert ok["qualified"] and ok["checks"]["no_malformed_tool_calls"]
    hidden = criteria(profile, {"ok": True}, cells, [], True, all_attempts=[replaced] + cells)
    assert not hidden["qualified"] and not hidden["checks"]["no_malformed_tool_calls"]


@pytest.mark.parametrize("name", [None, "", "functions.search_crm"])
def test_the_dispatcher_still_charges_invalid_names_it_receives_directly(name):
    """Replay compatibility: stored traces replay unchanged. In live runs the client intercepts these shapes first."""
    from revenuescope.runner.inputs import load_visible_records
    from revenuescope.runner.tools import ToolEnvironment
    env = ToolEnvironment(load_visible_records(ROOT / "fixtures/atlas"))
    expected = "unknown_tool"
    assert env.call(name, "{}")["error"] == expected and env.accounting()["retrieval_calls_counted"] == 1
