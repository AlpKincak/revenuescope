"""Invariant I1 (ADR-0007 A11): one spending authorization governs all associated expenditure, whatever the execution
path, output directory, ledger creation, interruption or restart.

Each test tries to spend more than the approval allows by an ordinary route: new stores, omitted options, restarts,
concurrency, a second approval naming the same reference, or a relocated state directory. Simulated providers only."""

import json
import threading

import pytest

from revenuescope.runner import spend
from revenuescope.runner.authority import NotAuthorized, authorize
from revenuescope.runner.execute import execute
from revenuescope.runner.matched import ExecutionBusy
from revenuescope.runner.qualify import PUBLIC_ROOT, run
from tests.runner.test_qualify import MODELS, PLAN, Gateway, reference, stage1_approvals
from tests.support import DEV, SIM_PROFILE, activate, approval, confirm_booked, ledger_of, plan_file, registry, v02_plan

REAL_STATE_DIR = spend.state_dir          # captured before the test configuration replaces it
ANSWER = {"included_record_ids": [], "total_usd_cents": 0, "evidence_record_ids": [], "task_relevant_relationships": []}
# Input nearly free, output $1 per million tokens: a request's worst-case reservation is small (about the 16,384-token
# output limit), so caps of a few cents admit several requests and the tests exercise aggregation, not the first refusal.
CHEAP = {**SIM_PROFILE, "pricing": {"input": 0.001, "cached_input": 0.001, "cache_write": 0.001, "output": 1}}
CHARGE = 0.004                            # each response: 4,000 output tokens at $1 per million, reported as $0.004


def costed(usd_per_request: float = CHARGE):
    """B answers whose usage prices to ``usd_per_request`` and which report the same charge."""
    count = [0]

    def transport(body):
        count[0] += 1
        return {"id": f"c{count[0]}", "choices": [{"message": {"content": json.dumps(ANSWER)}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 0, "completion_tokens": int(round(usd_per_request * 1e6)),
                          "cost": usd_per_request}}
    transport.count = count
    return transport


def reservation(tmp_path) -> float:
    """The worst-case reservation of one B request under CHEAP prices, measured under a generous approval."""
    plan, reg, ref = approved(tmp_path, limit=10.0, repetitions=1, name="dry")
    go(plan, reg, tmp_path / "dry-store", costed(), "dry")
    return max(e["usd"] for e in map(json.loads, ledger_of(ref).path.read_text().splitlines()) if e["event"] == "reserve")


def approved(tmp_path, *, limit, scope=None, conditions=("B",), repetitions=3, name="p"):
    plan = plan_file(tmp_path / f"{name}.json", v02_plan(conditions=list(conditions), repetitions=repetitions,
                                                         profiles=[CHEAP]))
    ref = f"i1-{tmp_path.name}-{name}"
    reg = registry(tmp_path / f"reg-{name}.json", approval(plan, stage="stage1", authorization=ref, limit_usd=limit,
                                                           scope_limits={"sim/priced": scope or limit}))
    activate(plan, reg)
    return plan, reg, ref


def go(plan, reg, store, transport, batch):
    return execute(plan, DEV, batch_id=batch, store_root=store, transport_factory=lambda p: transport,
                   git_commit="0" * 40, approvals_path=reg, reconcile=confirm_booked)


def test_new_stores_under_one_approval_share_one_cumulative_cap(tmp_path):
    """A10 audit P0.1 regression: three fresh stores with three fresh ledgers under one $0.25 authorization booked
    $0.36002. Now every store spends from the approval's one ledger, so the third batch stops at the cap."""
    cap = 3 * CHARGE + reservation(tmp_path) + 0.001         # one store's three requests fit; three stores do not
    plan, reg, ref = approved(tmp_path, limit=round(cap, 6))
    endpoint = costed()
    summaries = [go(plan, reg, tmp_path / f"store-{i}", endpoint, f"batch-{i}") for i in range(3)]
    ledger = ledger_of(ref)
    assert ledger.state()["committed_usd"] <= cap + 1e-9 and endpoint.count[0] < 9
    assert summaries[0]["interrupted"] is None and summaries[-1]["interrupted"]["reason"] == "spending_guard"
    assert len({json.loads((tmp_path / f"store-{i}/spend-binding.json").read_text())["ledger_id"]
                for i in range(3)}) == 1


def test_stage1_under_new_output_directories_shares_one_cumulative_cap(tmp_path):
    """The same regression on the Stage 1 path: a second --output directory cannot reset the spend."""
    gateway = Gateway()
    first = run(PLAN, PUBLIC_ROOT, tmp_path / "out-1", key="sim-key", transport_factory=gateway.transport,
                get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    committed = first["ledger"]["committed_usd"]
    second = run(PLAN, PUBLIC_ROOT, tmp_path / "out-2", key="sim-key", transport_factory=gateway.transport,
                 get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path))
    assert second["ledger_id"] == first["ledger_id"]
    assert second["ledger"]["committed_usd"] == pytest.approx(2 * committed)       # cumulative, never reset


def test_an_approved_model_cap_binds_without_any_caller_option(tmp_path):
    """A10 audit P0.1 regression: omitting the model cap from the ledger sent three cells under an approved $0.001
    cap. The cap now comes from the approval; there is no option to omit."""
    plan, reg, ref = approved(tmp_path, limit=10.0, scope=0.001)
    endpoint = costed()
    summary = go(plan, reg, tmp_path / "s", endpoint, "b")
    assert summary["interrupted"]["reason"] == "spending_guard" and endpoint.count[0] == 0
    gateway = Gateway()
    report = run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=gateway.transport,
                 get=gateway.get, git_commit="0" * 40, lookup_wait=0,
                 approvals_path=stage1_approvals(tmp_path, {m: 0.001 for m in MODELS}))
    assert gateway.requests == [] and all("skipped" in m for m in report["models"])


