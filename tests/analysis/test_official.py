"""ADR-0007 A9: official evaluation results only from an approved plan with verified lineage and trusted grading.

The fixture runs a complete simulated grid (every public development task x A, B, C x 3 repetitions) through the real
local runner, exports it, approves the plan in a temporary registry and checks the official verifier. The adversarial
cases are the independent A8 audit's reproductions (C1, C2): each must be refused."""

import hashlib
import json
import shutil

import pytest

from revenuescope.analysis import official
from revenuescope.analysis.official import NotOfficial, grader_identity, official_report
from revenuescope.runner.agent_loop import canonical, sha256_text
from revenuescope.runner.matched import export_batch, load_plan, run_matched_batch, snapshot_destination
from revenuescope.runner.package import BATCH_ENTRY, runner_identity
from revenuescope.runner.tool_client import TOOL_CALL_POLICY
from tests.runner.test_matched import ROOT, factory

DEV = ROOT / "datasets/v0.2"
PROFILE = {"profile_id": "sim-1", "model_id": "sim/model", "provider": "openai-compatible",
           "base_url": "https://sim.invalid/v1", "max_output_tokens": 32768, "temperature": 0,
           "context_window_tokens": 1048576, "cumulative_input_token_cap": 3500000, "cumulative_token_cap": 5500000,
           "request_timeout_seconds": 600, "run_timeout_seconds": 36000}
PLAN = {"schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev", "task_ids": "all",
        "conditions": ["A", "B", "C"], "repetitions": 3, "schedule_seed": 20261219, "purpose": "evaluation",
        "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": 50, "max_submissions": 3},
        "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [PROFILE]}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dev_freeze():
    index = DEV / "index.json"
    return {"index_sha256": sha(index), "dataset_hash": json.loads(index.read_text())["dataset_hash"],
            "protocol_sha256": json.loads((DEV / "freeze.json").read_text())["protocol_sha256"]}


def approve(tmp, plan_path, **changes):
    entry = {"plan_sha256": sha(plan_path), "plan_path": plan_path.name, "approved_by": "test", "approved_on": "2026-12-19",
             "runner_source_sha256": runner_identity(), "batch_runner_sha256": runner_identity(BATCH_ENTRY),
             "tool_call_policy": TOOL_CALL_POLICY,
             "grader_source_sha256": grader_identity(), "analysis": {"resamples": 2000, "seed": 0},
             "spending_authorization": "none (simulated)", **changes}
    path = tmp / f"approvals-{len(list(tmp.glob('approvals-*.json')))}.json"
    path.write_text(json.dumps({"schema": "revenuescope-evaluation-approvals-1", "approvals": [entry]}))
    return path


def tasks():
    index = json.loads((DEV / "index.json").read_text())
    return sorted(t for e in index["environments"] if e["split"] == "dev" for t in e["difficulties"])


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("official")
    plan_path = tmp / "plan.json"
    plan_path.write_text(json.dumps(PLAN, indent=2))
    plan = load_plan({**PLAN, "task_ids": tasks()})
    approvals = approve(tmp, plan_path)
    with pytest.raises(ValueError, match="needs an approved plan"):         # never without the approval
        run_matched_batch(plan, DEV, batch_id="official-sim", store_root=tmp / "unapproved", client_factory=factory,
                          git_commit="0" * 40)
    assert not (tmp / "unapproved").exists()                                 # refused before anything was persisted
    official.execute_official(plan_path, DEV, batch_id="official-sim", store_root=tmp / "store", git_commit="0" * 40,
                              approvals_path=approvals, freeze=dev_freeze(), split="dev", client_factory=factory,
                              created_at="2026-12-19T00:00:00+00:00")
    export = snapshot_destination(tmp / "exports")
    export_batch(tmp / "store", plan, "official-sim", export)
    return {"tmp": tmp, "plan": plan_path, "export": export, "approvals": approvals}


def report(b, export=None, plan=None, approvals=None, **kw):
    return official_report(export or b["export"], DEV, plan or b["plan"], approvals_path=approvals or b["approvals"],
                           freeze=dev_freeze(), split="dev", **kw)


