"""ADR-0007 A9/A10 (C3, H2): every paid batch runs through the one authorized path, bound to one durable ledger;
resumes keep the history; one execution at a time; claimed attempts and partial writes halt for audited manual
reconciliation; discrepancies halt atomically; Stage 1 persists its schedule before its preflight.

The cases reproduce the independent A8 and A9 audits (runtime, edge and spending scripts) with simulated providers."""

import json
import threading
from unittest.mock import patch

import pytest

from revenuescope.runner import matched
from revenuescope.runner.authority import NotAuthorized
from revenuescope.runner.execute import execute
from revenuescope.runner.matched import (
    ExecutionBusy, UncertainState, cell_states, export_batch, load_plan, run_matched_batch, snapshot_destination,
)
from revenuescope.runner.matched_agent import run_cell
from revenuescope.runner.matched_bundle import build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.qualify import PUBLIC_ROOT, run
from revenuescope.runner.recovery import resolve
from revenuescope.runner.spend import GuardedTransport, SpendDiscrepancy, SpendLedger
from tests.runner.test_a8_runtime import MALFORMED, SEARCH, SUBMIT
from tests.runner.test_matched import ROOT, plan_data
from tests.runner.test_qualify import PLAN, Gateway, stage1_approvals
from tests.support import DEV, approval, plan_file, registry, v02_plan

AUTH = "stage1-spending-test"
ANSWER = {"included_record_ids": [], "total_usd_cents": 0, "evidence_record_ids": [], "task_relevant_relationships": []}


def billed(messages, cost=0.01):
    """A scripted endpoint that reports a charge on every response. Its usage (1,000 prompt tokens at $10 per million)
    prices to exactly $0.01, so the default charge agrees with the profile's prices."""
    sequence = iter(messages)
    sent = []

    def transport(body):
        sent.append(len(body["messages"]))
        return {"id": f"g{len(sent)}", "choices": [{"message": next(sequence), "finish_reason": "tool_calls"}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 0, "cost": cost}}
    transport.sent = sent
    return transport


def setup(tmp_path, *, limit=0.09, conditions=("A",), repetitions=1, name="plan.json"):
    plan_path = plan_file(tmp_path / name, v02_plan(conditions=list(conditions), repetitions=repetitions))
    approvals = registry(tmp_path / f"approvals-{name}", approval(plan_path, stage="stage1", authorization=AUTH,
                                                                   limit_usd=10.0))
    ledger = SpendLedger(tmp_path / f"ledger-{name}.jsonl", limit_usd=limit, authorization=AUTH)
    return plan_path, approvals, ledger


def reservations(tmp_path, transport_messages, conditions=("A",)):
    """The worst-case reservations of the first requests, measured on a throwaway ledger with room to spare."""
    plan_path, approvals, ledger = setup(tmp_path, limit=10.0, conditions=conditions, name="dry.json")
    go(plan_path, approvals, ledger, billed(transport_messages), tmp_path / "dry-store")
    return [e["usd"] for e in map(json.loads, ledger.path.read_text().splitlines()) if e["event"] == "reserve"]


def go(plan_path, approvals, ledger, transport, store, batch="b"):
    return execute(plan_path, DEV, batch_id=batch, store_root=store, ledger=ledger, transport_factory=lambda p: transport,
                   git_commit="0" * 40, approvals_path=approvals)


def test_a_paid_profile_can_never_run_outside_the_authorized_path(tmp_path):
    plan = load_plan(v02_plan())
    with pytest.raises(ValueError, match="only through revenuescope.runner.execute"):
        run_matched_batch(plan, DEV, batch_id="p", store_root=tmp_path / "s", git_commit="0" * 40,
                          transport_factory=lambda p: billed([SEARCH]))
    plan_path, approvals, _ = setup(tmp_path)
    with pytest.raises(NotAuthorized, match="spending authorization"):
        go(plan_path, approvals, SpendLedger(tmp_path / "other.jsonl", limit_usd=1.0), billed([SEARCH]), tmp_path / "s2")


