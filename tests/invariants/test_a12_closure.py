"""ADR-0007 A12: regression tests for the four unresolved A11 confirmation findings, ported from the independent
reproductions (check_spend_boundary.py, check_artifacts.py), plus directly related cases. Simulated providers and
public development data only."""

import json
import os
import shutil
import stat
import sys
import threading
from unittest.mock import patch

import pytest

from revenuescope.runner import qualify, recovery
from revenuescope.runner.authority import NotAuthorized, activate, authorize, ledger_status
from revenuescope.runner.execute import execute
from revenuescope.runner.matched import ExecutionBusy, open_claims
from revenuescope.runner.qualify import PREFLIGHT_PROMPT, PUBLIC_ROOT, preflight_run_id, run
from revenuescope.runner.spend import LedgerHistoryMissing, SpendLedger, activation_path, mark_path
from tests.invariants.test_i1_spending import CHARGE, approved, costed, go
from tests.invariants.test_i2_boundary import FIRST, first_store
from tests.runner.test_qualify import MODELS, PLAN, Gateway, reference, stage1_approvals
from tests.support import DEV, approval, confirm_booked, ledger_of, plan_file, registry, v02_plan


# ---- 1. Ledger restoration (A11 P0, I1) --------------------------------------------------------------------------

def test_a_missing_journal_halts_instead_of_starting_a_fresh_ledger(tmp_path):
    """A11 reproduction: with the canonical journal missing after an incomplete restore, a replacement output directory
    sent again and booked a second $0.094297 under the same $0.18 approval. Now every execution halts."""
    plan, reg, ref = approved(tmp_path, limit=0.18)
    endpoint = costed()
    go(plan, reg, tmp_path / "store-0", endpoint, "b0")
    journal = ledger_of(ref).path
    booked, sent = ledger_of(ref).state()["committed_usd"], endpoint.count[0]
    shutil.move(journal, tmp_path / "journal-not-restored.jsonl")           # an incomplete restore
    for store, batch in ((tmp_path / "store-0", "b0"), (tmp_path / "replacement-output", "b1")):
        with pytest.raises(LedgerHistoryMissing, match="journal of ledger .* is missing"):
            go(plan, reg, store, endpoint, batch)
    assert endpoint.count[0] == sent and not journal.exists()              # nothing sent, nothing created
    with pytest.raises(ValueError, match="already activated"):
        activate(plan, DEV, activated_by="alp", note="try again", approvals_path=reg)
    shutil.move(tmp_path / "journal-not-restored.jsonl", journal)          # the operator restores it
    go(plan, reg, tmp_path / "replacement-output", endpoint, "b1")
    assert ledger_of(ref).state()["committed_usd"] > booked                 # one cumulative history


def test_a_stale_or_foreign_journal_halts(tmp_path):
    plan, reg, ref = approved(tmp_path, limit=1.0)
    go(plan, reg, tmp_path / "s0", costed(), "b0")
    journal = ledger_of(ref).path
    stale = journal.read_bytes()
    go(plan, reg, tmp_path / "s1", costed(), "b1")
    current = journal.read_bytes()
    journal.write_bytes(stale)                                              # restored from an older copy
    with pytest.raises(LedgerHistoryMissing, match="shorter than, or differs from"):
        go(plan, reg, tmp_path / "s2", costed(), "b2")
    other = tmp_path / "foreign.jsonl"
    other.write_bytes(current.replace(json.loads(current.splitlines()[0])["ledger_id"].encode(), b"f" * 32))
    journal.write_bytes(other.read_bytes())                                 # another ledger's journal
    with pytest.raises(LedgerHistoryMissing, match="not the activated ledger"):
        go(plan, reg, tmp_path / "s2", costed(), "b2")
    journal.write_bytes(current)
    mark_path(journal).unlink()
    with pytest.raises(LedgerHistoryMissing, match="high-water mark is missing"):
        go(plan, reg, tmp_path / "s2", costed(), "b2")


