"""ADR-0007 A9/A10: official evaluation results only from an approved plan, through the one authorized execution
path, with verified, complete artifacts and producer evidence, and trusted re-execution of the frozen grader.

The fixture runs the complete simulated grid (every public development task x A, B, C x 3 repetitions) with a priced
simulated profile through ``runner.execute`` under a temporary approval and ledger, exports it, and verifies it. The
adversarial cases reproduce the independent A8 and A9 audits (C1, C2); each must be refused."""

import json
import shutil

import pytest

from revenuescope.analysis import official
from revenuescope.analysis.official import NotOfficial, official_report
from revenuescope.runner.agent_loop import canonical, sha256_text
from revenuescope.runner.authority import NotAuthorized, authorize, grader_identity
from revenuescope.runner.execute import execute
from revenuescope.runner.matched import _run_batch, export_batch, load_plan, run_matched_batch, snapshot_destination
from revenuescope.runner.spend import SpendLedger, SpendLimitReached
from tests.runner.test_matched import ANSWER
from tests.support import DEV, SIM_PROFILE, approval, dev_freeze, dev_tasks, plan_file, registry, sha

PLAN = {"schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev", "task_ids": "all",
        "conditions": ["A", "B", "C"], "repetitions": 3, "schedule_seed": 20261219, "purpose": "evaluation",
        "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": 50, "max_submissions": 3},
        "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [SIM_PROFILE]}
AUTH = "evaluation-test"
STAND_IN = {"freeze": dev_freeze(), "split": "dev"}        # the public split stands in for the frozen held-out split