def test_a_resume_cannot_switch_to_a_fresh_ledger_and_keeps_the_original_history(tmp_path):
    """A8 audit C3: an A interruption kept $0.01 on ledger a; the same manifest then ran on a fresh ledger b."""
    r0, r1 = reservations(tmp_path, [SEARCH, SUBMIT])[:2]
    plan_path, approvals, first = setup(tmp_path, limit=round(0.01 + (r0 + r1) / 2, 6))   # turn 1 fits, turn 2 does not
    endpoint = billed([SEARCH, SEARCH, SUBMIT])
    summary = go(plan_path, approvals, first, endpoint, tmp_path / "s")
    interruption = summary["interrupted"]
    assert interruption and len(endpoint.sent) == 1 and interruption["spend_before_interruption_usd"] == pytest.approx(0.01)
    fresh = SpendLedger(tmp_path / "b.jsonl", limit_usd=1.0, authorization=AUTH)
    with pytest.raises(ValueError, match="bound to spending ledger"):
        go(plan_path, approvals, fresh, endpoint, tmp_path / "s")
    first.raise_limit(1.0, None, approval="alp 2026-12-19: resume")
    done = go(plan_path, approvals, first, endpoint, tmp_path / "s")
    assert done["statuses"] == {"completed": 1}
    assert first.state()["committed_usd"] == pytest.approx(0.03)
    assert first.spent_by(run_id=interruption["run_id"], attempt_index=0) == pytest.approx(0.03)


def test_a_billing_discrepancy_halts_the_batch_until_an_audited_resolution(tmp_path):
    plan_path, approvals, ledger = setup(tmp_path, limit=5.0)
    summary = go(plan_path, approvals, ledger, billed([SEARCH, SUBMIT], cost=1.0), tmp_path / "s")
    assert summary["interrupted"]["reason"] == "spending_discrepancy" and ledger.state()["halted"]
    from revenuescope.runner.spend import LedgerHalted
    with pytest.raises(LedgerHalted, match="halted"):
        go(plan_path, approvals, ledger, billed([SEARCH, SUBMIT]), tmp_path / "s")
    ledger.resolve_discrepancy(reviewer="alp", note="synthetic: provider confirmed the price")
    assert go(plan_path, approvals, ledger, billed([SEARCH, SUBMIT]), tmp_path / "s")["statuses"] == {"completed": 1}


def test_a_discrepancy_and_its_charge_are_one_atomic_ledger_event(tmp_path):
    """A9 audit C3: settlement and halt were two locked appends; a second reservation and send fit between them."""
    plan_path, approvals, ledger = setup(tmp_path, limit=5.0)
    profile = load_plan(v02_plan()).profiles[0]
    with pytest.raises(SpendDiscrepancy):
        GuardedTransport(lambda b: {"usage": {"cost": 0.9}}, ledger, profile)(
            {"model": profile.model_id, "messages": [], "max_tokens": 16})
    events = [json.loads(line) for line in ledger.path.read_text().splitlines()]
    settles = [e for e in events if e["event"] == "settle"]
    assert len(settles) == 1 and settles[0]["discrepancy"]["reason"] == "charge_exceeds_reservation"
    assert not any(e["event"] == "discrepancy" for e in events)            # no separate, later halt event
    with pytest.raises(SpendDiscrepancy, match="halted"):
        GuardedTransport(lambda b: {"usage": {"cost": 0.0}}, ledger, profile)(
            {"model": profile.model_id, "messages": [], "max_tokens": 16})


def test_an_interrupted_reattempt_is_pending_not_complete(tmp_path):
    """A8 audit H2: an interruption at attempt 1 left batch_complete=true with no missing cells."""
    plan_path, approvals, ledger = setup(tmp_path, limit=10.0, conditions=("B",))
    go(plan_path, approvals, ledger, billed([MALFORMED]), tmp_path / "s")
    ledger.raise_limit(10.0, {"sim/priced": ledger.state()["committed_usd"] + 1e-6}, approval="test: tight share")
    summary = go(plan_path, approvals, ledger, billed([SEARCH]), tmp_path / "s")
    assert summary["interrupted"]["attempt_index"] == 1
    plan = load_plan(v02_plan(conditions=["B"]))
    assert set(cell_states(tmp_path / "s", plan, "b").values()) == {"interrupted_pending"}
    receipt = export_batch(tmp_path / "s", plan, "b", snapshot_destination(tmp_path / "exports"))
    assert not receipt["batch_complete"] and receipt["cell_states"] == {"interrupted_pending": 1}


