"""The final unpaid verification gate (ADR-0006, roadmap A8): the complete matched A/B/C pipeline, end to end.

Two simulated models answer at the HTTP-response level (the OpenAI-compatible wire format the real client parses):

* ``sim/careful`` (OpenAI-compatible profile): in A it follows a derivable targeted route, paging with cursors, then
  submits the answer; in B and C it answers directly;
* ``sim/sloppy`` (a second simulated profile; A10 builds managed bundles only for simulated endpoints): in A it fetches all 35 records in one parallel turn (5 over budget), then
  submits an answer that includes the look-alike decoy Helix Health Partners; in B and C it includes the decoy too.

The pipeline runs: plan → Valkyrie bundle → every cell through the bundled agent → verifying collector (with A trace
replay) → matched grader input → frozen grader → attribution → registry verification → replay CLI, then repeats the
execution to check determinism. The simulated models read the answer key only to play their part; the runner never
does.
"""

import hashlib
import json
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from revenuescope.data import artifacts
from revenuescope.diagnostics.attribution import attribute_batch
from revenuescope.diagnostics.reachability import find_route
from revenuescope.diagnostics.worlds import World
from revenuescope.runner.matched import load_plan
from revenuescope.runner.matched_agent import run_cell
from revenuescope.runner.matched_bundle import build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input

ROOT = Path(__file__).resolve().parents[2]
WORLD = World.load(ROOT / "data/pilot/pilot_helix_001")
DECOY_LOCAL, DECOY = "crm:opp_2104", "D004"
TASKS = ["pilot_helix_001_t01", "pilot_helix_001_t02", "pilot_helix_001_t03"]
PLAN = {
    "schema": "revenuescope-matched-plan-1", "split": "pilot", "task_ids": TASKS, "conditions": ["A", "B", "C"],
    "repetitions": 3, "schedule_seed": 20261217, "purpose": "verification",
    "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3},
    "prompt": {"submission_policy": "adr-0005", "prompt_v2": True},
    "profiles": [
        {"profile_id": "careful-1", "model_id": "sim/careful", "provider": "openai-compatible",
         "base_url": "https://sim.invalid/v1", "max_output_tokens": 2048, "temperature": 0},
        # A10: managed bundles are built only for simulated (.invalid) endpoints, so the second model is simulated too
        {"profile_id": "sloppy-1", "model_id": "sim/sloppy", "provider": "openai-compatible",
         "base_url": "https://sloppy.invalid/v1", "max_output_tokens": 8192, "temperature": None,
         "extra_body": {"reasoning_effort": "low"}},
    ],
}


def local(canonical_id: str) -> str:
    aliases = sorted(WORLD.aliases(canonical_id))
    return next((a for a in aliases if a.startswith("crm:")), aliases[0])


def answer(task_id: str, condition: str, *, decoy: bool) -> dict:
    key = WORLD.keys[task_id]
    ids = list(key["included_canonical_ids"]) + ([DECOY] if decoy else [])
    total = key["total_usd_cents"] + (sum(f["value_usd_cents"] for f in WORLD.graph["financial_records"] if f["id"] == DECOY) if decoy else 0)
    rels = []
    for group in key["required_relationship_groups"]:
        for a in group["alternatives"][0]:
            rels.append({"source_id": a["source_id"] if condition == "C" else local(a["source_id"]), "relation_type": a["relation_type"],
                         "target_id": a["target_id"] if condition == "C" else local(a["target_id"]),
                         "valid_from": a["valid_from"], "valid_to": a["valid_to"], "supporting_record_ids": []})
    return {"included_record_ids": ids if condition == "C" else [local(i) for i in ids], "total_usd_cents": total,
            "evidence_record_ids": [], "task_relevant_relationships": rels}