def endpoint(fail_after: int | None = None):
    """A scripted simulated model: A searches once and submits; B and C answer directly."""
    count = [0]

    def transport(body):
        count[0] += 1
        if fail_after is not None and count[0] > fail_after:
            raise SpendLimitReached("Spending guard: synthetic interruption; nothing was sent")
        messages = body["messages"]
        if body.get("tools") and not any(m["role"] == "tool" for m in messages):
            message = {"role": "assistant", "content": None, "tool_calls": [
                {"id": "s", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "Corvane"}'}}]}
        elif body.get("tools"):
            message = {"role": "assistant", "content": None, "tool_calls": [
                {"id": "a", "type": "function", "function": {"name": "submit_answer",
                                                             "arguments": json.dumps({"answer": ANSWER})}}]}
        else:
            message = {"role": "assistant", "content": json.dumps(ANSWER)}
        return {"id": f"gen-{count[0]}", "choices": [{"message": message, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 10}}
    return transport


def run(tmp, plan_path, approvals, ledger, name="official-sim", transport=None):
    store = tmp / f"store-{name}"
    execute(plan_path, DEV, batch_id=name, store_root=store, ledger=ledger, transport_factory=lambda p: transport or endpoint(),
            git_commit="0" * 40, approvals_path=approvals, created_at="2026-12-19T00:00:00+00:00", **STAND_IN)
    export = snapshot_destination(tmp / f"exports-{name}")
    export_batch(store, load_plan({**PLAN, "task_ids": dev_tasks()}), name, export)
    return export


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("official")
    plan_path = plan_file(tmp / "plan.json", PLAN)
    approvals = registry(tmp / "approvals.json", approval(plan_path, stage="evaluation", authorization=AUTH))
    ledger = SpendLedger(tmp / "ledger.jsonl", limit_usd=10.0, authorization=AUTH)
    export = run(tmp, plan_path, approvals, ledger)
    return {"tmp": tmp, "plan": plan_path, "export": export, "approvals": approvals, "ledger": tmp / "ledger.jsonl"}


def report(b, export=None, plan=None, approvals=None, **kw):
    return official_report(export or b["export"], DEV, plan or b["plan"], ledger_path=b["ledger"],
                           approvals_path=approvals or b["approvals"], **STAND_IN, **kw)


def copy_export(b, name):
    target = b["tmp"] / name
    shutil.copytree(b["export"], target)
    return target


def rows(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def rewrite(path, items):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in items))


def reseal(export):
    """Refresh the receipt's checksums after a deliberate edit, so a check deeper than the receipt must refuse it."""
    receipt = json.loads((export / "raw/receipt.json").read_text())
    receipt["sha256"] = {n: sha(export / "raw" / n) for n in receipt["sha256"]}
    (export / "raw/receipt.json").write_text(json.dumps(receipt))


def test_a_complete_authorized_verified_grid_is_official_and_carries_its_lineage(batch):
    rep, lineage = report(batch)
    cells = len(dev_tasks()) * 3 * 3
    assert rep["label"] == "v0.2 evaluation results" and rep["reconciliation"]["final"]
    assert rep["reconciliation"]["planned_cells"] == cells == len(lineage["cells"])
    assert rep["resamples"] == 2000 and rep["seed"] == 0 and rep["official"]["grader_source_sha256"] == grader_identity()
    assert rep["retrieval_efficiency"]["sim/priced"]["runs"] == len(dev_tasks()) * 3


# ---- C1: approval binding, at execution and at reporting --------------------------------------------------------

def test_an_unapproved_plan_or_a_borrowed_approval_cannot_execute(batch, tmp_path):
    """A9 audit C1: the lower-level runner sent a request for a different one-cell plan under the full plan's approval."""
    sent = []

    def spy(body):
        sent.append(1)
        return endpoint()(body)
    other = plan_file(tmp_path / "other.json", {**PLAN, "task_ids": dev_tasks()[:1], "conditions": ["B"],
                                                "repetitions": 1})
    ledger = SpendLedger(tmp_path / "l.jsonl", limit_usd=10.0, authorization=AUTH)
    with pytest.raises(NotAuthorized, match="no \\(or more than one\\) approval"):
        execute(other, DEV, batch_id="borrow", store_root=tmp_path / "s1", ledger=ledger, transport_factory=lambda p: spy,
                git_commit="0" * 40, approvals_path=batch["approvals"], **STAND_IN)
    approved = authorize(batch["plan"], DEV, ledger=ledger, approvals_path=batch["approvals"], **STAND_IN)
    different = load_plan({**PLAN, "task_ids": dev_tasks()[:1], "conditions": ["B"], "repetitions": 1})
    with pytest.raises(ValueError, match="only through revenuescope.runner.execute"):
        _run_batch(different, DEV, batch_id="borrow", store_root=tmp_path / "s2", git_commit="0" * 40, ledger=ledger,
                   transport_factory=lambda p: spy, authorization=approved)           # an approval for another plan
    with pytest.raises(ValueError, match="only through revenuescope.runner.execute"):
        run_matched_batch(different, DEV, batch_id="borrow", store_root=tmp_path / "s3", git_commit="0" * 40,
                          transport_factory=lambda p: spy)
    assert sent == []


@pytest.mark.parametrize("changes, authorization, message", [
    ({"analysis": {"resamples": 1, "seed": 99}}, AUTH, "analysis settings"),
    ({"grader_source_sha256": "0" * 64}, AUTH, "grader source differs"),
    ({"tool_call_policy": "retired-policy"}, AUTH, "another tool-call policy"),
    ({"runner_source_sha256": "0" * 64}, AUTH, "approved runner differs"),
    ({"batch_runner_sha256": "0" * 64}, AUTH, "approved runner differs"),
    ({}, "different-reference", "spending authorization"),
    ({"limit_usd": 1.0}, AUTH, "exceeds the approved cap"),
])
def test_a_mismatched_approval_or_ledger_refuses_before_any_request(batch, tmp_path, changes, authorization, message):
    """A9 audit: execution sent with a wrong spending authorization, a stale grader and policy, unregistered statistics."""
    sent = []
    approvals = registry(tmp_path / "a.json", approval(batch["plan"], stage="evaluation", authorization=AUTH, **changes))
    ledger = SpendLedger(tmp_path / "l.jsonl", limit_usd=10.0, authorization=authorization)
    with pytest.raises(NotAuthorized, match=message):
        execute(batch["plan"], DEV, batch_id="x", store_root=tmp_path / "s", ledger=ledger,
                transport_factory=lambda p: lambda body: sent.append(1), git_commit="0" * 40, approvals_path=approvals,
                **STAND_IN)
    assert sent == [] and not (tmp_path / "s").exists()


@pytest.mark.parametrize("changes, message", [
    ({"task_ids": ["dev_corvane_001_t01"]}, "abridged grid"),
    ({"repetitions": 1}, "registered 3"),
    ({"conditions": ["B"]}, "registered"),
    ({"purpose": "calibration"}, "not a evaluation plan"),
])
def test_an_approved_but_unregistered_design_is_refused(batch, tmp_path, changes, message):
    plan = plan_file(tmp_path / "plan.json", {**PLAN, **changes})
    approvals = registry(tmp_path / "a.json", approval(plan, stage="evaluation", authorization=AUTH))
    with pytest.raises(NotOfficial, match=message):
        report(batch, plan=plan, approvals=approvals)


def test_a_substituted_profile_or_altered_manifest_is_refused(batch):
    export = copy_export(batch, "substituted")
    manifest = json.loads((export / "raw/manifest.json").read_text())
    manifest["profiles"]["sim/priced"]["sha256"] = "f" * 64
    (export / "raw/manifest.json").write_text(json.dumps(manifest))
    reseal(export)
    with pytest.raises(NotOfficial, match="manifest differs from the one the approved plan generates"):
        report(batch, export=export)


# ---- C2: complete receipts, recorded content, classifications, producer evidence --------------------------------

def test_altered_scores_are_refused_by_trusted_re_execution(batch, tmp_path):
    verified = official.verify_official(batch["export"], DEV, batch["plan"], ledger_path=batch["ledger"],
                                        approvals_path=batch["approvals"], **STAND_IN)
    scores = tmp_path / "scores.jsonl"
    scores.write_bytes(verified["score_bytes"])
    report(batch, scores_path=scores)
    items = rows(scores)
    items[0] = {**items[0], "exact_scope": not items[0]["exact_scope"]}
    rewrite(scores, items)
    with pytest.raises(NotOfficial, match="altered scores"):
        report(batch, scores_path=scores)


def test_an_incomplete_receipt_is_refused(batch):
    """A9 audit C2: a receipt with no checksum map and an explicit pending state was accepted."""
    export = copy_export(batch, "receipt")
    receipt = json.loads((export / "raw/receipt.json").read_text())
    receipt.pop("sha256")
    receipt.update(batch_complete=False, pending_cells=["synthetic outstanding"])
    (export / "raw/receipt.json").write_text(json.dumps(receipt))
    with pytest.raises(NotOfficial, match="checksum of every exported file.*pending or missing cells"):
        report(batch, export=export)


def mutate_transcript(batch, name, change, *, where=lambda t: True):
    export = copy_export(batch, name)
    items = rows(export / "raw/transcripts.jsonl")
    index = next(i for i, t in enumerate(items) if where(t))
    items[index] = change(items[index])
    rewrite(export / "raw/transcripts.jsonl", items)
    reseal(export)
    return export


@pytest.mark.parametrize("name, change, message", [
    ("pre-a8", lambda t: {**t, "schema": "revenuescope-transcript-1"}, "transcript schema"),
    ("embedded-profile", lambda t: {**t, "inference_profile": {**t["inference_profile"], "model_id": "substitute/x"}},
     "embedded inference profile"),
    ("status", lambda t: {**t, "status": "timeout"}, "transcript status 'timeout' differs from the raw row"),
    ("runner", lambda t: {**t, "runner_source_sha256": "0" * 64}, "runner identity"),
    # A9 audit C2: an unrelated prompt body behind the unchanged prompt hash
    ("prompt-body", lambda t: {**t, "messages": [{"role": "user", "content": "unrelated public prompt"}] + t["messages"][1:]},
     "recorded prompt is not the prompt behind the prompt hash"),
])
def test_altered_transcript_content_is_refused(batch, name, change, message):
    with pytest.raises(NotOfficial, match=message):
        report(batch, export=mutate_transcript(batch, name, change))


def test_any_edit_after_production_breaks_the_producer_evidence(batch):
    """Even an edit that passes every content check (here: one transcript turn's timing) no longer matches the
    hashes recorded in the ledger when the attempt was committed."""
    export = mutate_transcript(batch, "timing", lambda t: {**t, "turns": [{**t["turns"][0], "elapsed_ms": 99999}]
                                                                          + t["turns"][1:]})
    with pytest.raises(NotOfficial, match="producer records in the ledger"):
        report(batch, export=export)


def test_an_altered_raw_row_or_a_stale_receipt_is_refused(batch):
    export = copy_export(batch, "raw-edit")
    items = rows(export / "raw/raw.jsonl")
    items[0] = {**items[0], "status": "timeout", "submission_raw": None, "submission_parsed": None}
    rewrite(export / "raw/raw.jsonl", items)
    with pytest.raises(NotOfficial, match="does not match its receipt hash"):
        report(batch, export=export)
    reseal(export)
    with pytest.raises(NotOfficial, match="not linked to its raw row"):
        report(batch, export=export)


def test_a_reattempt_without_a_verified_original_is_refused(batch):
    export = copy_export(batch, "orphan")
    raw, transcripts = rows(export / "raw/raw.jsonl"), rows(export / "raw/transcripts.jsonl")
    raw[0] = {**raw[0], "attempt_index": 1}
    transcripts[0] = {**transcripts[0], "attempt_index": 1, "raw_row_sha256": sha256_text(canonical(raw[0]))}
    rewrite(export / "raw/raw.jsonl", raw)
    rewrite(export / "raw/transcripts.jsonl", transcripts)
    reseal(export)
    with pytest.raises(NotOfficial, match="re-attempt without its original attempt"):
        report(batch, export=export)


def test_an_edited_classification_cannot_change_the_ambiguity_result(tmp_path):
    """A9 audit C2: changing a malformed attempt's classification to model_generated reduced ambiguous first attempts
    from one to zero. The classification must follow from the evidence and the frozen policy."""
    plan_path = plan_file(tmp_path / "plan.json", PLAN)
    approvals = registry(tmp_path / "a.json", approval(plan_path, stage="evaluation", authorization=AUTH))
    ledger = SpendLedger(tmp_path / "ledger.jsonl", limit_usd=10.0, authorization=AUTH)
    first = [True]
    base = endpoint()

    def malformed_once(body):
        if first[0] and body.get("tools"):
            first[0] = False
            return {"id": "bad", "choices": [{"message": {"content": None, "tool_calls": [
                {"id": "x", "type": "function", "function": {"name": None, "arguments": "{}"}}]}}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 10}}
        return base(body)
    store = tmp_path / "store"
    for _ in range(2):          # the second pass runs the single re-attempt
        execute(plan_path, DEV, batch_id="amb", store_root=store, ledger=ledger, transport_factory=lambda p: malformed_once,
                git_commit="0" * 40, approvals_path=approvals, **STAND_IN)
    export = snapshot_destination(tmp_path / "exports")
    export_batch(store, load_plan({**PLAN, "task_ids": dev_tasks()}), "amb", export)
    b = {"tmp": tmp_path, "plan": plan_path, "export": export, "approvals": approvals, "ledger": tmp_path / "ledger.jsonl"}
    rep, _ = report(b)
    assert rep["ambiguous_tool_calls"]["ambiguous_first_attempts"] == 1
    edited = mutate_transcript(b, "classified", lambda t: {**t, "failure": {**t["failure"],
                                                                             "classification": "model_generated"}},
                               where=lambda t: (t.get("failure") or {}).get("kind") == "malformed_tool_call")
    with pytest.raises(NotOfficial, match="classification does not follow from the frozen policy"):
        report(b, export=edited)


def test_an_incomplete_batch_is_never_official(batch, tmp_path):
    ledger = SpendLedger(tmp_path / "ledger.jsonl", limit_usd=10.0, authorization=AUTH)
    export = run(tmp_path, batch["plan"], batch["approvals"], ledger, name="partial", transport=endpoint(fail_after=5))
    b = {**batch, "ledger": tmp_path / "ledger.jsonl"}
    with pytest.raises(NotOfficial, match="pending or missing cells"):
        report(b, export=export)


def test_the_committed_registry_approves_nothing_yet():
    registry_data = json.loads((DEV.parents[1] / "decisions/evaluation-approvals.json").read_text())
    assert registry_data["approvals"] == []


def test_publish_writes_the_only_releasable_official_projection(batch, tmp_path):
    """H4/C1: the official label in a public file comes only from analysis.official.publish, with its release
    receipt; the same file without (or with another) receipt is refused."""
    from revenuescope.analysis.release import check_release, restricted_markers
    out = tmp_path / "published"
    official.publish(batch["export"], DEV, batch["plan"], out, ledger_path=batch["ledger"],
                     approvals_path=batch["approvals"], **STAND_IN)
    public = json.loads((out / "public.json").read_text())
    assert public["label"] == "v0.2 evaluation results" and public["lineage"]["ledger_id"]
    check_release(out / "public.json", markers=restricted_markers(DEV), receipt_path=out / "release-receipt.json")
    with pytest.raises(ValueError, match="matching release receipt"):
        check_release(out / "public.json")
    receipt = json.loads((out / "release-receipt.json").read_text())
    (tmp_path / "other-receipt.json").write_text(json.dumps({**receipt, "public_sha256": "0" * 64}))
    with pytest.raises(ValueError, match="matching release receipt"):
        check_release(out / "public.json", receipt_path=tmp_path / "other-receipt.json")
    with pytest.raises(FileExistsError):
        official.publish(batch["export"], DEV, batch["plan"], out, ledger_path=batch["ledger"],
                         approvals_path=batch["approvals"], **STAND_IN)


def test_confidential_calibration_is_gated_like_evaluation(batch, tmp_path):
    """A9 audit C1: "Enforce the equivalent gate for confidential calibration." A calibration plan runs only under a
    calibration approval for the presented ledger; an evaluation approval, a missing approval or the unauthorized
    runner never sends."""
    sent = []
    spy = lambda p: lambda body: sent.append(1)
    plan = plan_file(tmp_path / "calibration.json", {**PLAN, "purpose": "calibration"})
    ledger = SpendLedger(tmp_path / "l.jsonl", limit_usd=10.0, authorization=AUTH)
    with pytest.raises(ValueError, match="only through revenuescope.runner.execute"):
        run_matched_batch(load_plan({**PLAN, "purpose": "calibration", "task_ids": dev_tasks()}), DEV,
                          batch_id="c0", store_root=tmp_path / "s0", git_commit="0" * 40, transport_factory=spy)
    wrong_stage = registry(tmp_path / "w.json", approval(plan, stage="evaluation", authorization=AUTH))
    with pytest.raises(NotAuthorized):
        execute(plan, DEV, batch_id="c1", store_root=tmp_path / "s1", ledger=ledger, transport_factory=spy,
                git_commit="0" * 40, approvals_path=wrong_stage, **STAND_IN)
    approved = registry(tmp_path / "a.json", approval(plan, stage="calibration", authorization=AUTH))
    with pytest.raises(NotAuthorized, match="spending authorization"):
        execute(plan, DEV, batch_id="c2", store_root=tmp_path / "s2", transport_factory=spy, git_commit="0" * 40,
                ledger=SpendLedger(tmp_path / "other.jsonl", limit_usd=10.0, authorization="unrelated"),
                approvals_path=approved, **STAND_IN)
    assert sent == []
    assert authorize(plan, DEV, ledger=ledger, approvals_path=approved, **STAND_IN).stage == "calibration"