def test_two_executions_never_run_at_once(tmp_path):
    """A9 audit H2: two simultaneous resumes both sent and billed attempt 0 of one cell."""
    plan_path, approvals, ledger = setup(tmp_path, limit=5.0, conditions=("B",))
    entered, release = threading.Event(), threading.Event()
    sent = []

    def slow(body):
        sent.append(1)
        entered.set()
        assert release.wait(10)
        return {"id": "g", "choices": [{"message": {"content": json.dumps(ANSWER)}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 1000, "completion_tokens": 0}}
    worker = threading.Thread(target=lambda: go(plan_path, approvals, ledger, slow, tmp_path / "s"))
    worker.start()
    assert entered.wait(10)
    with pytest.raises(ExecutionBusy):
        go(plan_path, approvals, ledger, slow, tmp_path / "s")
    release.set()
    worker.join(10)
    assert sent == [1] and ledger.state()["requests"] == 1


def test_a_crash_between_transcript_and_row_halts_until_reconciled(tmp_path):
    """A9 audit H2: after a crash between the raw row and the transcript, resume reported the row complete and export
    failed. Now the transcript is written first, the row commits, and an open claim halts for reconciliation."""
    plan_path, approvals, ledger = setup(tmp_path, limit=5.0, conditions=("B",))
    answer = lambda body: {"id": "g", "choices": [{"message": {"content": json.dumps(ANSWER)}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 1000, "completion_tokens": 0}}
    with patch.object(matched.AttemptStore, "write", side_effect=OSError("synthetic process loss before the commit")):
        with pytest.raises(OSError, match="synthetic process loss"):
            go(plan_path, approvals, ledger, answer, tmp_path / "s")
    with pytest.raises(UncertainState, match="claimed, but neither committed nor interrupted"):
        go(plan_path, approvals, ledger, answer, tmp_path / "s")
    plan = load_plan(v02_plan(conditions=["B"]))
    with pytest.raises(UncertainState):
        export_batch(tmp_path / "s", plan, "b", snapshot_destination(tmp_path / "exports"))
    assert set(cell_states(tmp_path / "s", plan, "b").values()) == {"uncertain_claimed"}
    run_id = matched.schedule(plan, "b")[0].run_id
    resolve(tmp_path / "s", ledger, batch_id="b", run_id=run_id, attempt=0, decision="discard", reviewer="alp",
            note="synthetic: one request booked in the ledger, no artifact kept")
    done = go(plan_path, approvals, ledger, answer, tmp_path / "s")
    assert done["statuses"] == {"completed": 1} and ledger.state()["requests"] == 2      # both requests stay booked
    assert any(e["event"] == "resolution" for e in map(json.loads, ledger.path.read_text().splitlines()))


def test_a_crash_after_the_commit_but_before_the_producer_record_halts(tmp_path):
    plan_path, approvals, ledger = setup(tmp_path, limit=5.0, conditions=("B",))
    answer = lambda body: {"id": "g", "choices": [{"message": {"content": json.dumps(ANSWER)}, "finish_reason": "stop"}],
                           "usage": {"prompt_tokens": 1000, "completion_tokens": 0}}
    with patch.object(SpendLedger, "record_attempt", side_effect=OSError("synthetic loss before the producer record")):
        with pytest.raises(OSError):
            go(plan_path, approvals, ledger, answer, tmp_path / "s")
    with pytest.raises(UncertainState, match="no matching producer record"):
        go(plan_path, approvals, ledger, answer, tmp_path / "s")
    plan = load_plan(v02_plan(conditions=["B"]))
    resolve(tmp_path / "s", ledger, batch_id="b", run_id=matched.schedule(plan, "b")[0].run_id, attempt=0,
            decision="record", reviewer="alp", note="synthetic: artifacts intact")
    assert go(plan_path, approvals, ledger, answer, tmp_path / "s")["executed_attempts"] == 0


def test_stage1_persists_its_schedule_before_a_refused_preflight(tmp_path):
    """A9 audit H2: a refusal before the Stage 1 preflight left no authoritative manifest or cell states."""
    gateway = Gateway()
    ledger = SpendLedger(tmp_path / "ledger.jsonl", limit_usd=0.0001, authorization="stage1-test")
    report = run(PLAN, PUBLIC_ROOT, tmp_path / "out", ledger=ledger, key="sim-key", transport_factory=gateway.transport,
                 get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    assert gateway.requests == []
    first = report["models"][0]
    assert first["skipped"].startswith("preflight failed") and first["cell_states"] == {"not_started": 3}
    assert len(list((tmp_path / "out").glob("p4-stage1-*/store/manifest.json"))) >= 1


def test_stage1_resumes_into_a_new_snapshot_without_resending_its_preflight(tmp_path):
    """A8 audit H2: a resumed Stage 1 completed outstanding cells, then failed on an existing immutable export."""
    gateway = Gateway()
    ledger_path = tmp_path / "ledger.jsonl"
    scopes = {"anthropic/claude-sonnet-5.5": 0.4}
    approvals = stage1_approvals(tmp_path, scope_limits={"anthropic/claude-sonnet-5.5": 5.5})
    first = run(PLAN, PUBLIC_ROOT, tmp_path / "out", ledger=SpendLedger(ledger_path, limit_usd=10, scope_limits=scopes,
                                                                         authorization="stage1-test"),
                key="sim-key", transport_factory=gateway.transport, get=gateway.get, git_commit="0" * 40, lookup_wait=0,
                approvals_path=approvals)
    sonnet = first["models"][-1]
    assert not sonnet["criteria"]["qualified"] and sonnet["export"] == "snapshot-001"
    preflights = sum(1 for m, body in gateway.requests if m == "anthropic/claude-sonnet-5.5" and not body.get("tools")
                     and len(body["messages"][0]["content"]) < 50)
    resumed = SpendLedger(ledger_path, limit_usd=10, scope_limits=scopes)
    resumed.raise_limit(10, {"anthropic/claude-sonnet-5.5": 5.5}, approval="alp: Stage 1 share")
    second = run(PLAN, PUBLIC_ROOT, tmp_path / "out", ledger=SpendLedger(ledger_path, limit_usd=10,
                                                                         scope_limits={"anthropic/claude-sonnet-5.5": 5.5}),
                 key="sim-key", transport_factory=gateway.transport, get=gateway.get, git_commit="0" * 40, lookup_wait=0,
                 approvals_path=approvals)
    sonnet = second["models"][-1]
    assert sonnet["criteria"]["qualified"] and sonnet["export"] == "snapshot-002"
    assert sum(1 for m, body in gateway.requests if m == "anthropic/claude-sonnet-5.5" and not body.get("tools")
               and len(body["messages"][0]["content"]) < 50) == preflights


def test_stage1_keeps_only_allowlisted_credit_fields():
    """Audit H4: an arbitrary gateway credits field reached the Stage 1 report."""
    from revenuescope.runner.qualify import credits
    assert credits({"balance": "1.00", "total_used": "0.10", "synthetic_unexpected_gateway_field": "MARKER"}) == \
        {"balance": "1.00", "total_used": "0.10"}
    assert credits({"balance": "SYNTHETIC_MARKER", "total_used": 0.5}) == {"total_used": 0.5}     # A9 audit H4


def test_managed_execution_against_a_real_provider_is_refused_before_any_request(tmp_path):
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["B"], repetitions=1))
    commit = __import__("subprocess").check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    bundle = tmp_path / "bundle"
    build_matched_bundle(plan, ROOT, bundle, batch_id="m", dataset_commit=commit, secret_name="sim-secret")
    cell = json.loads(next(bundle.glob("datasets/*/*/environment/cell.json")).read_text())
    real = {**cell, "profile": {**cell["profile"], "base_url": "https://api.example.com/v1"}}
    from revenuescope.runner.inference import InferenceProfile
    real["profile_sha256"] = InferenceProfile.from_dict(real["profile"]).sha256
    with pytest.raises(ValueError, match="disabled"):
        run_cell(real, model=real["model_id"], api_key="unused", output=tmp_path / "out")
    sent = []
    with pytest.raises(ValueError, match="disabled"):          # A9 audit C3: also with an injected transport
        run_cell(real, model=real["model_id"], api_key=None, output=tmp_path / "out2",
                 transport=lambda body: sent.append(1))
    assert not (tmp_path / "out").exists() and not (tmp_path / "out2").exists() and sent == []
    real_plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["B"], repetitions=1,
                                    profiles=[dict(plan_data()["profiles"][0], base_url="https://api.example.com/v1")]))
    with pytest.raises(ValueError, match="disabled"):          # and no bundle is built for a real provider
        build_matched_bundle(real_plan, ROOT, tmp_path / "bundle2", batch_id="m2", dataset_commit=commit,
                             secret_name="sim-secret")