class Endpoint:
    """A simulated OpenAI-compatible endpoint for one cell. It checks every request body it receives."""

    def __init__(self, cell: dict):
        self.cell, self.requests, self.calls = cell, [], 0
        self.route = None
        if cell["condition"] == "A" and cell["model_id"] == "sim/careful":
            sets = [set(s) for s in WORLD.keys[cell["task"]["task_id"]]["sufficient_evidence_sets"]]
            steps = find_route(cell["task"]["objective"], cell["visible_records"], sets, targeted=True)
            self.route = [("search_" + s.app, {"query": s.value}) if s.kind == "search"
                          else ("get_record", {"app": s.app, "record_id": s.value}) for s in steps]

    def __call__(self, body: dict) -> dict:
        self.requests.append(json.loads(json.dumps(body)))
        assert body["model"] == self.cell["model_id"]
        assert ("tools" in body) == (self.cell["condition"] == "A")
        if self.cell["model_id"] == "sim/sloppy":
            assert body["max_tokens"] == 8192 and body["reasoning_effort"] == "low" and "temperature" not in body
        else:
            assert body["max_tokens"] == 2048 and body["temperature"] == 0
        messages = body["messages"]
        task_id, condition = self.cell["task"]["task_id"], self.cell["condition"]
        sloppy = self.cell["model_id"] == "sim/sloppy"
        if condition != "A":
            return self._reply(content=json.dumps(answer(task_id, condition, decoy=sloppy)))
        last = json.loads(messages[-1]["content"]) if messages[-1]["role"] == "tool" else None
        if sloppy:
            if last is None:
                ids = sorted(r["record_id"] for r in self.cell["visible_records"])
                return self._reply(calls=[("get_record", {"app": i.split(":")[0], "record_id": i}) for i in ids])
            return self._reply(calls=[("submit_answer", {"answer": answer(task_id, "A", decoy=True)})])
        if last is not None and last.get("next_cursor"):
            previous = messages[-2]["tool_calls"][-1]["function"]
            args = json.loads(previous["arguments"])
            return self._reply(calls=[(previous["name"], {"query": args["query"], "cursor": last["next_cursor"]})])
        if self.route:
            return self._reply(calls=[self.route.pop(0)])
        return self._reply(calls=[("submit_answer", {"answer": answer(task_id, "A", decoy=False)})])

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


def execute(bundle: Path, download: Path) -> dict:
    endpoints = {}
    for cell_file in sorted(bundle.glob("datasets/*/*/environment/cell.json")):
        cell = json.loads(cell_file.read_text())
        endpoint = Endpoint(cell)
        run_cell(cell, model=cell["model_id"], api_key="sim-key", output=download / cell_file.parent.parent.name / "scope",
                 transport=endpoint)
        endpoints[cell["run_id"]] = endpoint
    return endpoints


@pytest.fixture(scope="module")
def pipeline(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("pipeline")
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    manifest = build_matched_bundle(load_plan(PLAN), ROOT, tmp / "bundle", batch_id="verify-gate", dataset_commit=commit,
                                    secret_name="sim-model-key", created_at="2026-12-17T00:00:00+00:00")
    endpoints = execute(tmp / "bundle", tmp / "download")
    receipt = collect_matched(manifest=tmp / "bundle/manifest.json", downloaded=tmp / "download", root=ROOT,
                              destination=tmp / "batch", require_complete=True)
    prepare_matched_grader_input(raw=tmp / "batch/raw/raw.jsonl", manifest=tmp / "batch/raw/manifest.json", output=tmp / "adapted")
    graded = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp / "adapted/grader-input.jsonl"),
                             "--environment", str(ROOT / "data/pilot/pilot_helix_001"), "--output", str(tmp / "scores.jsonl")],
                            capture_output=True, text=True)
    assert graded.returncode == 0, graded.stderr
    scores = [json.loads(line) for line in (tmp / "scores.jsonl").read_text().splitlines()]
    diagnostics = attribute_batch(tmp / "adapted/grader-input.jsonl", tmp / "scores.jsonl", ROOT)
    return {"tmp": tmp, "manifest": manifest, "endpoints": endpoints, "receipt": receipt, "scores": scores,
            "diagnostics": diagnostics}


def test_bundle_holds_only_model_visible_inputs_and_no_credentials(pipeline):
    bundle = pipeline["tmp"] / "bundle"
    cells = [json.loads(p.read_text()) for p in bundle.glob("datasets/*/*/environment/cell.json")]
    assert len(cells) == 54 and {p.name for p in (bundle / "datasets").iterdir()} == {"sim-careful", "sim-sloppy"}
    visible = sorted(WORLD.records.values(), key=lambda r: r["record_id"])
    for cell in cells:
        if cell["condition"] == "A":
            assert sorted(cell["visible_records"], key=lambda r: r["record_id"]) == visible
            assert "Applications:" in cell["prompt"]
        else:
            assert cell["visible_records"] is None
    everything = "".join(p.read_text(errors="ignore") for p in bundle.rglob("*") if p.is_file())
    for forbidden in ("included_canonical_ids", "sufficient_evidence_sets", "rule_spec", "sim-key", "private/keys"):
        assert forbidden not in everything
    assert "OPENAI_API_KEY: sim-model-key" in (next(bundle.glob("agent/*")) / "contract.yaml").read_text()


