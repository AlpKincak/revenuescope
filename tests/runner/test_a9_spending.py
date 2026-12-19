"""ADR-0007 A9 (C3, H2): every paid path is bound to one durable ledger; resumes keep the history; interruptions,
pending re-attempts and lost artifacts are distinguished; Stage 1 resumes into new immutable snapshots.

The cases reproduce the independent A8 audit (runtime and edge scripts) with simulated providers only."""

import json

import pytest

from revenuescope.runner.matched import (
    cell_states, export_batch, load_plan, run_matched_batch, snapshot_destination,
)
from revenuescope.runner.matched_agent import run_cell
from revenuescope.runner.matched_bundle import build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.qualify import PUBLIC_ROOT, run
from revenuescope.runner.spend import SpendLedger
from tests.runner.test_a8_runtime import MALFORMED, SEARCH, SUBMIT
from tests.runner.test_matched import ROOT, factory, plan_data
from tests.runner.test_qualify import PLAN, Gateway

PRICED = dict(plan_data()["profiles"][0], pricing={"input": 10, "cached_input": 10, "cache_write": 10, "output": 1})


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


def a_plan(**changes):
    return load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["A"], repetitions=1, profiles=[PRICED],
                               **changes))


def test_a_paid_profile_can_never_run_through_an_arbitrary_client_factory(tmp_path):
    with pytest.raises(ValueError, match="only through the spending guard"):
        run_matched_batch(a_plan(), ROOT, batch_id="p", store_root=tmp_path / "s", client_factory=factory,
                          git_commit="0" * 40)
    with pytest.raises(ValueError, match="only through the spending guard"):
        run_matched_batch(a_plan(), ROOT, batch_id="p", store_root=tmp_path / "s",
                          transport_factory=lambda p: billed([SEARCH]), git_commit="0" * 40)     # no ledger


def test_a_resume_cannot_switch_to_a_fresh_ledger_and_keeps_the_original_history(tmp_path):
    """Audit C3: an A interruption kept $0.01 on ledger a; the same manifest then ran on a fresh ledger b."""
    plan = a_plan()
    first = SpendLedger(tmp_path / "a.jsonl", limit_usd=0.09, authorization="approval-1")
    endpoint = billed([SEARCH, SEARCH, SUBMIT])             # turn 1 runs, turn 2 is refused; the resume restarts at turn 1
    summary = run_matched_batch(plan, ROOT, batch_id="spent", store_root=tmp_path / "s",
                                transport_factory=lambda p: endpoint, ledger=first, git_commit="0" * 40)
    interruption = summary["interrupted"]
    assert interruption and len(endpoint.sent) == 1 and interruption["ledger_id"] == first.ledger_id
    assert interruption["spend_before_interruption_usd"] == pytest.approx(0.01)   # discarded work is still billed
    fresh = SpendLedger(tmp_path / "b.jsonl", limit_usd=1.0)
    with pytest.raises(ValueError, match="bound to spending ledger"):
        run_matched_batch(plan, ROOT, batch_id="spent", store_root=tmp_path / "s",
                          transport_factory=lambda p: endpoint, ledger=fresh, git_commit="0" * 40)
    first.raise_limit(1.0, None, approval="alp 2026-12-19: resume")
    done = run_matched_batch(plan, ROOT, batch_id="spent", store_root=tmp_path / "s",
                             transport_factory=lambda p: endpoint, ledger=SpendLedger(tmp_path / "a.jsonl", limit_usd=1.0),
                             git_commit="0" * 40)
    assert done["statuses"] == {"completed": 1}
    state = first.state()
    assert state["committed_usd"] == pytest.approx(0.03)         # the discarded turn plus the restarted run's two
    run_id = interruption["run_id"]
    assert first.spent_by(run_id=run_id, attempt_index=0) == pytest.approx(0.03)


def test_a_billing_discrepancy_halts_the_batch_until_an_audited_resolution(tmp_path):
    plan = a_plan()
    ledger = SpendLedger(tmp_path / "l.jsonl", limit_usd=5.0)
    expensive = billed([SEARCH, SUBMIT], cost=1.0)                  # far above the worst-case reservation
    summary = run_matched_batch(plan, ROOT, batch_id="d", store_root=tmp_path / "s",
                                transport_factory=lambda p: expensive, ledger=ledger, git_commit="0" * 40)
    assert summary["interrupted"]["reason"] == "spending_discrepancy" and ledger.state()["halted"]
    again = run_matched_batch(plan, ROOT, batch_id="d", store_root=tmp_path / "s",
                              transport_factory=lambda p: billed([SEARCH, SUBMIT]), ledger=ledger, git_commit="0" * 40)
    assert again["interrupted"]["reason"] == "spending_discrepancy" and again["terminal_cells"] == 0
    ledger.resolve_discrepancy(reviewer="alp", note="synthetic: provider confirmed the price")
    done = run_matched_batch(plan, ROOT, batch_id="d", store_root=tmp_path / "s",
                             transport_factory=lambda p: billed([SEARCH, SUBMIT]), ledger=ledger, git_commit="0" * 40)
    assert done["statuses"] == {"completed": 1}


