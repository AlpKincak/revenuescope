"""ADR-0007 A13: regression tests for the four P1 findings of the A12 confirmation, written over whole classes of
cases (every lost-file combination, a crash at every ledger write, every kind of transport failure) rather than the
reported instances. Simulated providers and public development data only."""

import itertools
import json
import os
from unittest.mock import patch

import pytest

from revenuescope.runner import private, recovery, spend
from revenuescope.runner.authority import activate, authorize
from revenuescope.runner.matched import UncertainState
from revenuescope.runner.mock import ProviderError, ProviderHTTPError, ProviderTimeout
from revenuescope.runner.qualify import PREFLIGHT_PROMPT, preflight_run_id
from revenuescope.runner.spend import (
    NEVER_BILLED_STATUSES, LedgerHistoryMissing, SpendLedger, activation_path, history_problems, mark_path,
)
from tests.invariants.test_a12_closure import MODELS_SORTED, stage1
from tests.invariants.test_i1_spending import approved, costed, go
from tests.invariants.test_i2_boundary import FIRST, first_store
from tests.runner.test_qualify import Gateway, reference
from tests.support import DEV, approval, ledger_of, plan_file, registry, v02_plan


class ProcessLoss(BaseException):
    """The process dies at this point (nothing catches it)."""


def ledger(tmp_path):
    return ledger_of(reference(tmp_path), simulated=False)


def sent(gateway, model) -> int:
    return sum(1 for m, _ in gateway.requests if m == model)


# ---- P1-1. A delayed billing record of any model is looked up on the next run --------------------------------------

class DelayedModel(Gateway):
    """One model's generation records are not available until released."""

    def __init__(self, model):
        super().__init__()
        self.late, self.charge = model, None

    def get(self, key, path):
        data = super().get(key, path)
        record = data.get("data")
        if isinstance(record, dict) and record["model"] == self.late:
            return {"error": "HTTP 404"}
        if isinstance(record, dict) and self.charge is not None and record["model"] == MODELS_SORTED[1]:
            return {"data": {**record, "total_cost": self.charge}}
        return data


@pytest.mark.parametrize("position", range(len(MODELS_SORTED)))
def test_a_delayed_record_of_any_model_resolves_on_rerun(tmp_path, position):
    """Reproduction: with one record of model 2 delayed, every rerun stopped at model 1 and never looked it up."""
    gateway = DelayedModel(MODELS_SORTED[position])
    first = stage1(tmp_path, gateway)
    qualified = [(m.get("criteria") or {}).get("qualified", False) for m in first["models"]]
    assert qualified == [i < position for i in range(len(MODELS_SORTED))]
    assert all(sent(gateway, m) == 0 for m in MODELS_SORTED[position + 1:])
    before = [sent(gateway, m) for m in MODELS_SORTED[:position]]
    gateway.late = None                                                     # the record arrives
    second = stage1(tmp_path, gateway)
    assert all(m["criteria"]["qualified"] for m in second["models"])
    assert [sent(gateway, m) for m in MODELS_SORTED[:position]] == before     # complete models resend nothing
    assert all(sum(1 for m, b in gateway.requests if m == model and b["messages"][0]["content"] == PREFLIGHT_PROMPT) == 1
               for model in MODELS_SORTED)


def test_a_late_record_with_a_large_charge_halts_before_anything_is_sent(tmp_path):
    gateway = DelayedModel(MODELS_SORTED[1])
    stage1(tmp_path, gateway)
    total = len(gateway.requests)
    gateway.late, gateway.charge = None, 0.90
    report = stage1(tmp_path, gateway)
    assert report["billing_at_start"]["discrepancies"] == 1 and report["ledger"]["halted"]
    assert len(gateway.requests) == total and not any((m.get("criteria") or {}).get("qualified") for m in report["models"])


# ---- P1-2. A crash or a full disk during a ledger write never makes an intact ledger look lost -----------------------