def test_every_cell_ran_freshly_and_was_verified_on_collection(pipeline):
    assert pipeline["receipt"]["collected_cells"] == 54 and pipeline["receipt"]["batch_complete"]
    assert pipeline["receipt"]["statuses"] == {"completed": 54}
    for run_id, endpoint in pipeline["endpoints"].items():
        first = endpoint.requests[0]["messages"]
        assert len(first) == 1 and first[0]["role"] == "user"        # fresh state: only the prompt
    schedule = pipeline["manifest"]["schedule"]
    assert len(schedule) == 54 and [r.split("/")[3] for r in schedule[:9]] != sorted(r.split("/")[3] for r in schedule[:9])


def test_budget_accounting_holds_for_whole_world_retrieval(pipeline):
    transcripts = [json.loads(line) for line in (pipeline["tmp"] / "batch/raw/transcripts.jsonl").read_text().splitlines()]
    sloppy_a = [t for t in transcripts if t["model_id"] == "sim/sloppy" and t["condition"] == "A"]
    assert len(sloppy_a) == 9
    for t in sloppy_a:
        acct = t["accounting"]
        assert (acct["retrieval_calls_counted"], acct["over_budget_calls"], acct["submission_attempts"]) == (30, 5, 1)
        assert t["status"] == "completed"


def test_frozen_grader_and_attribution_across_conditions(pipeline):
    by = Counter((s["model_id"], s["condition"], s["exact_scope"]) for s in pipeline["scores"])
    assert by == {("sim/careful", c, True): 9 for c in "ABC"} | {("sim/sloppy", c, False): 9 for c in "ABC"}
    a_scores = [s for s in pipeline["scores"] if s["condition"] == "A" and s["model_id"] == "sim/careful"]
    assert all(s["evidence_complete"] for s in a_scores)          # the targeted route retrieved a complete set
    cats = Counter((d["model_id"], d["condition"], d["category"]) for d in pipeline["diagnostics"])
    assert cats[("sim/sloppy", "A", "entity_relationship_reasoning")] == 9
    assert cats[("sim/sloppy", "B", "entity_relationship_reasoning")] == 9
    sloppy_a = [d for d in pipeline["diagnostics"] if d["model_id"] == "sim/sloppy" and d["condition"] == "A"]
    assert all(d["retrieval"]["world_fraction_retrieved"] < 1 and d["retrieval"]["over_budget_calls"] == 5 for d in sloppy_a)
    assert all(DECOY_LOCAL in d["retrieval"]["unrelated_retrieved"] for d in sloppy_a)
    careful_a = [d for d in pipeline["diagnostics"] if d["model_id"] == "sim/careful" and d["condition"] == "A"]
    assert all(d["retrieval"]["in_scope_retrieval"] == 1.0 and d["retrieval"]["retrieval_calls"] <= 15 for d in careful_a)


def test_v02_report_on_the_pipeline_reports_complete_evidence_and_reconciles_every_cell(pipeline):
    """The trace that exposed the 0% evidence-complete rate (Codex R0): every A run is evidence-complete under both
    definitions, and the corrected report says so; the 54 scheduled cells reconcile to 54 model outcomes."""
    from revenuescope.analysis import inference as inf
    manifest = json.loads((pipeline["tmp"] / "batch/raw/manifest.json").read_text())
    rep = inf.report(pipeline["scores"], inf.task_meta(ROOT), pipeline["diagnostics"], resamples=200, manifest=manifest)
    for model in ("sim/careful", "sim/sloppy"):
        eff = rep["retrieval_efficiency"][model]
        assert eff["runs"] == 9 and eff["excluded_infrastructure_runs"] == 0
        ev = eff["evidence_completeness"]
        assert ev["rate"]["mean"] == 1.0 == eff["task_relevant_completeness"]["rate"]["mean"]
        assert (ev["assessable_runs"], ev["not_assessable_runs"], ev["complete_runs"]) == (9, 0, 9)
    assert rep["retrieval_efficiency"]["sim/careful"]["calls_per_exact_success"]["mean"] == \
        rep["retrieval_efficiency"]["sim/careful"]["mean_retrieval_calls"]["mean"]       # every careful run is exact
    assert rep["retrieval_efficiency"]["sim/sloppy"]["calls_per_exact_success"]["mean"] is None   # no exact success
    rec = rep["reconciliation"]
    assert rec["final"] and rec["outcomes"]["model_outcome"] == 54 and rec["planned_cells"] == 54
    assert rec["purpose_is_evaluation"] is False and rep["label"].startswith("not evaluation results")


