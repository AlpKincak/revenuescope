"""A matched A/B/C batch registered in results/ verifies under ADR-0006 D17, and its traces replay byte for byte."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.data import artifacts
from revenuescope.runner.matched import export_batch, load_plan, run_matched_batch
from revenuescope.runner.package import runner_identity
from revenuescope.runner.scripted import ScriptedClient, Step

ROOT = Path(__file__).resolve().parents[2]
ANSWER = {"included_record_ids": ["crm:opp_001"], "total_usd_cents": 12000000, "evidence_record_ids": ["crm:opp_001"],
          "task_relevant_relationships": []}
PROFILE = {"profile_id": "scripted-1", "model_id": "scripted/agent", "provider": "openai-compatible",
           "base_url": "https://example.invalid/v1", "max_output_tokens": 2048}
PLAN = {"schema": "revenuescope-matched-plan-1", "split": "dev", "task_ids": ["dev_atlas_001_t02"],
        "conditions": ["A", "B", "C"], "repetitions": 3, "schedule_seed": 1, "purpose": "evaluation",
        "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3},
        "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [PROFILE]}


def agent(messages):
    if any(m.get("role") == "tool" for m in messages):
        return Step(calls=(("submit_answer", {"answer": ANSWER}),))
    if "Applications:" in messages[0]["content"]:
        return Step(calls=(("search_crm", {"query": "Atlas"}), ("get_record", {"app": "crm", "record_id": "crm:opp_001"})))
    return Step(content=json.dumps(ANSWER))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture()
def root(tmp_path):
    plan = load_plan(PLAN)
    # ADR-0007 A9: an evaluation-purpose batch starts only under an approval in a registry, for this runner
    approval = {"plan_sha256": "test", "approved_by": "test", "approved_on": "2026-12-19",
                "runner_source_sha256": runner_identity()}
    approvals = tmp_path / "approvals.json"
    approvals.write_text(json.dumps({"schema": "revenuescope-evaluation-approvals-1", "approvals": [approval]}))
    run_matched_batch(plan, ROOT, batch_id="matched-mock", store_root=tmp_path / "store",
                      client_factory=lambda p: ScriptedClient([agent, agent, agent]), git_commit="0" * 40,
                      approval=approval, approvals_path=approvals)
    root = tmp_path / "repo"
    (root / "results").mkdir(parents=True)
    batch = root / "results" / "matched-mock"
    export_batch(tmp_path / "store", plan, "matched-mock", batch)
    shutil.copytree(ROOT / "data", root / "data")
    shutil.copytree(ROOT / "fixtures", root / "fixtures")
    manifest = json.loads((batch / "raw/manifest.json").read_text())
    entry = {
        "dir": "matched-mock", "batch_id": "matched-mock", "category": "headline", "models": ["scripted/agent"],
        "split": "dev", "conditions": ["A", "B", "C"], "rows": 9, "dataset_version": manifest["dataset_version"],
        "dataset_commit": None, "max_output_tokens": None, "temperature": None, "prompt_version": "v2",
        "excluded_from_results": False, "valkyrie_run_id": None, "provider": "scripted", "regrade": True,
        "stored_scores": False, "source": "test", "deviations": [], "reason": None, "note": "mock",
        "protocol": {"mode": "matched-v1", "search_policy": "strict-and-v1", "max_retrieval_calls": 30, "repetitions": 3,
                     "profiles": {"scripted/agent": manifest["profiles"]["scripted/agent"]["sha256"]}},
        "files": {f"raw/{n}": sha(batch / "raw" / n) for n in ("raw.jsonl", "manifest.json", "transcripts.jsonl", "receipt.json")},
    }
    registry = {"schema_version": "1.0.0", "description": "test", "categories": {}, "batches": [entry],
                "other_entries": [], "withheld": []}
    (root / "results/registry.json").write_text(json.dumps(registry))
    return root


def registry(root):
    return json.loads((root / "results/registry.json").read_text())


def rewrite(root, reg):
    (root / "results/registry.json").write_text(json.dumps(reg))


def test_matched_batch_verifies_as_a_headline_without_the_historical_settings(root):
    assert artifacts.verify(root) == []


def test_registry_protocol_must_match_the_manifest(root):
    reg = registry(root)
    reg["batches"][0]["protocol"]["max_retrieval_calls"] = 40
    rewrite(root, reg)
    assert any("registry protocol does not match" in e for e in artifacts.verify(root))


def test_profile_hash_and_transcript_links_are_checked(root):
    batch = root / "results/matched-mock/raw"
    manifest = json.loads((batch / "manifest.json").read_text())
    manifest["profiles"]["scripted/agent"]["max_output_tokens"] = 9999       # profile changed, hash not updated
    (batch / "manifest.json").write_text(json.dumps(manifest))
    lines = (batch / "transcripts.jsonl").read_text().splitlines()
    first = json.loads(lines[0])
    first["raw_row_sha256"] = "0" * 64
    (batch / "transcripts.jsonl").write_text("\n".join([json.dumps(first)] + lines[1:]) + "\n")
    reg = registry(root)
    reg["batches"][0]["files"].update({"raw/manifest.json": sha(batch / "manifest.json"),
                                       "raw/transcripts.jsonl": sha(batch / "transcripts.jsonl")})
    rewrite(root, reg)
    errors = artifacts.verify(root)
    assert any("inference profile for scripted/agent" in e for e in errors)
    assert any("is missing or not linked" in e for e in errors)


def test_replay_cli_confirms_every_tool_result(root):
    raw = root / "results/matched-mock/raw/raw.jsonl"
    out = subprocess.run([sys.executable, "-m", "revenuescope.runner.replay", "--raw", str(raw), "--root", str(root)],
                         capture_output=True, text=True)
    assert out.returncode == 0 and "replayed 3 Condition A attempts; every tool result identical" in out.stdout
    rows = [json.loads(line) for line in raw.read_text().splitlines()]
    a = next(r for r in rows if r["condition"] == "A")
    a["tool_trace"][0]["result_digest"] = "f" * 64
    raw.write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = subprocess.run([sys.executable, "-m", "revenuescope.runner.replay", "--raw", str(raw), "--root", str(root)],
                         capture_output=True, text=True)
    assert out.returncode == 1 and "MISMATCH" in out.stdout
