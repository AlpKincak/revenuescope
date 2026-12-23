"""Invariant I3 (ADR-0007 A11): billing uncertainty fails closed. Known provider charges and positive adjustments are
booked before further paid activity or qualification; missing or incomplete billing evidence is never zero and never
"reconciled"; qualification is impossible while a discrepancy is unresolved; resolving keeps every historical charge.
Simulated gateway only."""

import json

import pytest

from revenuescope.runner.qualify import PREFLIGHT_PROMPT, PUBLIC_ROOT, run
from revenuescope.runner.spend import SpendLedger
from tests.runner.test_qualify import PLAN, Gateway, reference, stage1_approvals
from tests.support import ledger_of


def stage1(tmp_path, gateway, transport_factory=None):
    return run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=transport_factory or gateway.transport,
               get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))


def events(tmp_path) -> list[dict]:
    return [json.loads(l) for l in ledger_of(reference(tmp_path), simulated=False).path.read_text().splitlines()]


class NoCharge(Gateway):
    """Generation records arrive, but without a numeric charge."""

    def get(self, key, path):
        data = super().get(key, path)
        if isinstance(data.get("data"), dict):
            data = {"data": {k: v for k, v in data["data"].items() if k != "total_cost"}}
        return data


class Delayed(Gateway):
    """Generation records are not yet available (a delayed provider record), then appear."""
    available = False

    def get(self, key, path):
        if path.startswith("/generation") and not self.available:
            return {"error": "HTTP 404"}
        return super().get(key, path)


def blocked_after_first(report) -> None:
    """A12: the first model's paid responses lack billing evidence, so it cannot qualify and no later model sends."""
    first, *rest = report["models"]
    assert first["billing_missing"] > 0 and first["criteria"]["checks"]["billing_reconciled"] is False
    assert not first["criteria"]["qualified"]
    assert all(m.get("skipped", "").startswith("not run") and "preflight" not in m for m in rest)


def test_a_record_without_a_numeric_charge_is_missing_evidence_not_zero(tmp_path):
    """A10 audit P1.2 regression: generation records with no total_cost qualified as billing_reconciled."""
    gateway = NoCharge()
    report = stage1(tmp_path, gateway)
    blocked_after_first(report)
    assert {m for m, _ in gateway.requests} == {report["models"][0]["model_id"]}
    assert report["ledger"]["committed_usd"] > 0 and not any(e["event"] == "adjust" for e in events(tmp_path))
    assert report["ledger"]["unverified_responses"] == report["models"][0]["billing_missing"]


def test_a_small_positive_difference_is_booked_without_halting(tmp_path):
    """A10 audit P1.2 regression: a known $0.104 charge against a $0.10 settlement was neither booked nor flagged. Any
    positive difference is now booked (accounting); only one above the tolerance halts (escalation)."""
    report = stage1(tmp_path, Gateway(overbill=1.04))
    adjusts = [e for e in events(tmp_path) if e["event"] == "adjust"]
    assert adjusts and all("discrepancy" not in e for e in adjusts)
    assert all(e["usd"] == pytest.approx(e["booked_usd"] * 0.04, rel=1e-3) for e in adjusts)
    assert not report["ledger"]["halted"]
    for model in report["models"]:
        assert model["billing_adjustments_usd"] > 0 and model["criteria"]["qualified"], model["criteria"]["checks"]


def test_a_large_difference_halts_and_blocks_qualification(tmp_path):
    report = stage1(tmp_path, Gateway(overbill=10))
    assert report["ledger"]["halted"]["reason"] == "provider_billing_exceeds_settlement"
    assert not any((m.get("criteria") or {}).get("qualified") for m in report["models"])


def test_a_response_without_a_generation_id_is_missing_evidence(tmp_path):
    gateway = Gateway()

    def anonymous(profile):
        send = gateway.transport(profile)

        def strip(body):
            reply = send(body)
            return {k: v for k, v in reply.items() if k != "id"} if not body.get("tools") and \
                len(body["messages"][0]["content"]) > 50 else reply
        return strip
    report = stage1(tmp_path, gateway, anonymous)
    blocked_after_first(report)


def test_delayed_records_block_until_they_arrive(tmp_path):
    gateway = Delayed()
    first = stage1(tmp_path, gateway)
    blocked_after_first(first)
    model = first["models"][0]["model_id"]
    assert [m for m, _ in gateway.requests] == [model]   # the preflight only: its own batch waited for its billing
    gateway.available = True
    second = stage1(tmp_path, gateway)                   # a resume: the records are reconciled first
    preflights = [b for m, b in gateway.requests if m == model and b["messages"][0]["content"] == PREFLIGHT_PROMPT]
    assert len(preflights) == 1                          # never resent
    assert all(m["criteria"]["qualified"] for m in second["models"])
    assert second["ledger"]["unverified_responses"] == 0


def test_resolving_a_discrepancy_keeps_every_charge_and_requalifies_only_with_reconciled_billing(tmp_path):
    gateway = Gateway(overbill=10)
    stage1(tmp_path, gateway)
    ledger = ledger_of(reference(tmp_path), simulated=False)
    halted = ledger.state()
    assert halted["halted"]
    ledger.resolve_discrepancy(reviewer="alp", note="synthetic: gateway invoice confirms the charge; booked")
    resolved = ledger.state()
    assert resolved["committed_usd"] == halted["committed_usd"] and not resolved["halted"]
    assert sum(1 for e in events(tmp_path) if e["event"] == "adjust" and e.get("discrepancy")) >= 1   # history kept
    gateway.overbill = 1.0
    report = stage1(tmp_path, gateway)
    assert report["models"][0]["criteria"]["qualified"]
    assert report["ledger"]["committed_usd"] >= resolved["committed_usd"]


def test_a_charge_for_a_response_the_ledger_never_settled_is_unmatched(tmp_path):
    ledger = SpendLedger.activate(tmp_path / "l.jsonl", authorization="u", limit_usd=1.0,
                                  scope_limits={"m": 1.0}, approval={}, activated_by="test", note="t")
    result = ledger.reconcile_charges({"gen-never-settled": 0.5}, source="test")
    assert result == {"adjustments": [], "discrepancies": [], "unmatched": ["gen-never-settled"]}
    with pytest.raises(ValueError, match="missing charges are not known"):
        ledger.reconcile_charges({"gen-x": None}, source="test")