def new_ledger(path) -> SpendLedger:
    return SpendLedger.activate(path, authorization="a", limit_usd=5.0, scope_limits={"m": 5.0}, approval={},
                                activated_by="test", note="t")


def reopen(path) -> SpendLedger:
    return SpendLedger.for_approval(path, authorization="a", limit_usd=5.0, scope_limits={"m": 5.0}, approval={})


@pytest.mark.parametrize("position", range(1, 7))
@pytest.mark.parametrize("failure", [ProcessLoss(), KeyboardInterrupt(), OSError(28, "No space left on device")])
def test_a_failure_between_the_journal_and_its_mark_leaves_the_ledger_usable(tmp_path, position, failure):
    """Reproduction: SIGKILL between the two writes left the mark one event behind; the next append then stored a wrong
    count, and every later run reported missing history."""
    path = tmp_path / "l.jsonl"
    current, writes, real = new_ledger(path), [0], private.write_private

    def failing(destination, payload):
        writes[0] += 1
        if writes[0] == position:
            raise failure
        return real(destination, payload)
    with patch.object(spend, "write_private", failing):
        for n in range(5):
            try:
                rid = current.reserve("m", 0.01, {})
                current.settle(rid, 0.01, {"outcome": "response", "response_id": f"g{n}"})
            except BaseException as exc:  # noqa: BLE001 - the injected failure
                assert exc is failure
                assert history_problems(path) == []
                current = reopen(path)                                     # the next run, straight after the crash
    assert history_problems(path) == []
    assert json.loads(mark_path(path).read_text())["events"] == len(path.read_bytes().splitlines())   # caught up


def test_a_failed_journal_append_leaves_no_partial_line(tmp_path):
    path = tmp_path / "l.jsonl"
    current = new_ledger(path)
    before, real = path.read_bytes(), os.write

    def short(descriptor, data):
        if b"reserve" in bytes(data):
            real(descriptor, bytes(data)[:20])                               # the disk fills up part-way through
            raise OSError(28, "No space left on device")
        return real(descriptor, data)
    with patch.object(os, "write", short), pytest.raises(OSError):
        current.reserve("m", 0.01, {})
    assert path.read_bytes() == before and history_problems(path) == []
    reopen(path).reserve("m", 0.01, {})


def test_an_append_never_moves_the_mark_over_a_truncated_journal(tmp_path):
    path = tmp_path / "l.jsonl"
    current = new_ledger(path)
    for n in range(3):
        current.settle(current.reserve("m", 0.01, {}), 0.01, {"outcome": "response", "response_id": f"g{n}"})
    path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[:3]))
    raw = SpendLedger.open_existing(path)
    for _ in range(10):                                                      # now longer than the recorded history
        raw.reserve("m", 0.01, {})
    with pytest.raises(LedgerHistoryMissing, match="shorter than, or differs from"):
        reopen(path)


def test_stage1_recovers_after_a_crash_between_the_two_writes(tmp_path):
    gateway, writes, real = Gateway(), [0], private.write_private

    def failing(destination, payload):
        if str(destination).endswith(".mark.json"):
            writes[0] += 1
            if writes[0] == 3:                                              # the preflight's settlement (1 activates)
                raise ProcessLoss()
        return real(destination, payload)
    with patch.object(spend, "write_private", failing), pytest.raises(ProcessLoss):
        stage1(tmp_path, gateway)
    with pytest.raises(UncertainState):
        stage1(tmp_path, gateway)
    recovery.resolve(first_store(tmp_path), ledger(tmp_path), batch_id=FIRST, run_id=preflight_run_id(FIRST),
                     attempt=0, decision="discard", reviewer="alp", note="synthetic crash")
    for pending in ledger(tmp_path).unresolved_billing():
        ledger(tmp_path).confirm_billing(pending["reservation"], provider_usd=None, reviewer="alp", note="synthetic")
    assert all(m["criteria"]["qualified"] for m in stage1(tmp_path, gateway)["models"])