def test_every_per_model_cap_holds_across_models_and_restarts(tmp_path):
    gateway = Gateway()
    caps = {"deepseek/deepseek-v4.1-flash": 10.0, "openai/gpt-6.1-terra": 10.0, "anthropic/claude-sonnet-5.5": 0.4}
    for out in ("out-1", "out-2"):        # a restart into a new directory cannot widen Sonnet's share
        report = run(PLAN, PUBLIC_ROOT, tmp_path / out, key="sim-key", transport_factory=gateway.transport,
                     get=gateway.get, git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path, caps))
    assert report["ledger"]["by_scope_usd"]["anthropic/claude-sonnet-5.5"] <= 0.4 + 1e-9


def test_concurrent_executions_under_one_approval_cannot_both_spend(tmp_path):
    plan, reg, ref = approved(tmp_path, limit=0.05, repetitions=1)
    entered, release, sent = threading.Event(), threading.Event(), []

    def slow(body):
        sent.append(1)
        entered.set()
        assert release.wait(10)
        return costed()(body)
    worker = threading.Thread(target=lambda: go(plan, reg, tmp_path / "s1", slow, "b1"))
    worker.start()
    assert entered.wait(10)
    with pytest.raises(ExecutionBusy):
        go(plan, reg, tmp_path / "s2", slow, "b2")          # another store, the same authorization
    release.set()
    worker.join(10)
    assert sent == [1] and ledger_of(ref).state()["committed_usd"] <= 0.05


def test_a_cap_changes_only_through_the_approval_and_keeps_every_charge(tmp_path):
    cap = round(CHARGE + reservation(tmp_path) + 0.001, 6)          # room for one request, not three
    plan, reg, ref = approved(tmp_path, limit=cap, repetitions=3)
    assert go(plan, reg, tmp_path / "s", costed(), "b")["interrupted"]["reason"] == "spending_guard"
    before = ledger_of(ref).state()
    registry(reg, approval(plan, stage="stage1", authorization=ref, limit_usd=1.0, scope_limits={"sim/priced": 1.0},
                           approved_on="2026-12-21"))
    summary = go(plan, reg, tmp_path / "s", costed(), "b")
    after = ledger_of(ref).state()
    assert summary["interrupted"] is None and after["ledger_id"] == before["ledger_id"]
    assert after["committed_usd"] > before["committed_usd"] and after["limit_usd"] == 1.0
    events = [json.loads(l) for l in ledger_of(ref).path.read_text().splitlines()]
    amend = next(e for e in events if e["event"] == "amend")
    assert amend["previous"]["limit_usd"] == cap and amend["approval"]["approved_on"] == "2026-12-21"


@pytest.mark.parametrize("terms, message", [
    ({"scope_limits": None}, "lacks"),
    ({"scope_limits": {"sim/other": 1.0}}, "exactly the plan's models"),
    ({"scope_limits": {"sim/priced": "1.0"}}, "positive amount"),
    ({"limit_usd": "10"}, "positive amount"),
])
def test_missing_incompatible_or_substituted_limits_are_refused(tmp_path, terms, message):
    plan = plan_file(tmp_path / "p.json", v02_plan(conditions=["B"]))
    reg = registry(tmp_path / "r.json", approval(plan, stage="stage1", authorization="t", **terms))
    with pytest.raises(NotAuthorized, match=message):
        authorize(plan, DEV, approvals_path=reg)


def test_one_reference_cannot_govern_two_approvals(tmp_path):
    plan_a = plan_file(tmp_path / "a.json", v02_plan(conditions=["B"]))
    plan_b = plan_file(tmp_path / "b.json", v02_plan(conditions=["C"]))
    reg = registry(tmp_path / "r.json", approval(plan_a, stage="stage1", authorization="shared"),
                   approval(plan_b, stage="stage1", authorization="shared"))
    for plan in (plan_a, plan_b):
        with pytest.raises(NotAuthorized, match="named by exactly one approval"):
            authorize(plan, DEV, approvals_path=reg)


def test_a_relocated_environment_cannot_open_a_second_ledger_for_real_spending(tmp_path, monkeypatch):
    """The test override of the state directory applies only to simulated endpoints; real spending always uses the
    operator's home, so a changed environment cannot start a fresh ledger for an authorization."""
    monkeypatch.setenv(spend.STATE_ENV, str(tmp_path / "elsewhere"))
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    assert REAL_STATE_DIR(simulated=True) == tmp_path / "elsewhere"
    assert REAL_STATE_DIR(simulated=False) == tmp_path / "home" / ".revenuescope"


def test_a_caller_cannot_present_its_own_ledger(tmp_path):
    """No paid entry point accepts a ledger, a ledger path or a limit."""
    import inspect
    from revenuescope.runner import execute as execute_module, qualify
    from revenuescope.analysis import official
    for fn in (execute_module.execute, execute_module.prepare, qualify.run, official.verify_official):
        assert not {"ledger", "ledger_path", "limit_usd", "scope_limits"} & set(inspect.signature(fn).parameters)