def test_a_partial_managed_artifact_is_listed_as_lost_not_a_crash(tmp_path):
    """Audit H2: a raw row without its transcript crashed the collector. It is now a lost artifact (infrastructure)."""
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["B"], repetitions=2))
    commit = __import__("subprocess").check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    bundle = tmp_path / "bundle"
    manifest = build_matched_bundle(plan, ROOT, bundle, batch_id="m", dataset_commit=commit, secret_name="sim-secret")
    reply = {"choices": [{"message": {"content": "not json"}, "finish_reason": "stop"}],
             "usage": {"prompt_tokens": 5, "completion_tokens": 2}}
    specs = list(manifest["cells"].items())
    for run_id, spec in specs:
        cell = json.loads((bundle / "datasets" / spec["dataset"] / spec["cell"] / "environment/cell.json").read_text())
        run_cell(cell, model=cell["model_id"], api_key=None, output=tmp_path / "download" / spec["cell"] / "scope",
                 transport=lambda body: reply)
    lost_id, lost = specs[0]
    (tmp_path / "download" / lost["cell"] / "scope" / "transcript.json").unlink()
    receipt = collect_matched(manifest=bundle / "manifest.json", downloaded=tmp_path / "download", root=ROOT,
                              destination=tmp_path / "collected")
    assert receipt["collected_cells"] == 1 and not receipt["batch_complete"]
    assert receipt["missing_cells"] == [lost_id]
    assert receipt["incomplete_cells"] == [{"run_id": lost_id, "absent": ["transcript.json"]}]