def test_a_journal_without_its_activation_record_halts(tmp_path):
    plan, reg, ref = approved(tmp_path, limit=1.0)
    go(plan, reg, tmp_path / "s0", costed(), "b0")
    activation_path(ledger_of(ref).path).unlink()
    with pytest.raises(LedgerHistoryMissing, match="activation record is missing, but the journal has history"):
        go(plan, reg, tmp_path / "s1", costed(), "b1")
    with pytest.raises(LedgerHistoryMissing, match="cannot be activated"):
        activate(plan, DEV, activated_by="alp", note="re-activate", approvals_path=reg)


def test_first_activation_is_explicit_and_happens_once(tmp_path):
    plan = plan_file(tmp_path / "p.json", v02_plan(conditions=["B"]))
    reg = registry(tmp_path / "r.json", approval(plan, stage="stage1", authorization=f"once-{tmp_path.name}"))
    sent = []
    with pytest.raises(NotAuthorized, match="not activated; activate it once"):
        execute(plan, DEV, batch_id="b", store_root=tmp_path / "s", transport_factory=lambda p: sent.append,
                git_commit="0" * 40, approvals_path=reg)
    assert sent == [] and not authorize(plan, DEV, approvals_path=reg).ledger_path.exists()
    with pytest.raises(ValueError, match="operator's name and a note"):
        activate(plan, DEV, activated_by="", note="", approvals_path=reg)
    ledger = activate(plan, DEV, activated_by="alp", note="Stage 1 approval of 2026-12-23", approvals_path=reg)
    record = json.loads(activation_path(ledger.path).read_text())
    assert record["ledger_id"] == ledger.ledger_id and record["activated_by"] == "alp"
    with pytest.raises(ValueError, match="already activated"):
        activate(plan, DEV, activated_by="alp", note="again", approvals_path=reg)


def test_an_activation_interrupted_before_its_record_is_completed(tmp_path):
    plan = plan_file(tmp_path / "p.json", v02_plan(conditions=["B"]))
    reg = registry(tmp_path / "r.json", approval(plan, stage="stage1", authorization=f"interrupted-{tmp_path.name}"))
    from revenuescope.runner import private
    with patch.object(private, "create_private", side_effect=OSError("synthetic loss before the activation record")):
        with patch("revenuescope.runner.spend.create_private", private.create_private):
            with pytest.raises(OSError):
                activate(plan, DEV, activated_by="alp", note="first", approvals_path=reg)
    auth = authorize(plan, DEV, approvals_path=reg)
    assert auth.ledger_path.exists() and not activation_path(auth.ledger_path).exists()
    ledger = activate(plan, DEV, activated_by="alp", note="completing the interrupted activation", approvals_path=reg)
    assert ledger_status(auth)["activated"] and not ledger_status(auth).get("history_problems")


