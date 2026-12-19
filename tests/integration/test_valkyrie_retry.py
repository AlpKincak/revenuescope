"""Valkyrie infrastructure re-attempts (ADR-0006, D10) with simulated responses: only infrastructure is retried."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.data import artifacts
from revenuescope.diagnostics.worlds import World
from revenuescope.runner import matched_bundle
from revenuescope.runner.matched import load_plan
from revenuescope.runner.matched_agent import run_cell
from revenuescope.runner.matched_bundle import build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input
from revenuescope.runner.matched_retry import build_retry_bundle, merge_retry, retry_plan
from revenuescope.runner.mock import ProviderError, ProviderTimeout

ROOT = Path(__file__).resolve().parents[2]
WORLDS = {w: World.load(ROOT / "data/pilot" / w) for w in ("pilot_helix_001", "pilot_orion_001")}
PLAN = {"schema": "revenuescope-matched-plan-1", "split": "pilot", "task_ids": ["pilot_helix_001_t02", "pilot_orion_001_t01"],
        "conditions": ["A", "B", "C"], "repetitions": 2, "schedule_seed": 3, "purpose": "verification",
        "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3},
        "prompt": {"submission_policy": "adr-0005", "prompt_v2": True},
        "profiles": [{"profile_id": "sim", "model_id": "sim/model", "provider": "openai-compatible",
                      "base_url": "https://sim.invalid/v1", "max_output_tokens": 2048}]}
# Attempt-0 behaviour per cell (task, condition, repetition). Unlisted cells answer correctly.
FAULTS = {("pilot_helix_001_t02", "A", 0): "provider_error", ("pilot_orion_001_t01", "B", 1): "timeout",
          ("pilot_helix_001_t02", "C", 1): "missing", ("pilot_orion_001_t01", "A", 0): "crash",
          ("pilot_helix_001_t02", "A", 1): "text", ("pilot_helix_001_t02", "B", 0): "wrong"}


def answer(task_id: str, condition: str, wrong: bool) -> dict:
    world = WORLDS[task_id.rsplit("_t", 1)[0]]
    ids = list(world.keys[task_id]["included_canonical_ids"])
    if wrong:
        ids = ids[:-1] or sorted(world.unrelated_records(task_id))[:1]
    local = [sorted(world.aliases(i))[0] for i in ids]
    return {"included_record_ids": ids if condition == "C" else local, "total_usd_cents": 1,
            "evidence_record_ids": [], "task_relevant_relationships": []}


class Sim:
    def __init__(self, cell: dict, mode: str | None):
        self.cell, self.mode, self.requests = cell, mode, 0

    def __call__(self, body: dict) -> dict:
        self.requests += 1
        if self.mode == "provider_error" and self.requests == 2:
            raise ProviderError("Provider HTTP status 503")
        if self.mode == "timeout":
            raise ProviderTimeout("Provider request timed out")
        if self.mode == "crash":
            raise RuntimeError("sandbox disk full")
        cond, task = self.cell["condition"], self.cell["task"]["task_id"]
        if self.mode == "text":
            return self.reply(content="The answer is the open pipeline.")
        result = answer(task, cond, wrong=self.mode == "wrong")
        if cond != "A":
            return self.reply(content=json.dumps(result))
        if body["messages"][-1]["role"] == "tool":
            return self.reply(calls=[("submit_answer", {"answer": result})])
        return self.reply(calls=[("search_crm", {"query": "open"})])

    @staticmethod
    def reply(content=None, calls=()):
        message = {"role": "assistant", "content": content}
        if calls:
            message["tool_calls"] = [{"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}
                                     for i, (n, a) in enumerate(calls)]
        return {"choices": [{"message": message, "finish_reason": "tool_calls" if calls else "stop"}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 10}}


def run_bundle(bundle: Path, download: Path, faulty: bool) -> None:
    for cell_file in sorted(bundle.glob("datasets/*/*/environment/cell.json")):
        cell = json.loads(cell_file.read_text())
        mode = FAULTS.get((cell["task"]["task_id"], cell["condition"], cell["repeat_index"])) if faulty else None
        if mode == "missing":
            continue                                   # the sandbox failed before the agent wrote anything
        run_cell(cell, model=cell["model_id"], api_key="k", output=download / cell_file.parent.parent.name / "scope",
                 transport=Sim(cell, mode))


@pytest.fixture(scope="module")
def flow(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("retry")
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    manifest = build_matched_bundle(load_plan(PLAN), ROOT, tmp / "bundle", batch_id="retry-gate", dataset_commit=commit,
                                    secret_name="sim-key")
    run_bundle(tmp / "bundle", tmp / "download", faulty=True)
    first = collect_matched(manifest=tmp / "bundle/manifest.json", downloaded=tmp / "download", root=ROOT, destination=tmp / "batch")
    plan = retry_plan(manifest, tmp / "batch")
    retry_manifest = build_retry_bundle(tmp / "bundle", tmp / "batch", tmp / "retry-bundle", root=ROOT)
    run_bundle(tmp / "retry-bundle", tmp / "retry-download", faulty=False)
    collect_matched(manifest=tmp / "retry-bundle/manifest.json", downloaded=tmp / "retry-download", root=ROOT,
                    destination=tmp / "retry-batch", require_complete=True)
    merged = merge_retry(tmp / "batch", tmp / "retry-batch", tmp / "merged")
    return dict(tmp=tmp, manifest=manifest, first=first, plan=plan, retry_manifest=retry_manifest, merged=merged)


def key(flow, task, condition, rep):
    return next(r for r, c in flow["manifest"]["cells"].items()
                if r.split("/")[1] == task and r.split("/")[3] == condition and r.endswith(f"/{rep}"))


def test_first_pass_records_infrastructure_and_model_outcomes_separately(flow):
    assert flow["first"]["missing_cells"] == [key(flow, "pilot_helix_001_t02", "C", 1)]
    rows = {r["run_id"]: r for r in map(json.loads, (flow["tmp"] / "batch/raw/raw.jsonl").read_text().splitlines())}
    assert rows[key(flow, "pilot_helix_001_t02", "A", 0)]["status"] == "provider_error"
    assert rows[key(flow, "pilot_helix_001_t02", "A", 0)]["tool_trace"]          # partial trace preserved
    assert rows[key(flow, "pilot_orion_001_t01", "B", 1)]["status"] == "provider_error"
    crash = rows[key(flow, "pilot_orion_001_t01", "A", 0)]
    assert crash["status"] == "harness_error" and crash["error"] == "harness_error: RuntimeError"   # sanitized (A9)
    assert "sandbox disk full" not in json.dumps(crash)
    assert rows[key(flow, "pilot_helix_001_t02", "A", 1)]["status"] == "invalid_output"


def test_only_infrastructure_failures_are_eligible(flow):
    eligible = set(flow["plan"]["retry"])
    assert eligible == {key(flow, "pilot_helix_001_t02", "A", 0), key(flow, "pilot_orion_001_t01", "B", 1),
                        key(flow, "pilot_helix_001_t02", "C", 1), key(flow, "pilot_orion_001_t01", "A", 0)}
    reasons = flow["plan"]["not_retried"]
    assert reasons[key(flow, "pilot_helix_001_t02", "A", 1)] == "model outcome invalid_output: never retried"
    assert reasons[key(flow, "pilot_helix_001_t02", "B", 0)] == "model outcome completed: never retried"   # wrong answer
    assert len(reasons) == 8


def test_retry_cells_are_the_original_cells_with_a_new_attempt_index(flow):
    bundle, retry = flow["tmp"] / "bundle", flow["tmp"] / "retry-bundle"
    for run_id, entry in flow["retry_manifest"]["cells"].items():
        original = flow["manifest"]["cells"][run_id]
        old = json.loads((bundle / "datasets" / original["dataset"] / original["cell"] / "environment/cell.json").read_text())
        new = json.loads((retry / "datasets" / entry["dataset"] / entry["cell"] / "environment/cell.json").read_text())
        assert new["attempt_index"] == 1 and {**new, "attempt_index": 0} == old
    agent_files = lambda b: {p.relative_to(b).as_posix(): p.read_bytes() for p in (b / "agent").rglob("*") if p.is_file()}
    assert agent_files(bundle) == agent_files(retry)


def test_merged_batch_keeps_every_attempt_and_grades_terminal_ones(flow, tmp_path):
    merged = flow["merged"]
    assert merged["batch_complete"] and merged["statuses"] == {"completed": 11, "invalid_output": 1}
    assert merged["retried"][key(flow, "pilot_helix_001_t02", "C", 1)] == {"original": "missing", "re_attempt": "completed"}
    raw = flow["tmp"] / "merged/raw/raw.jsonl"
    assert len(raw.read_text().splitlines()) == 15                  # 12 cells; 3 kept failed originals + 4 re-attempts
    audit = prepare_matched_grader_input(raw=raw, manifest=flow["tmp"] / "merged/raw/manifest.json", output=tmp_path / "adapted")
    assert audit["graded_rows"] == 12 and sum(not r["graded"] for r in audit["rows"]) == 3
    envs = [arg for w in WORLDS for arg in ("--environment", str(ROOT / "data/pilot" / w))]
    graded = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp_path / "adapted/grader-input.jsonl"),
                             *envs, "--output", str(tmp_path / "scores.jsonl")], capture_output=True, text=True)
    assert graded.returncode == 0, graded.stderr
    assert sum(1 for _ in (tmp_path / "scores.jsonl").read_text().splitlines()) == 12


def test_model_outcomes_can_never_be_slipped_into_a_retry(flow, tmp_path):
    forged = tmp_path / "forged"
    shutil.copytree(flow["tmp"] / "retry-batch", forged)
    original = {r["run_id"]: r for r in map(json.loads, (flow["tmp"] / "batch/raw/raw.jsonl").read_text().splitlines())}
    bad = dict(original[key(flow, "pilot_helix_001_t02", "A", 1)], attempt_index=1, status="completed")
    with (forged / "raw/raw.jsonl").open("a") as fh:
        fh.write(json.dumps(bad) + "\n")
    with pytest.raises(ValueError, match="model outcomes are never re-attempted"):
        merge_retry(flow["tmp"] / "batch", forged, tmp_path / "out")


def test_no_second_retry_and_same_runner_only(flow, tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="cannot be retried again"):
        build_retry_bundle(flow["tmp"] / "retry-bundle", flow["tmp"] / "retry-batch", tmp_path / "again", root=ROOT)
    monkeypatch.setattr(matched_bundle, "runner_source_sha256", lambda: "0" * 64)
    with pytest.raises(ValueError, match="same runner source"):
        build_retry_bundle(flow["tmp"] / "bundle", flow["tmp"] / "batch", tmp_path / "other", root=ROOT)


def test_registry_verifies_the_merged_batch_and_rejects_extra_attempts(flow, tmp_path):
    root = tmp_path / "repo"
    (root / "results").mkdir(parents=True)
    shutil.copytree(flow["tmp"] / "merged", root / "results/retry-gate")
    for d in ("data", "fixtures"):
        shutil.copytree(ROOT / d, root / d)
    raw, manifest = root / "results/retry-gate/raw", flow["manifest"]

    def register():
        entry = {"dir": "retry-gate", "batch_id": "retry-gate", "category": "smoke", "models": ["sim/model"], "split": "pilot",
                 "conditions": ["A", "B", "C"], "rows": len(raw.joinpath("raw.jsonl").read_text().splitlines()),
                 "dataset_version": manifest["dataset_version"], "dataset_commit": manifest["dataset_commit"],
                 "max_output_tokens": None, "temperature": None, "prompt_version": "v2", "excluded_from_results": True,
                 "valkyrie_run_id": None, "provider": "simulated", "regrade": True, "stored_scores": False, "source": "test",
                 "deviations": [], "reason": None, "note": "retry gate",
                 "protocol": {"mode": "matched-v1", "search_policy": "strict-and-v1", "max_retrieval_calls": 30,
                              "repetitions": 2, "profiles": {"sim/model": manifest["profiles"]["sim/model"]["sha256"]}},
                 "files": {f"raw/{p.name}": hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.iterdir()}}
        (root / "results/registry.json").write_text(json.dumps({"schema_version": "1.0.0", "description": "t", "categories": {},
                                                                "batches": [entry], "other_entries": [], "withheld": []}))
    register()
    assert artifacts.verify(root) == []
    rows = [json.loads(line) for line in raw.joinpath("raw.jsonl").read_text().splitlines()]
    third = dict(next(r for r in rows if r["attempt_index"] == 1), attempt_index=2)
    raw.joinpath("raw.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows + [third]))
    register()
    assert any("at most one re-attempt" in e for e in artifacts.verify(root))