# ---- P1-3. Activation never replaces a ledger that may have spent ----------------------------------------------------

FILES = ("journal", "mark", "activation")
PARTIAL_LOSSES = [c for n in (1, 2) for c in itertools.combinations(FILES, n)]


@pytest.mark.parametrize("lost", PARTIAL_LOSSES, ids="+".join)
def test_no_partial_loss_can_start_a_fresh_ledger(tmp_path, lost):
    """Reproduction: with the journal and the activation record lost, activate ignored the surviving mark, created a
    fresh ledger, and a new output directory then sent under the same approval. (Losing all three is the documented
    local limit, ADR-0007 A12.1.)"""
    plan, reg, ref = approved(tmp_path, limit=0.5)
    endpoint = costed()
    go(plan, reg, tmp_path / "s0", endpoint, "b0")
    journal, count = ledger_of(ref).path, endpoint.count[0]
    paths = dict(zip(FILES, (journal, mark_path(journal), activation_path(journal))))
    for name in lost:
        paths[name].unlink()
    kept = {name: path.read_bytes() for name, path in paths.items() if path.exists()}
    with pytest.raises((LedgerHistoryMissing, ValueError)):
        activate(plan, DEV, activated_by="alp", note="try again", approvals_path=reg)
    with pytest.raises(LedgerHistoryMissing) as halt:
        go(plan, reg, tmp_path / "new-output", endpoint, "b1")
    assert "run activate again" not in str(halt.value)                      # never advises the unsafe step
    assert endpoint.count[0] == count
    assert {name: path.read_bytes() for name, path in paths.items() if path.exists()} == kept


@pytest.mark.parametrize("step", ["journal", "mark", "activation"])
def test_an_activation_stopped_at_any_write_can_be_completed(tmp_path, step):
    plan = plan_file(tmp_path / "p.json", v02_plan(conditions=["B"]))
    reg = registry(tmp_path / "r.json", approval(plan, stage="stage1", authorization=f"{step}-{tmp_path.name}"))
    full = OSError(28, "No space left on device")
    target = {"journal": patch.object(os, "write", side_effect=full),
              "mark": patch.object(spend, "write_private", side_effect=full),
              "activation": patch.object(os, "link", side_effect=full)}[step]
    with target, pytest.raises(OSError):
        activate(plan, DEV, activated_by="alp", note="first", approvals_path=reg)
    journal = authorize(plan, DEV, approvals_path=reg).ledger_path
    assert "run activate again" in history_problems(journal)[0]
    activate(plan, DEV, activated_by="alp", note="complete it", approvals_path=reg)
    assert history_problems(journal) == []


# ---- P1-4. Every request that may have been billed needs evidence -----------------------------------------------------

class FailingTransport(Gateway):
    """The first model's first benchmark (or preflight) request fails in the transport."""

    def __init__(self, failure, preflight=False):
        super().__init__()
        self.failure, self.preflight, self.done = failure, preflight, False

    def transport(self, profile):
        send = super().transport(profile)

        def respond(body):
            is_preflight = body["messages"][0]["content"] == PREFLIGHT_PROMPT
            if profile.model_id == MODELS_SORTED[0] and not self.done and is_preflight == self.preflight:
                self.done = True
                self.requests.append((profile.model_id, body))
                raise self.failure
            return send(body)
        return respond


FAILURES = [ProviderTimeout("timed out"), ProviderHTTPError(502), ProviderError("Provider returned invalid JSON")]