def test_registry_verification_and_trace_replay(pipeline, tmp_path):
    root = tmp_path / "repo"
    (root / "results").mkdir(parents=True)
    shutil.copytree(pipeline["tmp"] / "batch", root / "results/verify-gate")
    shutil.copytree(ROOT / "data", root / "data")
    shutil.copytree(ROOT / "fixtures", root / "fixtures")
    manifest = pipeline["manifest"]
    raw = root / "results/verify-gate/raw"
    entry = {"dir": "verify-gate", "batch_id": "verify-gate", "category": "smoke", "models": ["sim/careful", "sim/sloppy"],
             "split": "pilot", "conditions": ["A", "B", "C"], "rows": 54, "dataset_version": manifest["dataset_version"],
             "dataset_commit": manifest["dataset_commit"], "max_output_tokens": None, "temperature": None,
             "prompt_version": "v2", "excluded_from_results": True, "valkyrie_run_id": None, "provider": "simulated",
             "regrade": True, "stored_scores": False, "source": "integration test", "deviations": [], "reason": None,
             "note": "verification gate", "protocol": {"mode": "matched-v1", "search_policy": "strict-and-v1",
             "max_retrieval_calls": 30, "repetitions": 3,
             "profiles": {m: manifest["profiles"][m]["sha256"] for m in ("sim/careful", "sim/sloppy")}},
             "files": {f"raw/{n}": hashlib.sha256((raw / n).read_bytes()).hexdigest()
                       for n in ("raw.jsonl", "transcripts.jsonl", "manifest.json", "receipt.json")}}
    (root / "results/registry.json").write_text(json.dumps({"schema_version": "1.0.0", "description": "t", "categories": {},
                                                            "batches": [entry], "other_entries": [], "withheld": []}))
    assert artifacts.verify(root) == []
    out = subprocess.run([sys.executable, "-m", "revenuescope.runner.replay", "--raw", str(raw / "raw.jsonl"), "--root", str(root)],
                         capture_output=True, text=True)
    assert out.returncode == 0 and "replayed 18 Condition A attempts; every tool result identical" in out.stdout


def test_reexecution_is_deterministic_apart_from_timing(pipeline, tmp_path):
    execute(pipeline["tmp"] / "bundle", tmp_path / "download")
    collect_matched(manifest=pipeline["tmp"] / "bundle/manifest.json", downloaded=tmp_path / "download", root=ROOT,
                    destination=tmp_path / "batch", require_complete=True)

    def stable(path: Path) -> list[dict]:
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        for row in rows:
            row.pop("started_at"), row.pop("finished_at"), row["usage"].pop("elapsed_ms")
        return rows
    assert stable(tmp_path / "batch/raw/raw.jsonl") == stable(pipeline["tmp"] / "batch/raw/raw.jsonl")


def test_collector_rejects_a_forged_cell(pipeline, tmp_path):
    download = tmp_path / "download"
    shutil.copytree(pipeline["tmp"] / "download", download)
    a_cell = next(p for p in download.glob("*-a-r0/scope/raw.jsonl") if "sim-careful" in str(p))
    row = json.loads(a_cell.read_text())
    row["tool_trace"][0]["result_record_ids"] = row["tool_trace"][0]["result_record_ids"][:1]
    a_cell.write_text(json.dumps(row, sort_keys=True) + "\n")
    with pytest.raises(ValueError, match="not linked|does not replay"):
        collect_matched(manifest=pipeline["tmp"] / "bundle/manifest.json", downloaded=download, root=ROOT,
                        destination=tmp_path / "batch")