@pytest.mark.parametrize("change, message", [
    (lambda t: {**t, "schema": "revenuescope-transcript-1", "tool_call_policy": "pre-a8"}, "transcript schema"),
    (lambda t: {**t, "inference_profile": {**t["inference_profile"], "model_id": "substitute/model"}},
     "embedded inference profile"),
    (lambda t: {**t, "attempt_index": 1, "status": "completed"}, "differs from the raw row"),
])
def test_the_collector_refuses_a_transcript_that_is_not_the_attempt(tmp_path, change, message):
    """Audit C2: the collector accepted a pre-A8 transcript with a substituted embedded profile and an inconsistent
    attempt and status, because it compared only the copied profile hash."""
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["B"], repetitions=1))
    commit = __import__("subprocess").check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    bundle = tmp_path / "bundle"
    manifest = build_matched_bundle(plan, ROOT, bundle, batch_id="c", dataset_commit=commit, secret_name="sim-secret")
    spec = next(iter(manifest["cells"].values()))
    cell = json.loads((bundle / "datasets" / spec["dataset"] / spec["cell"] / "environment/cell.json").read_text())
    scope = tmp_path / "download" / spec["cell"] / "scope"
    run_cell(cell, model=cell["model_id"], api_key=None, output=scope,
             transport=lambda body: {"choices": [{"message": {"content": "not json"}, "finish_reason": "stop"}],
                                     "usage": {"prompt_tokens": 5, "completion_tokens": 2}})
    path = scope / "transcript.json"
    transcript = json.loads(path.read_text())
    path.chmod(0o600)
    path.write_text(json.dumps(change(transcript)))
    with pytest.raises(ValueError, match=message):
        collect_matched(manifest=bundle / "manifest.json", downloaded=tmp_path / "download", root=ROOT,
                        destination=tmp_path / "collected", require_complete=True)