def test_stage1_halts_on_a_missing_journal_before_any_request(tmp_path):
    gateway = Gateway()
    run(PLAN, PUBLIC_ROOT, tmp_path / "out-1", key="sim-key", transport_factory=gateway.transport, get=gateway.get,
        git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    journal = ledger_of(reference(tmp_path), simulated=False).path
    journal.unlink()
    sent = len(gateway.requests)
    with pytest.raises(LedgerHistoryMissing):
        run(PLAN, PUBLIC_ROOT, tmp_path / "out-2", key="sim-key", transport_factory=gateway.transport,
            get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    assert len(gateway.requests) == sent


def test_the_stage1_command_refuses_an_unactivated_or_broken_ledger_before_reading_the_key(tmp_path, monkeypatch, capsys):
    reg = registry(tmp_path / "r.json", approval(PLAN, stage="stage1", authorization=f"cli-{tmp_path.name}",
                                                 scope_limits={m: 1.0 for m in MODELS}, limit_usd=3.0))
    real = qualify.authorize
    monkeypatch.setattr(qualify, "authorize", lambda plan, root, **kw: real(plan, root, approvals_path=reg, **kw))
    argv = ["qualify", "--plan", str(PLAN), "--output", str(tmp_path / "o"), "--authorization", f"cli-{tmp_path.name}",
            "--key-file", str(tmp_path / "no-such-key"), "--execute"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        qualify.main()
    assert "not activated" in capsys.readouterr().err                       # the missing key file was never read


# ---- 2. Recovery locking (A11 P1, I2) ----------------------------------------------------------------------------

def test_recovery_refuses_while_an_execution_holds_the_lock(tmp_path, capsys):
    """A11 reproduction: the documented recovery command closed a live preflight claim while qualification held the
    execution lock, and the live commit then failed. Recovery now takes the same lock and refuses."""
    gateway = Gateway()
    entered, release = threading.Event(), threading.Event()

    def factory(profile):
        send = gateway.transport(profile)

        def held(body):
            if body["messages"][0]["content"] == PREFLIGHT_PROMPT and not entered.is_set():
                entered.set()
                assert release.wait(10)
            return send(body)
        return held
    approvals = stage1_approvals(tmp_path)
    result = {}
    worker = threading.Thread(target=lambda: result.setdefault("report", run(
        PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=factory, get=gateway.get,
        git_commit="0" * 40, lookup_wait=0, approvals_path=approvals)))
    worker.start()
    assert entered.wait(10)
    arguments = ["--authorization", reference(tmp_path), "--reviewer", "alp", "--note", "synthetic"]
    with pytest.raises(SystemExit):
        recovery.main(["attempt", *arguments, "--store", str(first_store(tmp_path)), "--batch", FIRST,
                       "--run", preflight_run_id(FIRST), "--attempt", "0", "--decision", "discard"])
    assert "execution is active" in capsys.readouterr().err
    with pytest.raises(ExecutionBusy):
        recovery.resolve(first_store(tmp_path), ledger_of(reference(tmp_path), simulated=False), batch_id=FIRST,
                         run_id=preflight_run_id(FIRST), attempt=0, decision="discard", reviewer="alp", note="x")
    for command in (["discrepancy", *arguments], ["billing", *arguments, "--reservation", "x", "--accept-booked"]):
        with pytest.raises(SystemExit):
            recovery.main(command)
        assert "execution is active" in capsys.readouterr().err
    assert open_claims(first_store(tmp_path), preflight_run_id(FIRST), 0)    # the live claim is untouched
    release.set()
    worker.join(30)
    assert all(m["criteria"]["qualified"] for m in result["report"]["models"])


def test_recovery_refuses_a_store_bound_to_another_ledger(tmp_path):
    plan_a, reg_a, ref_a = approved(tmp_path, limit=1.0, name="a")
    plan_b, reg_b, ref_b = approved(tmp_path, limit=1.0, name="b")
    go(plan_a, reg_a, tmp_path / "store-a", costed(), "ba")
    go(plan_b, reg_b, tmp_path / "store-b", costed(), "bb")
    with pytest.raises(ValueError, match="not bound to this spending authorization's ledger"):
        recovery.resolve(tmp_path / "store-a", ledger_of(ref_b), batch_id="ba", run_id="r", attempt=0,
                         decision="discard", reviewer="alp", note="wrong ledger")


# ---- 3. Failed-response billing (A11 P0, I3) ---------------------------------------------------------------------

class Scripted(Gateway):
    """The Stage 1 gateway, with a scripted failure for the first model and its generation record."""

    def __init__(self, failure, charge=None, delayed=False):
        super().__init__()
        self.failure, self.charge, self.delayed, self.done = failure, charge, delayed, False

    def transport(self, profile):
        send = super().transport(profile)

        def respond(body):
            preflight = body["messages"][0]["content"] == PREFLIGHT_PROMPT
            if profile.model_id == MODELS_SORTED[0] and not self.done and preflight == (self.failure == "route"):
                self.done = True
                reply = send(body)
                gid = reply["id"]
                if self.failure == "route":            # billed, but served by another provider
                    reply["provider_metadata"] = {"gateway": {"routing": {"finalProvider": "synthetic-wrong-route"}}}
                else:                                  # billed, but an invalid envelope (a D10 re-attempt follows)
                    reply = {"id": gid, "choices": [], "usage": reply["usage"]}
                if self.charge is not None:
                    self.generations[gid]["total_cost"] = self.charge
                if self.delayed:
                    self.generations[f"delayed:{gid}"] = self.generations.pop(gid)
                return reply
            return send(body)
        return respond

    def release(self):
        for key in [k for k in self.generations if k.startswith("delayed:")]:
            self.generations[key.split(":", 1)[1]] = self.generations.pop(key)


MODELS_SORTED = [p["profiles"][0]["model_id"] for p in qualify.model_plans(json.loads(PLAN.read_text()))]


def stage1(tmp_path, gateway):
    return run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=gateway.transport,
               get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))


def later_models_sent(gateway) -> bool:
    return any(m != MODELS_SORTED[0] for m, _ in gateway.requests)


def test_a_failed_preflight_is_billed_before_the_next_model(tmp_path):
    """A11 reproduction: a preflight failed the pinned-route check with a $0.90 charge ready under its response ID;
    the driver skipped the model without looking it up, then sent and qualified the next model."""
    gateway = Scripted("route", charge=0.90)
    report = stage1(tmp_path, gateway)
    first = report["models"][0]
    assert first["skipped"].startswith("preflight failed") and first["billing_discrepancies"] == 1
    assert report["ledger"]["halted"] and report["ledger"]["committed_usd"] >= 0.90
    assert not later_models_sent(gateway) and not any((m.get("criteria") or {}).get("qualified")
                                                      for m in report["models"])


def test_a_failed_preflight_without_billing_evidence_blocks_further_requests(tmp_path):
    gateway = Scripted("route", delayed=True)
    report = stage1(tmp_path, gateway)
    assert report["models"][0]["billing_missing"] == 1 and not later_models_sent(gateway)
    assert all(m["skipped"].startswith("not run") for m in report["models"][1:])
    gateway.release()
    resumed = stage1(tmp_path, gateway)                    # the record arrives: the failed model stays failed,
    assert later_models_sent(gateway)                      # and the others now run
    assert resumed["models"][0]["skipped"].startswith("preflight failed")
    assert all(m["criteria"]["qualified"] for m in resumed["models"][1:])


def test_a_failed_benchmark_response_before_a_successful_retry_needs_billing_evidence(tmp_path):
    """A11 reproduction: a billed invalid-envelope response left a response ID in the ledger; with its generation record
    delayed, the route still qualified after its successful D10 re-attempt."""
    gateway = Scripted("envelope", delayed=True)
    report = stage1(tmp_path, gateway)
    first = report["models"][0]
    raw = [json.loads(l) for l in (tmp_path / "out" / FIRST / "exports/snapshot-001/raw/raw.jsonl")
           .read_text().splitlines()]
    assert [r["status"] for r in raw if r["attempt_index"] == 0].count("provider_error") == 1   # its re-attempt waits
    assert first["billing_missing"] == 1 and not first["criteria"]["qualified"]
    assert not later_models_sent(gateway)
    sent = len(gateway.requests)
    again = stage1(tmp_path, gateway)                      # still delayed: the D10 re-attempt is not sent
    assert len(gateway.requests) == sent and not again["models"][0]["criteria"]["qualified"]
    gateway.release()
    final = stage1(tmp_path, gateway)                      # billing evidenced: the re-attempt runs and the route qualifies
    raw = [json.loads(l) for l in sorted((tmp_path / "out" / FIRST / "exports").glob("snapshot-*"))[-1]
           .joinpath("raw/raw.jsonl").read_text().splitlines()]
    assert any(r["attempt_index"] == 1 for r in raw)
    assert all(m["criteria"]["qualified"] for m in final["models"])


def test_a_failed_benchmark_response_with_a_large_charge_halts(tmp_path):
    gateway = Scripted("envelope", charge=0.90)
    report = stage1(tmp_path, gateway)
    assert report["ledger"]["halted"] and not report["models"][0]["criteria"]["qualified"]
    assert not later_models_sent(gateway)


@pytest.mark.parametrize("decision", ["--accept-booked", "--usd"])
def test_an_operator_can_resolve_billing_that_never_arrives_without_losing_charges(tmp_path, decision):
    gateway = Scripted("route", delayed=True)
    stage1(tmp_path, gateway)
    ledger = ledger_of(reference(tmp_path), simulated=False)
    pending = ledger.unresolved_billing()
    committed = ledger.state()["committed_usd"]
    assert len(pending) == 1
    choice = ["--accept-booked"] if decision == "--accept-booked" else ["--usd", repr(pending[0]["booked_usd"] * 1.01)]
    assert recovery.main(["billing", "--authorization", reference(tmp_path), "--reservation", pending[0]["reservation"],
                          *choice, "--reviewer", "alp", "--note", "gateway dashboard shows the charge"]) == 0
    assert ledger.unresolved_billing() == [] and ledger.state()["committed_usd"] >= committed
    report = stage1(tmp_path, gateway)
    assert all(m["criteria"]["qualified"] for m in report["models"][1:])


# ---- 4. Restricted artifact permissions (A11 P1, I5) ---------------------------------------------------------------

@pytest.fixture(params=[0o022, 0o000])
def permissive_umask(request):
    previous = os.umask(request.param)
    yield request.param
    os.umask(previous)


def modes(root):
    for path in [root, *root.rglob("*")]:
        yield path, stat.S_IMODE(path.stat().st_mode)


def test_stage1_stores_exports_reports_and_ledgers_are_owner_only(tmp_path, permissive_umask):
    gateway = Gateway()
    run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=gateway.transport, get=gateway.get,
        git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    state = ledger_of(reference(tmp_path), simulated=False).path.parent.parent
    for root in (tmp_path / "out", state / "ledgers"):
        for path, mode in modes(root):
            if path.is_dir():
                assert mode == 0o700, (path, oct(mode))
            else:                                    # A13: including the frozen grader's score files
                assert mode == 0o600, (path, oct(mode))
    assert stat.S_IMODE((state / "execution.lock").stat().st_mode) == 0o600


def test_restricted_verification_outputs_are_owner_only(tmp_path, permissive_umask):
    """A11 reproduction: under umask 022 the restricted writer created a 0755 directory and 0644 report and lineage."""
    from revenuescope.analysis import official
    from tests.analysis.test_official import PLAN as EVAL, STAND_IN, run as run_batch
    plan = plan_file(tmp_path / "plan.json", EVAL)
    approvals = registry(tmp_path / "a.json", approval(plan, stage="evaluation", authorization=f"perm-{tmp_path.name}"))
    export = run_batch(tmp_path, plan, approvals)
    out = tmp_path / "restricted" / "verification"
    official.write_restricted(export, DEV, plan, out, approvals_path=approvals, **STAND_IN)
    assert stat.S_IMODE(out.stat().st_mode) == 0o700 and stat.S_IMODE(out.parent.stat().st_mode) == 0o700
    assert {p.name: stat.S_IMODE(p.stat().st_mode) for p in out.iterdir()} == {"report.json": 0o600,
                                                                                "lineage.json": 0o600}
    for path, mode in modes(export):
        assert mode == (0o700 if path.is_dir() else 0o600), (path, oct(mode))
    with pytest.raises(FileExistsError):
        official.write_restricted(export, DEV, plan, out, approvals_path=approvals, **STAND_IN)
    with pytest.raises(official.PublicationDisabled):
        official.publish(export, DEV, plan, tmp_path / "public", approvals_path=approvals, **STAND_IN)
