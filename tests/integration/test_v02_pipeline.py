"""v0.2 end to end on a public development world of about 950 records (ADR-0007): a v0.2 matched plan, Valkyrie
bundle, bundled agent per cell, verifying collector with A trace replay under ``strict-and-v2`` and cap 40, matched
grader input and the frozen grader. One simulated model follows a gold-aware focused route in A and answers B and C
directly; it reads the key only to play its part. The runner never does."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.diagnostics.reachability import focused_route
from revenuescope.diagnostics.worlds import World
from revenuescope.runner.matched import load_plan
from revenuescope.runner.matched_agent import run_cell
from revenuescope.runner.matched_bundle import build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input
from revenuescope.runner.protocols import load_protocol
from revenuescope.runner.search import STRICT_AND_V2

ROOT = Path(__file__).resolve().parents[2]
V02 = ROOT / "datasets" / "v0.2"
WORLD = World.load(V02 / "data/dev/dev_corvane_001")
TASKS = sorted(WORLD.tasks)
CAP = load_protocol("v0.2").max_retrieval_calls
PLAN = {
    "schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev", "task_ids": TASKS,
    "conditions": ["A", "B", "C"], "repetitions": 1, "schedule_seed": 7, "purpose": "verification",
    "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": CAP, "max_submissions": 3},
    "prompt": {"submission_policy": "adr-0005", "prompt_v2": True},
    "profiles": [{"profile_id": "careful-1", "model_id": "sim/careful", "provider": "openai-compatible",
                  "base_url": "https://sim.invalid/v1", "max_output_tokens": 16384, "temperature": 0,
                  "context_window_tokens": 200000, "cumulative_input_token_cap": 3500000,
                  "cumulative_token_cap": 4500000, "run_timeout_seconds": 3600}],
}


def local(canonical_id: str) -> str:
    aliases = sorted(WORLD.aliases(canonical_id))
    return next((a for a in aliases if a.startswith("crm:")), aliases[0])


def answer(task_id: str, condition: str) -> dict:
    key = WORLD.keys[task_id]
    rels = [{"source_id": a["source_id"] if condition == "C" else local(a["source_id"]), "relation_type": a["relation_type"],
             "target_id": a["target_id"] if condition == "C" else local(a["target_id"]), "valid_from": a["valid_from"],
             "valid_to": a["valid_to"], "supporting_record_ids": []}
            for g in key["required_relationship_groups"] for a in g["alternatives"][0]]
    ids = key["included_canonical_ids"]
    return {"included_record_ids": ids if condition == "C" else [local(i) for i in ids],
            "total_usd_cents": key["total_usd_cents"], "evidence_record_ids": [], "task_relevant_relationships": rels}


class Endpoint:
    def __init__(self, cell: dict):
        self.cell, self.requests, self.calls, self.route = cell, [], 0, []
        if cell["condition"] == "A":
            _, steps = focused_route(WORLD, cell["task"]["task_id"], STRICT_AND_V2)
            self.route = [("search_" + s.app, {"query": s.value}) if s.kind == "search"
                          else ("get_record", {"app": s.app, "record_id": s.value}) for s in steps]

    def __call__(self, body: dict) -> dict:
        self.requests.append(body)
        messages, task_id, condition = body["messages"], self.cell["task"]["task_id"], self.cell["condition"]
        if condition != "A":
            return self._reply(content=json.dumps(answer(task_id, condition)))
        last = json.loads(messages[-1]["content"]) if messages[-1]["role"] == "tool" else None
        if last is not None and last.get("next_cursor"):
            previous = messages[-2]["tool_calls"][-1]["function"]
            return self._reply(calls=[(previous["name"], {"query": json.loads(previous["arguments"])["query"],
                                                          "cursor": last["next_cursor"]})])
        if self.route:
            return self._reply(calls=[self.route.pop(0)])
        return self._reply(calls=[("submit_answer", {"answer": answer(task_id, "A")})])

    def _reply(self, *, content=None, calls=()):
        message = {"role": "assistant", "content": content}
        if calls:
            message["tool_calls"] = []
            for name, args in calls:
                self.calls += 1
                message["tool_calls"].append({"id": f"tc{self.calls}", "type": "function",
                                              "function": {"name": name, "arguments": json.dumps(args)}})
        return {"choices": [{"message": message, "finish_reason": "tool_calls" if calls else "stop"}],
                "usage": {"prompt_tokens": len(json.dumps(self.requests[-1]["messages"])) // 4, "completion_tokens": 40}}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("v02")
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    manifest = build_matched_bundle(load_plan(PLAN), V02, tmp / "bundle", batch_id="v02-gate", dataset_commit=commit,
                                    secret_name="sim-model-key", created_at="2026-12-17T00:00:00+00:00")
    endpoints = {}
    for cell_file in sorted((tmp / "bundle").glob("datasets/*/*/environment/cell.json")):
        cell = json.loads(cell_file.read_text())
        endpoints[cell["run_id"]] = endpoint = Endpoint(cell)
        run_cell(cell, model=cell["model_id"], api_key="sim-key", output=tmp / "download" / cell_file.parent.parent.name
                 / "scope", transport=endpoint)
    receipt = collect_matched(manifest=tmp / "bundle/manifest.json", downloaded=tmp / "download", root=V02,
                              destination=tmp / "batch", require_complete=True)
    prepare_matched_grader_input(raw=tmp / "batch/raw/raw.jsonl", manifest=tmp / "batch/raw/manifest.json",
                                 output=tmp / "adapted")
    graded = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp / "adapted/grader-input.jsonl"),
                             "--environment", str(WORLD.path), "--output", str(tmp / "scores.jsonl")],
                            capture_output=True, text=True)
    assert graded.returncode == 0, graded.stderr
    scores = [json.loads(line) for line in (tmp / "scores.jsonl").read_text().splitlines()]
    return {"tmp": tmp, "manifest": manifest, "receipt": receipt, "scores": scores, "endpoints": endpoints}


def test_v02_bundle_carries_the_v02_protocol_and_no_answers(run):
    cells = [json.loads(p.read_text()) for p in (run["tmp"] / "bundle").glob("datasets/*/*/environment/cell.json")]
    assert len(cells) == 9 and run["manifest"]["dataset"] == "v0.2"
    assert run["manifest"]["search_policy"]["policy_id"] == "strict-and-v2"
    assert all(c["protocol"]["dataset"] == "v0.2" and c["limits"]["max_retrieval_calls"] == CAP for c in cells)
    a_prompt = next(c["prompt"] for c in cells if c["condition"] == "A")
    assert "no limit on the number of results" in a_prompt and f"You have {CAP} search" in a_prompt
    everything = "".join(p.read_text(errors="ignore") for p in (run["tmp"] / "bundle").rglob("*") if p.is_file())
    for forbidden in ("included_canonical_ids", "sufficient_evidence_sets", "rule_spec", "generation.json", "sim-key",
                      '"core_keys"', "key_to_canonical"):
        assert forbidden not in everything


def test_v02_cells_replay_and_grade_exactly(run):
    assert run["receipt"]["collected_cells"] == 9 and run["receipt"]["statuses"] == {"completed": 9}
    assert {(s["condition"], s["exact_scope"]) for s in run["scores"]} == {("A", True), ("B", True), ("C", True)}
    a = [s for s in run["scores"] if s["condition"] == "A"]
    assert all(s["evidence_complete"] for s in a)
    transcripts = [json.loads(l) for l in (run["tmp"] / "batch/raw/transcripts.jsonl").read_text().splitlines()]
    for t in transcripts:
        if t["condition"] == "A":
            assert t["accounting"]["retrieval_calls_counted"] <= 25 and t["accounting"]["over_budget_calls"] == 0


def test_v02_context_sizes_are_recorded_for_cost_planning(run):
    sizes = {}
    for endpoint in run["endpoints"].values():
        first = len(json.dumps(endpoint.requests[0]["messages"])) // 4
        sizes.setdefault(endpoint.cell["condition"], []).append(first)
    # about 950 records: B and C prompts stay well inside a 128k-token context; A starts small
    assert max(sizes["A"]) < 3000 and 40000 < max(sizes["B"]) < 110000 and 40000 < max(sizes["C"]) < 128000