@pytest.mark.parametrize("failure", FAILURES, ids=["timeout", "http-502", "truncated-body"])
def test_a_transport_failure_needs_billing_evidence(tmp_path, failure, capsys):
    """Reproduction: a timeout, an HTTP 502 or a truncated body was booked at worst case but never marked unresolved;
    the route qualified after its re-attempt and the next model was sent."""
    gateway = FailingTransport(failure)
    first = stage1(tmp_path, gateway)["models"][0]
    assert first["billing_missing"] == 1 and not first["criteria"]["qualified"]
    assert all(sent(gateway, m) == 0 for m in MODELS_SORTED[1:])
    total = len(gateway.requests)
    stage1(tmp_path, gateway)                                               # no record can arrive: still blocked
    assert len(gateway.requests) == total
    pending, committed = ledger(tmp_path).unresolved_billing(), ledger(tmp_path).state()["committed_usd"]
    assert len(pending) == 1 and pending[0]["response_id"] is None and pending[0]["booked_usd"] > 0
    assert recovery.main(["billing", "--authorization", reference(tmp_path), "--reservation", pending[0]["reservation"],
                          "--accept-booked", "--reviewer", "alp", "--note", "dashboard shows no record"]) == 0
    assert ledger(tmp_path).state()["committed_usd"] == committed
    assert all(m["criteria"]["qualified"] for m in stage1(tmp_path, gateway)["models"])


def test_a_preflight_timeout_blocks_and_a_never_billed_refusal_does_not(tmp_path):
    timeout = FailingTransport(ProviderTimeout("timed out"), preflight=True)
    report = stage1(tmp_path / "timeout", timeout) if (tmp_path / "timeout").mkdir() is None else None
    assert report["models"][0]["billing_missing"] == 1 and all(sent(timeout, m) == 0 for m in MODELS_SORTED[1:])
    refused = FailingTransport(ProviderHTTPError(403), preflight=True)
    report = stage1(tmp_path / "refused", refused) if (tmp_path / "refused").mkdir() is None else None
    assert report["models"][0]["billing_missing"] == 0
    assert all(m["criteria"]["qualified"] for m in report["models"][1:])


def test_a_request_a_crash_interrupted_needs_evidence_after_its_discard(tmp_path):
    gateway = Gateway()
    with patch.object(SpendLedger, "settle", side_effect=ProcessLoss()), pytest.raises(ProcessLoss):
        stage1(tmp_path, gateway)                                          # sent, then killed before its settlement
    with pytest.raises(UncertainState):                                     # the uncertain attempt is reported first
        stage1(tmp_path, gateway)
    entry = recovery.resolve(first_store(tmp_path), ledger(tmp_path), batch_id=FIRST, run_id=preflight_run_id(FIRST),
                             attempt=0, decision="discard", reviewer="alp", note="synthetic crash")
    assert len(entry["unresolved_billing"]) == 1
    total = len(gateway.requests)
    assert stage1(tmp_path, gateway)["models"][0]["skipped"].startswith("not run") and len(gateway.requests) == total
    booked = ledger(tmp_path).unresolved_billing()[0]["booked_usd"]
    ledger(tmp_path).confirm_billing(entry["unresolved_billing"][0], provider_usd=booked * 1.01, reviewer="alp",
                                     note="dashboard charge")
    state = ledger(tmp_path).state()
    assert state["unsettled"] == 0 and state["committed_usd"] == pytest.approx(booked * 1.01)
    assert all(m["criteria"]["qualified"] for m in stage1(tmp_path, gateway)["models"])


def test_only_never_billed_refusals_are_exempt(tmp_path):
    """The rule is by exclusion: an outcome nobody thought of is unresolved, not silently reconciled."""
    current = new_ledger(tmp_path / "l.jsonl")
    outcomes = ["response", "http_500", "http_502", "http_529", "ProviderTimeout", "KeyboardInterrupt", "a-new-outcome",
                *(f"http_{s}" for s in sorted(NEVER_BILLED_STATUSES))]
    for outcome in outcomes:
        current.settle(current.reserve("m", 0.01, {}), 0.0 if outcome[5:].isdigit() and int(outcome[5:]) in
                       NEVER_BILLED_STATUSES else 0.01, {"outcome": outcome})
    current.reserve("m", 0.01, {})                                          # never settled
    assert [u["outcome"] for u in current.unresolved_billing()] == [*outcomes[:7], "unsettled"]
