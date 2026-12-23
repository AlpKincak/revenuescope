"""Stage 1 public qualification driver, end to end against simulated gateway endpoints (no network, no key)."""

import json
import os
from pathlib import Path

import pytest

from revenuescope.runner.inputs import load_visible_records
from revenuescope.runner.qualify import PUBLIC_ROOT, model_plans, read_key, require_public, run
from tests.support import activate, approval, registry
from revenuescope.runner.spend import Prices, usage_cost_usd

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / "configs" / "v02-stage1.plan.json"
PLAN_DATA = json.loads(PLAN.read_text())
RECORD = next(r["record_id"] for r in load_visible_records(PUBLIC_ROOT / "data/dev/dev_corvane_001") if r["app"] == "crm")
ANSWER = {"included_record_ids": [RECORD], "total_usd_cents": 100, "evidence_record_ids": [RECORD],
          "task_relevant_relationships": []}


class Gateway:
    """Simulated AI Gateway: answers chat completions as a pinned provider and serves credits and generations."""

    def __init__(self, overbill: float = 1.0):
        self.requests, self.generations, self.count, self.overbill = [], {}, 0, overbill

    def transport(self, profile):
        def send(body):
            self.requests.append((profile.model_id, body))
            assert body["providerOptions"]["gateway"]["only"] == [profile.gateway_route]
            assert body["providerOptions"]["gateway"]["zeroDataRetention"] is True
            messages = body["messages"]
            if body.get("tools") and not any(m["role"] == "tool" for m in messages):
                message = {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c1", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "Corvane"}'}}]}
            elif body.get("tools"):
                message = {"role": "assistant", "content": None, "tool_calls": [
                    {"id": "c2", "type": "function", "function": {"name": "submit_answer",
                                                                  "arguments": json.dumps({"answer": ANSWER})}}]}
            else:
                message = {"role": "assistant", "content": "OK" if len(messages[0]["content"]) < 50 else json.dumps(ANSWER)}
            self.count += 1
            gid = f"gen_{self.count:04d}"
            prompt = len(json.dumps(messages)) // 3
            cached = prompt - 500 if len(messages) > 2 else 0
            reply = {"id": gid, "choices": [{"message": message, "finish_reason": "tool_calls" if message.get("tool_calls") else "stop"}],
                     "usage": {"prompt_tokens": prompt, "completion_tokens": 60,
                               "prompt_tokens_details": {"cached_tokens": cached},
                               "completion_tokens_details": {"reasoning_tokens": 20}},
                     "provider_metadata": {"gateway": {"routing": {"finalProvider": profile.gateway_route}}}}
            # the gateway's billing record: the charge the usage implies at the pinned prices (times an override)
            billed = usage_cost_usd(reply, Prices.from_profile(profile), caching=True) * self.overbill
            self.generations[gid] = {"total_cost": round(billed, 9), "provider_name": profile.gateway_route,
                                     "model": profile.model_id, "native_tokens_cached": cached,
                                     "native_tokens_cache_creation": 500}
            return reply
        return send

    def get(self, key, path):
        assert key == "sim-key"
        if path == "/credits":
            return {"balance": "20.00", "total_used": "0.00"}
        return {"data": self.generations.get(path.split("=", 1)[1])} if path.split("=", 1)[1] in self.generations else {"error": "HTTP 404"}


MODELS = [p["model_id"] for p in json.loads(PLAN.read_text())["profiles"]]


def reference(tmp_path) -> str:
    return f"stage1-{tmp_path.name}"          # one spending authorization (and so one ledger) per test


def stage1_approvals(tmp_path, scopes: dict | None = None, limit_usd: float = 10.0, **changes):
    """Stage 1 runs only under an approval of the plan file; A11: with a cap for every model, whose spending
    authorization names the one ledger every Stage 1 request spends from."""
    caps = {m: limit_usd for m in MODELS} | dict(scopes or {})
    path = registry(tmp_path / "approvals.json", approval(PLAN, stage="stage1", authorization=reference(tmp_path),
                                                          limit_usd=limit_usd, scope_limits=caps, **changes))
    activate(PLAN, path, root=PUBLIC_ROOT)          # A12: the approval's ledger is activated once
    return path


def stage1(tmp_path, gateway, out: str = "out", **scopes):
    return run(PLAN, PUBLIC_ROOT, tmp_path / out, key="sim-key", transport_factory=gateway.transport, get=gateway.get,
               git_commit="0" * 40, lookup_wait=0, approvals_path=stage1_approvals(tmp_path, scopes))


def test_stage1_qualifies_operable_models_and_reconciles_billing(tmp_path):
    gateway = Gateway()
    report = stage1(tmp_path, gateway)
    assert [m["model_id"] for m in report["models"]] == [
        "deepseek/deepseek-v4.1-flash", "openai/gpt-6.1-terra", "anthropic/claude-sonnet-5.5"]   # cheapest first
    for model in report["models"]:
        assert model["preflight"]["ok"] and model["preflight"]["route_matches"]
        assert model["criteria"]["qualified"], model["criteria"]
        assert {c["condition"] for c in model["cells"]} == {"A", "B", "C"}
        assert all(c["gateway_providers"] == [model["route"]] and c["generations_found"] == c["turns"] for c in model["cells"])
        a = next(c for c in model["cells"] if c["condition"] == "A")
        assert a["cached_input_tokens"] > 0 and a["reasoning_tokens"] > 0 and a["tool_calls"] == 2
    assert report["ledger"]["unsettled"] == 0 and 0 < report["ledger"]["committed_usd"] < 1
    assert report["credits_before"]["balance"] == "20.00"
    assert (tmp_path / "out/stage1-report.json").exists()
    # every batch was built from the public development index
    public = json.loads((PUBLIC_ROOT / "index.json").read_text())["dataset_hash"]
    manifests = sorted((tmp_path / "out").glob("p4-stage1-*/exports/snapshot-001/raw/manifest.json"))
    assert len(manifests) == 3
    for manifest in manifests:
        data = json.loads(manifest.read_text())
        assert data["dataset_hash"] == public and data["split"] == "dev"


def test_a_spending_refusal_halts_that_model_without_retries(tmp_path):
    gateway = Gateway()
    report = stage1(tmp_path, gateway, **{"anthropic/claude-sonnet-5.5": 0.4})   # room for the preflight, not a cell
    sonnet = report["models"][-1]
    assert sonnet["preflight"]["ok"] and "Spending guard" in sonnet["halted"]
    assert not sonnet["criteria"]["qualified"] and sonnet["criteria"]["checks"]["batch_complete"] is False
    # ADR-0007 A8.9: the refused cell is an interruption, not an attempt: no row, no infrastructure status, and the
    # cell stays outstanding for a resume under the same manifest
    assert sonnet["cells"] == []
    receipt = json.loads((tmp_path / "out/p4-stage1-claude-sonnet-55-anthropic/exports/snapshot-001/raw/receipt.json").read_text())
    assert receipt["batch_complete"] is False and len(receipt["missing_cells"]) == 3
    assert [i["reason"] for i in receipt["interruptions"]] == ["spending_guard"]
    assert sum(1 for model, _ in gateway.requests if model == "anthropic/claude-sonnet-5.5") == 1   # the preflight only
    assert all(m["criteria"]["qualified"] for m in report["models"][:2])
    assert report["ledger"]["by_scope_usd"]["anthropic/claude-sonnet-5.5"] <= 0.4


def test_stage1_refuses_anything_but_the_public_development_split(tmp_path):
    with pytest.raises(ValueError):
        require_public(PLAN_DATA, tmp_path)
    for change in ({"split": "heldout"}, {"dataset": "v0.1.1"}):
        with pytest.raises(ValueError):
            require_public({**PLAN_DATA, **change}, PUBLIC_ROOT)
    unpriced = {**PLAN_DATA, "profiles": [{**PLAN_DATA["profiles"][0], "pricing": None}]}
    with pytest.raises(ValueError):
        require_public(unpriced, PUBLIC_ROOT)
    assert [len(p["profiles"]) for p in model_plans(PLAN_DATA)] == [1, 1, 1]


def test_the_key_file_must_be_private(tmp_path):
    key = tmp_path / "key"
    key.write_text("sk-test\n")
    os.chmod(key, 0o644)
    with pytest.raises(PermissionError):
        read_key(key)
    os.chmod(key, 0o600)
    assert read_key(key) == "sk-test"
    key.write_text("two keys\n")
    with pytest.raises(ValueError):
        read_key(key)



def test_qualification_reconciles_known_gateway_charges_before_qualifying(tmp_path):
    """Audit C3: the gateway reported $3.80 billed against $0.0003625 committed and the profile still qualified."""
    gateway = Gateway(overbill=10_000)
    report = stage1(tmp_path, gateway)
    first = report["models"][0]
    assert first["billing_discrepancies"] > 0 and first["criteria"]["checks"]["billing_reconciled"] is False
    assert not first["criteria"]["qualified"]
    assert report["ledger"]["halted"]["reason"] == "provider_billing_exceeds_settlement"
    assert all("skipped" in m or not m["criteria"]["qualified"] for m in report["models"][1:])   # nothing further


@pytest.mark.parametrize("changes, message", [
    ({"scope_limits": {"deepseek/deepseek-v4.1-flash": 1.0}}, "a cap for exactly the plan's models"),
    ({"limit_usd": 0}, "positive amount"),
    ({"scope_limits": {m: 20.0 for m in MODELS}}, "within the aggregate"),
])
def test_stage1_needs_complete_spending_terms_in_its_approval(tmp_path, changes, message):
    from revenuescope.runner.authority import NotAuthorized
    gateway = Gateway()
    approvals = registry(tmp_path / "a.json", approval(PLAN, stage="stage1", authorization=reference(tmp_path),
                                                       **changes))
    with pytest.raises(NotAuthorized, match=message):
        run(PLAN, PUBLIC_ROOT, tmp_path / "out", key="sim-key", transport_factory=gateway.transport, get=gateway.get,
            git_commit="0" * 40, lookup_wait=0, approvals_path=approvals)
    assert gateway.requests == []


def test_an_uncertain_state_stops_stage1_instead_of_reading_as_a_billing_halt(tmp_path):
    from unittest.mock import patch
    from revenuescope.runner import qualify
    from revenuescope.runner.matched import UncertainState
    gateway = Gateway()
    with patch.object(qualify, "execute", side_effect=UncertainState("synthetic open claim")):
        with pytest.raises(UncertainState, match="synthetic open claim"):
            stage1(tmp_path, gateway)
