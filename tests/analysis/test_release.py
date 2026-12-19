"""ADR-0007 A9 (H4): restricted execution evidence never crosses into a public artifact.

Synthetic markers are planted where the independent audit found or suspected leaks: malformed tool-call arguments,
extra response fields, exception strings, gateway credit metadata, case identifiers and record-level diagnostics. The
public projections of the actual artifacts must contain none of them and must pass ``check_release``; restricted
artifacts may carry some of them and are never release artifacts."""

import json
import subprocess
import sys

import pytest

from revenuescope.analysis import inference as inf
from revenuescope.analysis.release import check_release, public_report, public_stage1, restricted_markers
from revenuescope.diagnostics.attribution import attribute_batch
from revenuescope.runner.matched import export_batch, load_plan, run_matched_batch, snapshot_destination
from revenuescope.runner.matched_grader_input import prepare_matched_grader_input
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.qualify import PUBLIC_ROOT, run
from revenuescope.runner.spend import SpendLedger
from tests.runner.test_matched import ANSWER, ROOT
from tests.runner.test_qualify import stage1_approvals, PLAN, Gateway

MARKER = "SYNTHETIC_RELEASE_MARKER_7Q"
DEV = ROOT / "datasets/v0.2"
TASK = "dev_corvane_001_t01"
PROFILE = {"profile_id": "sim-1", "model_id": "sim/model", "provider": "openai-compatible",
           "base_url": "https://sim.invalid/v1", "max_output_tokens": 32768, "temperature": 0,
           "context_window_tokens": 1048576, "cumulative_input_token_cap": 3500000, "cumulative_token_cap": 5500000,
           "request_timeout_seconds": 600, "run_timeout_seconds": 36000}