def copy_export(b, name):
    target = b["tmp"] / name
    shutil.copytree(b["export"], target)
    return target


def rewrite(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def reseal(export):
    """Refresh the receipt's file hashes after a deliberate edit, so a check deeper than the receipt must refuse it."""
    receipt = json.loads((export / "raw/receipt.json").read_text())
    receipt["sha256"] = {n: sha(export / "raw" / n) for n in receipt["sha256"]}
    (export / "raw/receipt.json").write_text(json.dumps(receipt))


def test_a_complete_approved_verified_grid_is_official_and_carries_its_lineage(batch):
    rep, lineage = report(batch)
    cells = len(tasks()) * 3 * 3
    assert rep["label"] == "v0.2 evaluation results" and rep["reconciliation"]["final"]
    assert rep["reconciliation"]["planned_cells"] == cells == len(lineage["cells"])
    assert rep["resamples"] == 2000 and rep["seed"] == 0
    assert rep["official"]["grader_source_sha256"] == grader_identity()
    assert all(len(c[k]) == 64 for c in lineage["cells"] for k in ("raw_row_sha256", "transcript_sha256",
                                                                   "grader_input_sha256", "score_sha256"))
    assert rep["retrieval_efficiency"]["sim/model"]["runs"] == len(tasks()) * 3


def test_an_unapproved_or_differently_approved_plan_is_refused(batch, tmp_path):
    empty = tmp_path / "none.json"
    empty.write_text(json.dumps({"schema": "revenuescope-evaluation-approvals-1", "approvals": []}))
    with pytest.raises(NotOfficial, match="no \\(or more than one\\) approval"):
        report(batch, approvals=empty)
    for changes, message in (({"analysis": {"resamples": 1, "seed": 99}}, "analysis settings"),
                             ({"runner_source_sha256": "0" * 64}, "runner other than the approved"),
                             ({"batch_runner_sha256": "0" * 64}, "runner other than the approved"),
                             ({"grader_source_sha256": "0" * 64}, "grader source differs"),
                             ({"tool_call_policy": "pre-a8"}, "another tool-call policy")):
        with pytest.raises(NotOfficial, match=message):
            report(batch, approvals=approve(tmp_path, batch["plan"], **changes))


@pytest.mark.parametrize("changes, message", [
    ({"task_ids": ["dev_corvane_001_t01"]}, "abridged grid"),          # C1: a one-cell or abridged grid
    ({"repetitions": 1}, "registered 3"),
    ({"conditions": ["B"]}, "registered"),
    ({"purpose": "calibration"}, "not an evaluation plan"),
])
def test_an_approved_but_unregistered_design_is_refused(batch, tmp_path, changes, message):
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({**PLAN, **changes}))
    with pytest.raises(NotOfficial, match=message):
        report(batch, plan=plan, approvals=approve(tmp_path, plan))


def test_a_substituted_profile_or_altered_manifest_is_refused(batch):
    export = copy_export(batch, "substituted")
    manifest = json.loads((export / "raw/manifest.json").read_text())
    manifest["profiles"]["sim/model"]["sha256"] = "f" * 64
    manifest["dataset_protocol"]["record_format"] = "substituted"
    (export / "raw/manifest.json").write_text(json.dumps(manifest))
    reseal(export)
    with pytest.raises(NotOfficial, match="manifest differs from the one the approved plan generates"):
        report(batch, export=export)


def test_altered_scores_are_refused_by_trusted_re_execution(batch, tmp_path):
    rep, _ = report(batch)
    scores = tmp_path / "scores.jsonl"
    verified = official.verify_official(batch["export"], DEV, batch["plan"], approvals_path=batch["approvals"],
                                        freeze=dev_freeze(), split="dev")
    scores.write_bytes(verified["score_bytes"])
    report(batch, scores_path=scores)                                    # the honest scores pass
    rows = [json.loads(line) for line in scores.read_text().splitlines()]
    rows[0] = {**rows[0], "exact_scope": not rows[0]["exact_scope"]}     # C2: flip one frozen-grader result
    rewrite(scores, rows)
    with pytest.raises(NotOfficial, match="altered scores"):
        report(batch, scores_path=scores)


