"""Invariant I2 (ADR-0007 A11): every paid request, including the Stage 1 preflight, passes the same authorization,
exclusive lock, reservation and attempt claim; persistence failure after a possibly billed request halts; uncertain
completion needs an audited manual reconciliation, never an automatic resend. Simulated providers only."""

import json
import threading
from unittest.mock import patch

import pytest

from revenuescope.runner import qualify
from revenuescope.runner.matched import ExecutionBusy, UncertainState, open_claims
from revenuescope.runner.qualify import PREFLIGHT_PROMPT, PUBLIC_ROOT, preflight_run_id, run
from revenuescope.runner.recovery import resolve
from tests.runner.test_qualify import MODELS, PLAN, Gateway, reference, stage1_approvals
from tests.support import ledger_of

FIRST = "p4-stage1-deepseek-v41-flash-fireworks"      # the cheapest model runs first


class ProcessLoss(BaseException):
    """A synthetic loss of the process (not an ordinary exception, so nothing catches it)."""


def stage1(tmp_path, transport_factory, gateway, **scopes):
    return run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=transport_factory,
               get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path, scopes))


def preflights(gateway) -> int:
    return sum(1 for _, body in gateway.requests if body["messages"][0]["content"] == PREFLIGHT_PROMPT)


def first_store(tmp_path):
    return tmp_path / "out" / FIRST / "store"


def test_two_stage1_runs_cannot_both_send_a_preflight(tmp_path):
    """A10 audit P1.1 regression: two qualification calls against one store both sent and billed the preflight."""
    gateway = Gateway()
    entered, release = threading.Event(), threading.Event()

    def factory(profile):
        send = gateway.transport(profile)

        def blocking(body):
            if body["messages"][0]["content"] == PREFLIGHT_PROMPT and not entered.is_set():
                entered.set()
                assert release.wait(10)
            return send(body)
        return blocking
    worker = threading.Thread(target=lambda: stage1(tmp_path, factory, gateway))
    worker.start()
    assert entered.wait(10)
    with pytest.raises(ExecutionBusy):
        stage1(tmp_path, factory, gateway)
    release.set()
    worker.join(30)
    assert preflights(gateway) == len(MODELS)         # one per model, never a duplicate


def test_a_persistence_failure_after_a_billed_preflight_halts_instead_of_resending(tmp_path):
    """A10 audit P1.1 regression: a write failure after a paid preflight made the next invocation resend it."""
    gateway = Gateway()
    real = qualify.write_immutable

    def failing(path, data):
        if path.name == qualify.PREFLIGHT_RECORD:
            raise OSError("synthetic disk failure after the paid preflight")
        return real(path, data)
    with patch.object(qualify, "write_immutable", side_effect=failing):
        with pytest.raises(OSError, match="synthetic disk failure"):
            stage1(tmp_path, gateway.transport, gateway)
    assert preflights(gateway) == 1
    ledger = ledger_of(reference(tmp_path), simulated=False)
    booked = ledger.state()["requests"]
    assert booked == 1                                 # the billed preflight stays booked
    with pytest.raises(UncertainState, match="preflight was claimed but has no durable record"):
        stage1(tmp_path, gateway.transport, gateway)
    assert preflights(gateway) == 1                    # halted, not resent
    resolve(first_store(tmp_path), ledger, batch_id=FIRST, run_id=preflight_run_id(FIRST), attempt=0,
            decision="discard", reviewer="alp", note="synthetic: gateway shows one preflight, booked")
    report = stage1(tmp_path, gateway.transport, gateway)
    assert preflights(gateway) == 1 + len(MODELS)      # exactly one more for the reconciled model
    assert report["models"][0]["criteria"]["qualified"]
    assert ledger_of(reference(tmp_path), simulated=False).state()["committed_usd"] >= ledger.state()["committed_usd"]


def test_a_process_loss_during_the_preflight_leaves_an_open_claim_that_halts(tmp_path):
    gateway = Gateway()

    def lost(profile):
        def send(body):
            raise ProcessLoss()
        return send
    with pytest.raises(ProcessLoss):
        stage1(tmp_path, lost, gateway)
    assert open_claims(first_store(tmp_path), preflight_run_id(FIRST), 0)
    assert ledger_of(reference(tmp_path), simulated=False).state()["committed_usd"] > 0    # reserved, never zero
    with pytest.raises(UncertainState):
        stage1(tmp_path, gateway.transport, gateway)
    assert gateway.requests == []


def test_every_paid_request_is_reserved_and_every_preflight_claimed(tmp_path):
    gateway = Gateway()
    stage1(tmp_path, gateway.transport, gateway)
    events = [json.loads(l) for l in ledger_of(reference(tmp_path), simulated=False).path.read_text().splitlines()]
    reserves = [e for e in events if e["event"] == "reserve"]
    assert len(reserves) == len(gateway.requests)
    assert sum(1 for e in reserves if e["run_id"].endswith("/preflight")) == len(MODELS)
    for batch in (tmp_path / "out").glob("p4-stage1-*"):
        claims = list((batch / "store" / "claims").glob("*/0.*.claim.json"))
        assert any(json.loads(c.read_text())["run_id"].endswith("/preflight") for c in claims)
        assert (batch / "store" / qualify.PREFLIGHT_RECORD).is_file()


def test_a_refused_preflight_sends_nothing_and_runs_once_after_an_approved_amendment(tmp_path):
    gateway = Gateway()
    tiny = {m: 0.0001 for m in MODELS}
    first = stage1(tmp_path, gateway.transport, gateway, **tiny)
    assert gateway.requests == [] and all(m.get("skipped") for m in first["models"])
    assert not open_claims(first_store(tmp_path), preflight_run_id(FIRST), 0)   # closed as an interruption
    report = stage1(tmp_path, gateway.transport, gateway)                        # caps amended upward
    assert preflights(gateway) == len(MODELS) and all(m["criteria"]["qualified"] for m in report["models"])


def test_an_export_cannot_run_during_an_execution(tmp_path):
    """The lock admits one execution or export at a time (A10.5, enforced in A11)."""
    from revenuescope.runner.matched import exclusive_execution, export_batch, load_plan, snapshot_destination
    from tests.support import v02_plan
    holder_ready, release = threading.Event(), threading.Event()

    def hold():
        with exclusive_execution(simulated=True):
            holder_ready.set()
            assert release.wait(10)
    worker = threading.Thread(target=hold)
    worker.start()
    assert holder_ready.wait(10)
    with pytest.raises(ExecutionBusy):
        export_batch(tmp_path / "store", load_plan(v02_plan()), "b", snapshot_destination(tmp_path / "exports"))
    release.set()
    worker.join(10)