def scripted():
    """Per request: a malformed call whose arguments carry the marker, then a transport exception carrying it, then
    ordinary answers whose responses carry an extra marker field."""
    state = {"n": 0}

    def transport(body):
        state["n"] += 1
        if state["n"] == 1:
            return {"choices": [{"message": {"content": None, "tool_calls": [
                {"id": "x", "type": "function", "function": {"name": None, "arguments": MARKER}}]}}],
                "usage": {"prompt_tokens": 9, "completion_tokens": 3}, "extra_field": MARKER}
        if state["n"] == 2:
            raise ProviderError(f"adapter failure {MARKER}")
        tools = body.get("tools")
        if tools and not any(m["role"] == "tool" for m in body["messages"]):
            message = {"content": None, "tool_calls": [
                {"id": "s", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "Corvane"}'}}]}
        elif tools:
            message = {"content": None, "tool_calls": [
                {"id": "a", "type": "function", "function": {"name": "submit_answer", "arguments": json.dumps({"answer": ANSWER})}}]}
        else:
            message = {"content": json.dumps(ANSWER)}
        return {"choices": [{"message": message, "finish_reason": "stop"}], "extra_field": MARKER,
                "usage": {"prompt_tokens": 9, "completion_tokens": 3}}
    return transport


@pytest.fixture(scope="module")
def batch(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("release")
    plan = load_plan({"schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev", "task_ids": [TASK],
                      "conditions": ["A", "B", "C"], "repetitions": 2, "schedule_seed": 1, "purpose": "verification",
                      "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": 50, "max_submissions": 3},
                      "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [PROFILE]})
    transport = scripted()
    for _ in range(2):              # the second pass re-attempts the two infrastructure cells
        run_matched_batch(plan, DEV, batch_id="rel", store_root=tmp / "store", transport_factory=lambda p: transport,
                          git_commit="0" * 40)
    export = snapshot_destination(tmp / "exports")
    export_batch(tmp / "store", plan, "rel", export)
    audit = prepare_matched_grader_input(raw=export / "raw/raw.jsonl", manifest=export / "raw/manifest.json",
                                         output=tmp / "adapted")
    subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(tmp / "adapted/grader-input.jsonl"),
                    "--environment", str(DEV / "data/dev/dev_corvane_001"), "--output", str(tmp / "scores.jsonl")],
                   check=True, capture_output=True)
    scores = [json.loads(line) for line in (tmp / "scores.jsonl").read_text().splitlines()]
    diagnostics = attribute_batch(tmp / "adapted/grader-input.jsonl", tmp / "scores.jsonl", DEV)
    report = inf.report(scores, inf.task_meta(DEV), diagnostics, resamples=50,
                        manifest=json.loads((export / "raw/manifest.json").read_text()), input_audit=audit)
    return {"tmp": tmp, "export": export, "report": report}


def test_markers_stay_out_of_raw_rows_and_receipts(batch):
    raw = batch["export"] / "raw"
    assert MARKER not in (raw / "raw.jsonl").read_text()           # sanitized codes only
    assert MARKER not in (raw / "receipt.json").read_text()
    transcripts = (raw / "transcripts.jsonl").read_text()
    assert MARKER in transcripts                                    # restricted evidence: the malformed arguments
    assert "extra_field" not in transcripts                         # unknown response fields are never stored


def test_the_unprojected_report_is_not_releasable(batch, tmp_path):
    path = tmp_path / "report.json"
    path.write_text(json.dumps(batch["report"]))
    with pytest.raises(ValueError, match="Release refused"):
        check_release(path, markers=restricted_markers(DEV))


def test_the_public_projection_passes_the_release_check_on_the_actual_file(batch, tmp_path):
    public = public_report(batch["report"])
    path = tmp_path / "public.json"
    path.write_text(json.dumps(public, sort_keys=True))
    text = path.read_text()
    assert MARKER not in text and TASK not in text and "dev_corvane_001" not in text
    result = check_release(path, markers=(MARKER,) + restricted_markers(DEV))
    assert result["markers_checked"] > 100
    assert public["provenance"].startswith("The cores, objectives and hand answers") and "pending" in public["review_status"]
    assert public_report(public) == public                          # the projection is idempotent


def test_a_tampered_public_artifact_is_refused(batch, tmp_path):
    public = public_report(batch["report"])
    for name, tamper in (("extra-field", lambda p: {**p, "debug": "x"}),
                         ("identifier", lambda p: {**p, "label": f"{p['label']} {TASK}"}),
                         ("marker", lambda p: {**p, "protocol": MARKER})):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(tamper(public)))
        with pytest.raises(ValueError, match="Release refused"):
            check_release(path, markers=(MARKER,))


def test_stage1_public_projection_drops_credit_metadata_and_error_text(tmp_path):
    gateway = Gateway()

    def get(key, path):
        data = gateway.get(key, path)
        return {**data, "synthetic_unexpected_gateway_field": MARKER} if path == "/credits" else data
    report = run(PLAN, PUBLIC_ROOT, tmp_path / "stage",
                 ledger=SpendLedger(tmp_path / "ledger", limit_usd=10, authorization="stage1-test"),
                 key="sim-key", transport_factory=gateway.transport, get=get, git_commit="0" * 40, lookup_wait=0,
                 approvals_path=stage1_approvals(tmp_path))
    assert MARKER not in (tmp_path / "stage/stage1-report.json").read_text()
    path = tmp_path / "stage1-public.json"
    path.write_text(json.dumps(public_stage1(report)))
    check_release(path, markers=(MARKER,) + restricted_markers(PUBLIC_ROOT), kind="stage1")


# ---- A9 audit H4 reproductions (verify_release_package.py, the three OPEN results) ---------------------------------

def test_an_arbitrary_gateway_balance_string_never_reaches_the_public_stage1_file(tmp_path):
    """A9 audit H4: an arbitrary string in the gateway balance passed the public Stage 1 check unless its marker was
    already known. Credit values are now strictly decimal; anything else is dropped by the projection."""
    from revenuescope.runner.qualify import credits
    artifact = public_stage1({"credits_before": credits({"balance": MARKER, "private_extra": MARKER}),
                              "credits_after": {"total_used": "1.00", "balance": "12.5 USD"}, "models": []})
    path = tmp_path / "stage1.json"
    path.write_text(json.dumps(artifact))
    assert MARKER not in path.read_text() and artifact["credits_before"] == {}
    assert artifact["credits_after"] == {"total_used": "1.00"}
    check_release(path, kind="stage1")                       # passes with no marker list: nothing free-form remains
    path.write_text(json.dumps({**artifact, "credits_before": {"balance": MARKER}}))
    with pytest.raises(ValueError, match="outside the strict public projection"):
        check_release(path, kind="stage1")


def test_nested_free_text_is_dropped_and_an_unsupported_official_label_is_never_granted(tmp_path):
    """A9 audit H4: nested free text and the official label with an empty lineage passed the projection check."""
    projected = public_report({"label": "v0.2 evaluation results",
                               "cells": {"demo|A": {"exact_scope": {"mean": .5, "status": {"secret": MARKER}}}}})
    path = tmp_path / "report.json"
    path.write_text(json.dumps(projected))
    assert MARKER not in path.read_text() and projected["label"] == "not evaluation results"
    assert projected["lineage"] == {}
    check_release(path)
    claimed = {**projected, "label": "v0.2 evaluation results"}
    path.write_text(json.dumps(claimed))
    with pytest.raises(ValueError, match="strict public projection.*official label needs the matching release receipt"):
        check_release(path)
    forged = {**projected, "lineage": {k: "a" * 64 for k in ("plan_sha256", "manifest_sha256", "scores_sha256",
                                                              "grader_source_sha256", "runner_source_sha256",
                                                              "batch_runner_sha256")}}
    forged["label"] = public_report(forged, official=forged["lineage"])["label"]
    assert forged["label"] == "v0.2 evaluation results" and public_report(forged, official=forged["lineage"]) == forged
    path.write_text(json.dumps(forged))
    with pytest.raises(ValueError, match="^Release refused: the official label needs the matching release receipt[^;]*$"):
        check_release(path)                                  # a fixed point with well-formed hashes, but no receipt


def test_a_json_escaped_restricted_identifier_is_caught(tmp_path):
    """A9 audit H4: check-release accepted a known restricted identifier written with JSON escapes."""
    escaped = "heldout_synthetic_037_t02"
    path = tmp_path / "report.json"
    path.write_text(json.dumps(public_report({})).replace('"not evaluation results"',
                                                          '"heldout\\u005fsynthetic_037_t02"'))
    assert json.loads(path.read_text())["label"] == escaped
    with pytest.raises(ValueError, match="restricted markers.*identifier"):
        check_release(path, markers=(escaped,))
    path.write_text(json.dumps({**public_report({}), "cells": {"x\\u007c": {}}}).replace(
        '"x\\\\u007c"', '"dev_\\u0061tlas_001_t01|A"'))
    with pytest.raises(ValueError, match="identifier"):      # also in a decoded key
        check_release(path)
