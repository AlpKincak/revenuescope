"""Matched A/B/C batches: plans, seeded schedules, isolation, resume, re-attempts, export and frozen-grader input."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from revenuescope.runner.matched import export_batch, load_plan, matched_manifest, prepare_inputs, run_matched_batch, schedule
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.scripted import ScriptedClient, Step

ROOT = Path(__file__).resolve().parents[2]
ANSWER = {"included_record_ids": ["crm:opp_001"], "total_usd_cents": 12000000, "evidence_record_ids": ["crm:opp_001"],
          "task_relevant_relationships": []}
PROFILE = {"profile_id": "scripted-1", "model_id": "scripted/agent", "provider": "openai-compatible",
           "base_url": "https://example.invalid/v1", "max_output_tokens": 2048}


def plan_data(**changes):
    data = {"schema": "revenuescope-matched-plan-1", "split": "dev", "task_ids": ["dev_atlas_001_t01", "dev_atlas_001_t02"],
            "conditions": ["A", "B", "C"], "repetitions": 3, "schedule_seed": 7, "purpose": "verification",
            "condition_a": {"search_policy": "strict-and-v1", "max_retrieval_calls": 30, "max_submissions": 3},
            "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [PROFILE]}
    return {**data, **changes}


def agent(messages):
    """A scripted agent: in A it searches once and submits; in B/C it answers directly."""
    if any(m.get("role") == "tool" for m in messages):
        return Step(calls=(("submit_answer", {"answer": ANSWER}),))
    if "Applications:" in messages[0]["content"]:
        return Step(calls=(("search_crm", {"query": "Atlas"}),))
    return Step(content=json.dumps(ANSWER))


def factory(profile):
    return ScriptedClient([agent, agent, agent])


def test_plan_validation_enforces_adr_0006():
    assert load_plan(plan_data()).repetitions == 3
    for bad in (dict(condition_a={"search_policy": "strict-and-v1", "max_retrieval_calls": 40, "max_submissions": 3}),
                dict(prompt={"submission_policy": "strict-json", "prompt_v2": True}), dict(conditions=["A", "D"]),
                dict(task_ids=["pilot_helix_001_t01"]), dict(purpose="tuning"), dict(profiles=[PROFILE, PROFILE]),
                dict(profiles=[{**PROFILE, "base_url": "http://plain.example"}]), dict(extra=1)):
        with pytest.raises(ValueError):
            load_plan(plan_data(**bad))


def test_schedule_is_seeded_reproducible_and_complete():
    plan = load_plan(plan_data())
    runs = schedule(plan, "b1")
    assert runs == schedule(load_plan(plan_data()), "b1")
    assert runs != schedule(load_plan(plan_data(schedule_seed=8)), "b1")
    assert len(runs) == 2 * 3 * 3 and len({r.run_id for r in runs}) == 18
    assert Counter(r.condition for r in runs) == {"A": 6, "B": 6, "C": 6}
    assert [r.condition for r in runs] != sorted(r.condition for r in runs)        # interleaved, not blocked


def test_manifest_records_protocol_and_prompts_share_the_v2_block():
    plan = load_plan(plan_data())
    prepared = prepare_inputs(plan, ROOT)
    manifest = matched_manifest(plan, prepared, batch_id="b1", root=ROOT, git_commit="0" * 40, created_at="t")
    assert manifest["mode"] == "matched-v1" and manifest["excluded_from_results"] is True
    assert manifest["limits"] == {"max_retrieval_calls": 30, "max_submissions": 3, "max_turns": 40}
    assert manifest["profiles"]["scripted/agent"]["sha256"] and len(manifest["planned_cells"]) == 18
    assert manifest["schedule"] == [r.run_id for r in schedule(plan, "b1")]
    a, b = prepared["dev_atlas_001_t01", "A"][0].prompt, prepared["dev_atlas_001_t01", "B"][0].prompt
    shared = b.split("\n\nObjective:")[0]
    assert a.startswith(shared) and "Applications:" in a and "Applications:" not in b


def test_batch_runs_every_cell_freshly_resumes_and_grades(tmp_path):
    plan = load_plan(plan_data())
    made = []

    def counting(profile):
        made.append(profile.model_id)
        return factory(profile)
    summary = run_matched_batch(plan, ROOT, batch_id="b1", store_root=tmp_path / "s", client_factory=counting,
                                git_commit="0" * 40)
    assert summary["executed_attempts"] == 18 == len(made) and summary["statuses"] == {"completed": 18}
    again = run_matched_batch(plan, ROOT, batch_id="b1", store_root=tmp_path / "s", client_factory=counting,
                              git_commit="0" * 40)
    assert again["executed_attempts"] == 0 and len(made) == 18
    receipt = export_batch(tmp_path / "s", plan, "b1", tmp_path / "out")
    assert receipt["attempt_rows"] == 18 and receipt["batch_complete"]
    transcripts = [json.loads(line) for line in (tmp_path / "out/raw/transcripts.jsonl").read_text().splitlines()]
    assert all(t["inference_profile_sha256"] for t in transcripts) and len(transcripts) == 18
    audit = prepare_matched_grader_input(raw=tmp_path / "out/raw/raw.jsonl", manifest=tmp_path / "out/raw/manifest.json",
                                         output=tmp_path / "adapted")
    assert audit["graded_rows"] == 18
    proc = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp_path / "adapted/grader-input.jsonl"),
                           "--environment", str(ROOT / "fixtures/atlas"), "--output", str(tmp_path / "scores.jsonl")],
                          capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    scores = [json.loads(line) for line in (tmp_path / "scores.jsonl").read_text().splitlines()]
    assert Counter(s["condition"] for s in scores) == {"A": 6, "B": 6, "C": 6}
    a_scores = [s for s in scores if s["condition"] == "A"]
    assert all(s["retrieved_source_ids"] for s in a_scores)        # the grader read A's tool trace


def test_infrastructure_failures_get_exactly_one_reattempt(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t02"], conditions=["B"], repetitions=1))

    class Down:
        def complete(self, messages, tools):
            raise ProviderError("down")
    run_matched_batch(plan, ROOT, batch_id="b2", store_root=tmp_path / "s", client_factory=lambda p: Down(),
                      git_commit="0" * 40)
    second = run_matched_batch(plan, ROOT, batch_id="b2", store_root=tmp_path / "s", client_factory=factory,
                               git_commit="0" * 40)
    assert second["executed_attempts"] == 1 and second["statuses"] == {"completed": 1}
    third = run_matched_batch(plan, ROOT, batch_id="b2", store_root=tmp_path / "s", client_factory=factory,
                              git_commit="0" * 40)
    assert third["executed_attempts"] == 0
    export_batch(tmp_path / "s", plan, "b2", tmp_path / "out")
    audit = prepare_matched_grader_input(raw=tmp_path / "out/raw/raw.jsonl", manifest=tmp_path / "out/raw/manifest.json",
                                         output=tmp_path / "adapted")
    assert [(r["attempt_index"], r["graded"]) for r in audit["rows"]] == [(0, False), (1, True)]


def test_a_different_plan_cannot_reuse_a_store(tmp_path):
    run_matched_batch(load_plan(plan_data(conditions=["B"], repetitions=1)), ROOT, batch_id="b3",
                      store_root=tmp_path / "s", client_factory=factory, git_commit="0" * 40)
    with pytest.raises(ValueError, match="different plan"):
        run_matched_batch(load_plan(plan_data(conditions=["B"], repetitions=2)), ROOT, batch_id="b3",
                          store_root=tmp_path / "s", client_factory=factory, git_commit="0" * 40)


def test_grader_input_rejects_foreign_or_tampered_rows(tmp_path):
    plan = load_plan(plan_data(conditions=["A"], repetitions=1, task_ids=["dev_atlas_001_t02"]))
    run_matched_batch(plan, ROOT, batch_id="b4", store_root=tmp_path / "s", client_factory=factory, git_commit="0" * 40)
    export_batch(tmp_path / "s", plan, "b4", tmp_path / "out")
    raw = tmp_path / "out/raw/raw.jsonl"
    row = json.loads(raw.read_text())
    tampered = tmp_path / "t.jsonl"
    tampered.write_text(json.dumps({**row, "submission_raw": '{"x": 1}'}) + "\n")
    with pytest.raises(ValueError, match="disagrees"):
        prepare_matched_grader_input(raw=tampered, manifest=tmp_path / "out/raw/manifest.json", output=tmp_path / "a1")
    tampered.write_text(json.dumps({**row, "batch_id": "other"}) + "\n")
    with pytest.raises(ValueError, match="does not belong"):
        prepare_matched_grader_input(raw=tampered, manifest=tmp_path / "out/raw/manifest.json", output=tmp_path / "a2")


def test_grader_input_enforces_the_reattempt_rule_and_lists_missing_cells(tmp_path):
    """ADR-0007 A8: attempts are 0 or 1, earlier attempts must be infrastructure, and planned cells without any
    attempt are listed in the audit."""
    plan = load_plan(plan_data(conditions=["B"], repetitions=2, task_ids=["dev_atlas_001_t02"]))
    run_matched_batch(plan, ROOT, batch_id="b5", store_root=tmp_path / "s", client_factory=factory, git_commit="0" * 40)
    export_batch(tmp_path / "s", plan, "b5", tmp_path / "out")
    manifest = tmp_path / "out/raw/manifest.json"
    first, second = [json.loads(line) for line in (tmp_path / "out/raw/raw.jsonl").read_text().splitlines()]
    variant = tmp_path / "v.jsonl"

    def prepare(rows, name):
        variant.write_text("".join(json.dumps(r) + "\n" for r in rows))
        return prepare_matched_grader_input(raw=variant, manifest=manifest, output=tmp_path / name)

    audit = prepare([first], "one")
    assert audit["planned_cells"] == 2 and audit["missing_planned_cells"] == [second["run_id"]]
    assert audit["rows"][0]["status"] == "completed"
    with pytest.raises(ValueError, match="model outcome was re-attempted"):
        prepare([first, {**first, "attempt_index": 1}], "re")
    with pytest.raises(ValueError, match="at most one re-attempt"):
        prepare([{**first, "status": "provider_error", "submission_raw": None, "submission_parsed": None},
                 {**first, "attempt_index": 2}], "two")
    only_retry = prepare([{**first, "attempt_index": 1}, second], "retry")
    assert only_retry["reattempted_without_original_artifact"] == [first["run_id"]]
    assert only_retry["missing_planned_cells"] == []


def test_dry_run_cli_makes_no_calls(tmp_path):
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan_data()))
    out = subprocess.run([sys.executable, "-m", "revenuescope.runner.matched", "--plan", str(path), "--dataset-root",
                          str(ROOT), "--batch-id", "b5", "--dry-run"], capture_output=True, text=True, check=True)
    preview = json.loads(out.stdout)
    assert preview["cells"] == 18 and preview["by_condition"] == {"A": 6, "B": 6, "C": 6}
    assert "No model was called" in preview["note"]


def test_matched_b_and_c_prompts_equal_the_historical_heldout_prompts():
    """A comparable B/C rerun sends byte-identical prompts to the stored hackathon held-out run (all 48 cells)."""
    stored = json.loads((ROOT / "results/adr0005-heldout-v011-v2-bc/raw/manifest.json").read_text())
    tasks = sorted({key.split("/")[0] for key in stored["rendered_prompt_sha256"]})
    plan = load_plan(plan_data(split="heldout", task_ids=tasks, conditions=["B", "C"], purpose="evaluation"))
    prepared = prepare_inputs(plan, ROOT)
    proto = matched_manifest(plan, prepared, batch_id="x", root=ROOT, git_commit="0" * 40, created_at="t")
    assert len(tasks) == 24
    assert proto["rendered_prompt_sha256"] == stored["rendered_prompt_sha256"]
    assert proto["prompt_template_sha256"]["B"] == stored["prompt_template_sha256"]["B"]
    assert proto["prompt_template_sha256"]["C"] == stored["prompt_template_sha256"]["C"]