def mutate_transcript(batch, name, change):
    export = copy_export(batch, name)
    lines = [json.loads(line) for line in (export / "raw/transcripts.jsonl").read_text().splitlines()]
    lines[0] = change(lines[0])
    rewrite(export / "raw/transcripts.jsonl", lines)
    reseal(export)
    return export


@pytest.mark.parametrize("name, change, message", [
    ("pre-a8", lambda t: {**t, "schema": "revenuescope-transcript-1", "tool_call_policy": "pre-a8"}, "transcript schema"),
    ("embedded-profile", lambda t: {**t, "inference_profile": {**t["inference_profile"], "model_id": "substitute/x"}},
     "embedded inference profile"),
    ("status", lambda t: {**t, "status": "timeout"}, "transcript status 'timeout' differs from the raw row"),
    ("attempt", lambda t: {**t, "attempt_index": 1}, "no transcript for .* attempt 0"),
    ("runner", lambda t: {**t, "runner_source_sha256": "0" * 64}, "runner identity"),
])
def test_mismatched_transcripts_are_refused(batch, name, change, message):
    with pytest.raises(NotOfficial, match=message):
        report(batch, export=mutate_transcript(batch, name, change))


def test_an_altered_raw_row_or_a_stale_receipt_is_refused(batch):
    export = copy_export(batch, "raw-edit")
    rows = [json.loads(line) for line in (export / "raw/raw.jsonl").read_text().splitlines()]
    rows[0] = {**rows[0], "status": "timeout", "submission_raw": None, "submission_parsed": None}
    rewrite(export / "raw/raw.jsonl", rows)
    with pytest.raises(NotOfficial, match="does not match its receipt hash"):
        report(batch, export=export)
    reseal(export)
    with pytest.raises(NotOfficial, match="not linked to its raw row"):
        report(batch, export=export)


def test_a_reattempt_without_a_verified_original_is_refused(batch):
    """C2: attempt-1-only input is refused; local batches never produce it and managed execution is disabled."""
    export = copy_export(batch, "orphan")
    rows = [json.loads(line) for line in (export / "raw/raw.jsonl").read_text().splitlines()]
    transcripts = [json.loads(line) for line in (export / "raw/transcripts.jsonl").read_text().splitlines()]
    rows[0] = {**rows[0], "attempt_index": 1}
    transcripts[0] = {**transcripts[0], "attempt_index": 1, "raw_row_sha256": sha256_text(canonical(rows[0]))}
    rewrite(export / "raw/raw.jsonl", rows)
    rewrite(export / "raw/transcripts.jsonl", transcripts)
    reseal(export)
    with pytest.raises(NotOfficial, match="re-attempt without its original attempt"):
        report(batch, export=export)


def test_an_incomplete_batch_is_never_official(batch, tmp_path):
    plan = load_plan({**PLAN, "task_ids": tasks()})
    official.execute_official(batch["plan"], DEV, batch_id="official-sim", store_root=tmp_path / "store",
                              git_commit="0" * 40, approvals_path=batch["approvals"], freeze=dev_freeze(), split="dev",
                              client_factory=lambda p: Stop(factory(p)), created_at="2026-12-19T00:00:00+00:00")
    export = snapshot_destination(tmp_path / "exports")
    export_batch(tmp_path / "store", plan, "official-sim", export)
    with pytest.raises(NotOfficial, match="incomplete"):
        report(batch, export=export)


class Stop:
    """Interrupts the batch after a few cells, as a spending refusal would."""
    calls = 0

    def __init__(self, inner):
        self.inner = inner

    def complete(self, messages, tools):
        Stop.calls += 1
        if Stop.calls > 5:
            from revenuescope.runner.spend import SpendLimitReached
            raise SpendLimitReached("Spending guard: synthetic; nothing was sent")
        return self.inner.complete(messages, tools)


def test_the_committed_registry_approves_nothing_yet():
    registry = json.loads((ROOT / "decisions/evaluation-approvals.json").read_text())
    assert registry["schema"] == "revenuescope-evaluation-approvals-1" and registry["approvals"] == []