def test_an_interrupted_reattempt_is_pending_not_complete(tmp_path):
    """Audit H2: an interruption at attempt 1 left batch_complete=true with no missing cells."""
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t02"], conditions=["B"], repetitions=1, profiles=[PRICED]))
    ledger = SpendLedger(tmp_path / "l.jsonl", limit_usd=1.0)
    malformed = billed([MALFORMED])
    run_matched_batch(plan, ROOT, batch_id="r", store_root=tmp_path / "s", transport_factory=lambda p: malformed,
                      ledger=ledger, git_commit="0" * 40)
    tight = SpendLedger(tmp_path / "l.jsonl", limit_usd=1.0)
    tight.raise_limit(1.0, {"scripted/agent": tight.state()["committed_usd"] + 1e-6}, approval="test: tight share")
    summary = run_matched_batch(plan, ROOT, batch_id="r", store_root=tmp_path / "s",
                                transport_factory=lambda p: billed([SEARCH]), ledger=SpendLedger(
                                    tmp_path / "l.jsonl", limit_usd=1.0, scope_limits=tight.scope_limits),
                                git_commit="0" * 40)
    assert summary["interrupted"]["attempt_index"] == 1
    assert set(cell_states(tmp_path / "s", plan, "r").values()) == {"interrupted_pending"}
    receipt = export_batch(tmp_path / "s", plan, "r", snapshot_destination(tmp_path / "exports"))
    assert not receipt["batch_complete"] and len(receipt["pending_cells"]) == 1
    assert receipt["cell_states"] == {"interrupted_pending": 1}


def test_stage1_resumes_into_a_new_snapshot_without_resending_its_preflight(tmp_path):
    """Audit H2: a resumed Stage 1 completed outstanding cells, then failed on an existing immutable export."""
    gateway = Gateway()
    ledger_path = tmp_path / "ledger.jsonl"
    scopes = {"anthropic/claude-sonnet-5.5": 0.4}
    first = run(PLAN, PUBLIC_ROOT, tmp_path / "out", ledger=SpendLedger(ledger_path, limit_usd=10, scope_limits=scopes),
                key="sim-key", transport_factory=gateway.transport, get=gateway.get, git_commit="0" * 40, lookup_wait=0)
    sonnet = first["models"][-1]
    assert not sonnet["criteria"]["qualified"] and sonnet["export"] == "snapshot-001"
    preflights = sum(1 for m, body in gateway.requests if m == "anthropic/claude-sonnet-5.5" and not body.get("tools")
                     and len(body["messages"][0]["content"]) < 50)
    resumed_ledger = SpendLedger(ledger_path, limit_usd=10, scope_limits=scopes)
    resumed_ledger.raise_limit(10, {"anthropic/claude-sonnet-5.5": 5.5}, approval="alp: Stage 1 share")
    second = run(PLAN, PUBLIC_ROOT, tmp_path / "out", ledger=SpendLedger(ledger_path, limit_usd=10,
                                                                         scope_limits={"anthropic/claude-sonnet-5.5": 5.5}),
                 key="sim-key", transport_factory=gateway.transport, get=gateway.get, git_commit="0" * 40, lookup_wait=0)
    sonnet = second["models"][-1]
    assert sonnet["criteria"]["qualified"] and sonnet["export"] == "snapshot-002"
    assert sum(1 for m, body in gateway.requests if m == "anthropic/claude-sonnet-5.5" and not body.get("tools")
               and len(body["messages"][0]["content"]) < 50) == preflights          # the preflight was not resent
    assert (tmp_path / "out/p4-stage1-claude-sonnet-55-anthropic/exports/snapshot-001/raw/raw.jsonl").exists()


def test_stage1_keeps_only_allowlisted_credit_fields():
    """Audit H4: an arbitrary gateway credits field reached the Stage 1 report."""
    from revenuescope.runner.qualify import credits
    assert credits({"balance": "1.00", "total_used": "0.10", "synthetic_unexpected_gateway_field": "MARKER"}) == \
        {"balance": "1.00", "total_used": "0.10"}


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
    assert not (tmp_path / "out").exists()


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
