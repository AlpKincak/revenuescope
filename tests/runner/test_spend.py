"""The pre-call spending guard (Phase 4, ADR-0007 A7): reservations, settlement, concurrency and conservatism."""

import json
import threading
import time

import pytest

from revenuescope.runner.inference import VERCEL_GATEWAY_URL, InferenceProfile
from revenuescope.runner.mock import ProviderError, ProviderHTTPError, ProviderTimeout
from revenuescope.runner.spend import (
    SpendDiscrepancy,
    GuardedTransport, Prices, SpendLedger, SpendLimitReached, input_token_bound, usage_cost_usd, worst_case_usd,
)

PRICING = {"input": 2, "cached_input": 0.1, "cache_write": 2.5, "output": 10}
PROFILE = InferenceProfile(profile_id="g", model_id="vendor/m", provider="vercel-gateway", base_url=VERCEL_GATEWAY_URL,
                           gateway_route="host", max_output_tokens=1000, temperature=None, pricing=PRICING,
                           gateway_options={"caching": "auto", "zeroDataRetention": True})


def body(text="hello", out=1000):
    return {"model": "vendor/m", "messages": [{"role": "user", "content": text}], "max_completion_tokens": out}


def reply(prompt=100, completion=50, cached=0, cost=None, gid="gen_1"):
    usage = {"prompt_tokens": prompt, "completion_tokens": completion, "prompt_tokens_details": {"cached_tokens": cached}}
    if cost is not None:
        usage["cost"] = cost
    return {"id": gid, "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}], "usage": usage}


def ledger(tmp_path, limit=1.0, **scopes):
    return SpendLedger(tmp_path / "ledger.jsonl", limit_usd=limit, scope_limits=scopes or None)


def test_worst_case_bounds_input_by_bytes_and_prices_every_output_token():
    b = body("é" * 1000)                       # 2,000 UTF-8 bytes
    assert input_token_bound(b) >= 2000
    prices = Prices.from_profile(PROFILE)
    expected = (input_token_bound(b) * 2.5 + 1000 * 10) / 1e6      # cache-write rate is the highest input rate
    assert worst_case_usd(b, prices) == pytest.approx(expected)
    # a real response never costs more than its reservation
    assert usage_cost_usd(reply(prompt=1500, completion=1000), prices, caching=True) < worst_case_usd(b, prices)


def test_usage_cost_is_conservative():
    prices = Prices.from_profile(PROFILE)
    cached = usage_cost_usd(reply(prompt=1000, completion=0, cached=900), prices, caching=True)
    assert cached == pytest.approx((100 * 2.5 + 900 * 0.1) / 1e6)
    uncached = usage_cost_usd(reply(prompt=1000, completion=0), prices, caching=False)
    assert uncached == pytest.approx(1000 * 2 / 1e6)
    separate = {"usage": {"prompt_tokens": 0, "completion_tokens": 10, "completion_tokens_details": {"reasoning_tokens": 40}}}
    assert usage_cost_usd(separate, prices, caching=False) == pytest.approx(50 * 10 / 1e6)
    assert usage_cost_usd({"usage": {"prompt_tokens": 5}}, prices, caching=False) is None


def test_long_context_tier_applies_to_reservation_and_settlement():
    tiered = InferenceProfile(**{**PROFILE.to_dict(), "pricing": {**PRICING, "long_context": {
        "threshold": 1000, "input": 4, "cached_input": 0.2, "cache_write": 5, "output": 20}}})
    prices = Prices.from_profile(tiered)
    assert prices.at(999) is prices and prices.at(1000).output == 20
    assert usage_cost_usd(reply(prompt=2000, completion=0), prices, caching=False) == pytest.approx(2000 * 4 / 1e6)
    assert worst_case_usd(body("x" * 5000), prices) == pytest.approx((input_token_bound(body("x" * 5000)) * 5 + 1000 * 20) / 1e6)


def test_requests_that_do_not_fit_are_refused_before_sending(tmp_path):
    sent = []
    guard = GuardedTransport(lambda b: sent.append(b) or reply(), ledger(tmp_path, limit=0.01), PROFILE)
    with pytest.raises(SpendLimitReached) as caught:
        guard(body())
    assert sent == [] and "nothing was sent" in str(caught.value)
    assert isinstance(caught.value, ProviderError)          # the run records an infrastructure stop, not a model outcome
    scoped = GuardedTransport(lambda b: sent.append(b) or reply(), ledger(tmp_path / "s", 1.0, **{"vendor/m": 0.005}), PROFILE)
    with pytest.raises(SpendLimitReached):
        scoped(body())
    assert sent == []


def test_settlement_rules(tmp_path):
    led = ledger(tmp_path, limit=5.0)
    reserve = worst_case_usd(body(), Prices.from_profile(PROFILE))

    def failing(exc):
        def send(_):
            raise exc
        return GuardedTransport(send, led, PROFILE)

    GuardedTransport(lambda b: reply(prompt=100, completion=50), led, PROFILE)(body())
    first = (100 * 2.5 + 50 * 10) / 1e6
    assert led.state()["committed_usd"] == pytest.approx(first)
    # A9: a reported charge above the worst-case reservation is booked, halts the ledger and interrupts the batch
    with pytest.raises(SpendDiscrepancy, match="charge exceeds reservation"):
        GuardedTransport(lambda b: reply(prompt=100, completion=50, cost=0.5), led, PROFILE)(body())
    assert led.state()["committed_usd"] == pytest.approx(first + 0.5) and led.state()["halted"]
    with pytest.raises(SpendDiscrepancy, match="halted"):
        GuardedTransport(lambda b: reply(prompt=1, completion=1), led, PROFILE)(body())   # nothing sent while halted
    led.resolve_discrepancy(reviewer="alp", note="synthetic test: price table confirmed")
    assert led.state()["halted"] is None
    for exc, billed in ((ProviderHTTPError(429), False), (ProviderHTTPError(402), False), (ProviderHTTPError(500), True),
                        (ProviderTimeout("t"), True), (ProviderError("connection"), True)):
        before = led.state()["committed_usd"]
        with pytest.raises(ProviderError):
            failing(exc)(body())
        assert led.state()["committed_usd"] - before == pytest.approx(reserve if billed else 0.0)
    before = led.state()["committed_usd"]
    GuardedTransport(lambda b: {"choices": [{"message": {"content": "x"}}]}, led, PROFILE)(body())   # no usage
    assert led.state()["committed_usd"] - before == pytest.approx(reserve)
    assert led.state()["unsettled"] == 0


def test_concurrent_requests_never_exceed_the_limit(tmp_path):
    reserve = worst_case_usd(body(), Prices.from_profile(PROFILE))
    led = ledger(tmp_path, limit=reserve * 3.5)           # room for three open reservations at a time
    in_flight, peak, sent, refused = [0], [0], [], []
    lock = threading.Lock()

    def slow(b):
        with lock:
            in_flight[0] += 1
            peak[0] = max(peak[0], in_flight[0])
        time.sleep(0.05)
        with lock:
            in_flight[0] -= 1
            sent.append(1)
        return reply(prompt=1000, completion=1000)          # settles below its reservation; the budget still runs out

    def worker():
        try:
            GuardedTransport(slow, led, PROFILE)(body())
        except SpendLimitReached:
            refused.append(1)

    threads = [threading.Thread(target=worker) for _ in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    state = led.state()
    assert peak[0] <= 3 and refused and len(sent) + len(refused) == 12
    assert state["committed_usd"] + state["open_usd"] <= led.limit_usd + 1e-12


def test_unsettled_reservations_stay_counted_and_limits_cannot_change(tmp_path):
    led = ledger(tmp_path, limit=1.0)
    led.reserve("vendor/m", 0.4, {})                       # a crash before settlement
    again = ledger(tmp_path, limit=1.0)
    assert again.state()["open_usd"] == pytest.approx(0.4) and again.state()["unsettled"] == 1
    with pytest.raises(ValueError):
        ledger(tmp_path, limit=2.0)
    with pytest.raises(ValueError):
        SpendLedger(tmp_path / "x.jsonl", limit_usd=1.0, scope_limits={"m": 2.0})
    text = (tmp_path / "ledger.jsonl").read_text()
    assert all(json.loads(line)["event"] in ("open", "reserve") for line in text.splitlines())


def test_guard_refuses_a_profile_without_prices_or_a_different_model(tmp_path):
    plain = InferenceProfile(**{**PROFILE.to_dict(), "pricing": None})
    with pytest.raises(ValueError):
        GuardedTransport(lambda b: reply(), ledger(tmp_path), plain)
    with pytest.raises(ValueError):
        GuardedTransport(lambda b: reply(), ledger(tmp_path), PROFILE)({**body(), "model": "other/m"})


# ---- A9: billing discrepancies, durable ledgers and association (from the independent A8 audit) ----------------

def test_reported_charges_count_even_without_token_usage(tmp_path):
    """Audit reproduction: two responses reporting $0.15 each against a $0.20 approval were booked as $0.044."""
    led = ledger(tmp_path, limit=0.20)
    guard = GuardedTransport(lambda b: {"usage": {"cost": 0.15}}, led, PROFILE)
    small = body(out=10)
    with pytest.raises(SpendDiscrepancy):
        guard(small)                                  # the charge exceeds the worst case: booked, ledger halted
    assert led.state()["committed_usd"] == pytest.approx(0.15) and led.state()["halted"]["reason"] == \
        "charge_exceeds_reservation"
    with pytest.raises(SpendDiscrepancy):
        guard(small)                                  # never a second request while halted
    assert led.state()["requests"] == 1
    within = SpendLedger(tmp_path / "b.jsonl", limit_usd=1.0)
    reserve = worst_case_usd(body(), Prices.from_profile(PROFILE))
    GuardedTransport(lambda b: {"usage": {"cost": reserve / 2}}, within, PROFILE)(body())
    assert within.state()["committed_usd"] == pytest.approx(reserve / 2)   # reported, not the reservation


def test_a_reported_charge_above_the_profile_prices_fails_closed(tmp_path):
    led = ledger(tmp_path, limit=5.0)
    computed = (100 * 2.5 + 50 * 10) / 1e6
    with pytest.raises(SpendDiscrepancy, match="reported charge exceeds profile prices"):
        GuardedTransport(lambda b: reply(prompt=100, completion=50, cost=computed * 1.5), led, PROFILE)(body())
    assert led.state()["halted"]["reason"] == "reported_charge_exceeds_profile_prices"
    led.resolve_discrepancy(reviewer="alp", note="checked")
    GuardedTransport(lambda b: reply(prompt=100, completion=50, cost=computed * 1.04), led, PROFILE)(body())  # tolerance


def test_an_authorized_ledger_keeps_one_history_and_changes_limits_only_by_its_approval(tmp_path):
    """A11 (I1): an authorization's ledger is opened with exactly the approved limits; a changed approval is an audited
    amend event that keeps every charge; a plain reopen with other limits, or under another authorization, is refused."""
    path = tmp_path / "l.jsonl"
    approved = {"approved_by": "test", "approved_on": "2026-12-20"}
    first = SpendLedger.activate(path, authorization="approval-1", limit_usd=0.5, scope_limits={PROFILE.model_id: 0.5},
                                 approval=approved, activated_by="test", note="first activation")
    GuardedTransport(lambda b: reply(), first, PROFILE, context={"run_id": "r", "attempt_index": 0})(body())
    committed = first.state()["committed_usd"]
    with pytest.raises(ValueError, match="change only through its approval"):
        SpendLedger(path, limit_usd=1.0)
    with pytest.raises(ValueError, match="different spending authorization"):
        SpendLedger.for_approval(path, authorization="approval-2", limit_usd=0.5,
                                 scope_limits={PROFILE.model_id: 0.5}, approval=approved)
    with pytest.raises(ValueError, match="every model"):
        SpendLedger.for_approval(path, authorization="approval-1", limit_usd=0.5, scope_limits={}, approval=approved)
    again = SpendLedger.for_approval(path, authorization="approval-1", limit_usd=1.0,
                                     scope_limits={PROFILE.model_id: 1.0}, approval={**approved, "approved_on": "later"})
    assert again.ledger_id == first.ledger_id and again.state()["committed_usd"] == committed > 0
    assert again.state()["limit_usd"] == 1.0
    amends = [json.loads(l) for l in path.read_text().splitlines() if json.loads(l)["event"] == "amend"]
    assert len(amends) == 1 and amends[0]["previous"]["limit_usd"] == 0.5 and amends[0]["approval"]["approved_on"] == "later"


def test_a_ledger_with_model_limits_refuses_a_model_without_one(tmp_path):
    led = SpendLedger.activate(tmp_path / "l.jsonl", authorization="a", limit_usd=1.0,
                               scope_limits={"some/other-model": 1.0}, approval={}, activated_by="test", note="t")
    with pytest.raises(SpendLimitReached, match="no approved limit"):
        GuardedTransport(lambda b: reply(), led, PROFILE)(body())
    assert led.state()["requests"] == 0


def test_every_charge_is_associated_with_its_run_attempt_and_turn(tmp_path):
    led = ledger(tmp_path, limit=5.0)
    guard = GuardedTransport(lambda b: reply(), led, PROFILE, context={"batch_id": "b", "run_id": "r1", "attempt_index": 0})
    guard(body())
    guard(body())
    events = [json.loads(line) for line in (tmp_path / "ledger.jsonl").read_text().splitlines()]
    reserves = [e for e in events if e["event"] == "reserve"]
    assert [(e["run_id"], e["attempt_index"], e["turn"]) for e in reserves] == [("r1", 0, 0), ("r1", 0, 1)]
    assert led.spent_by(run_id="r1", attempt_index=0) == pytest.approx(led.state()["committed_usd"])
    assert led.spent_by(run_id="other") == 0
