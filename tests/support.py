"""Shared fixtures for ADR-0007 A10/A11 tests: approvals, priced simulated profiles and public stand-in freezes."""

import hashlib
import json
from pathlib import Path

from revenuescope.runner.authority import REGISTRY_SCHEMA, grader_identity
from revenuescope.runner.package import BATCH_ENTRY, runner_identity
from revenuescope.runner.tool_client import TOOL_CALL_POLICY

ROOT = Path(__file__).resolve().parents[1]
DEV = ROOT / "datasets" / "v0.2"
PRICES = {"input": 10, "cached_input": 10, "cache_write": 10, "output": 1}
SIM_PROFILE = {"profile_id": "sim-priced", "model_id": "sim/priced", "provider": "openai-compatible",
               "base_url": "https://priced.invalid/v1", "max_output_tokens": 16384, "temperature": 0,
               "context_window_tokens": 1048576, "cumulative_input_token_cap": 3500000, "cumulative_token_cap": 5500000,
               "request_timeout_seconds": 600, "run_timeout_seconds": 36000, "pricing": PRICES}


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def dev_freeze() -> dict:
    """The public development split as a stand-in for a frozen confidential split (tests only)."""
    index = DEV / "index.json"
    return {"index_sha256": sha(index), "dataset_hash": json.loads(index.read_text())["dataset_hash"],
            "protocol_sha256": json.loads((DEV / "freeze.json").read_text())["protocol_sha256"]}


def dev_tasks() -> list[str]:
    index = json.loads((DEV / "index.json").read_text())
    return sorted(t for e in index["environments"] if e["split"] == "dev" for t in e["difficulties"])


def approval(plan_path: Path, *, stage: str, authorization: str, limit_usd: float = 10.0, **changes) -> dict:
    """An approval of the plan file. Unless given, every model of the plan gets a cap equal to the aggregate (A11: a cap
    for every model is required)."""
    models = [p["model_id"] for p in json.loads(Path(plan_path).read_text()).get("profiles", [])]
    return {"stage": stage, "plan_sha256": sha(plan_path), "plan_path": Path(plan_path).name, "approved_by": "test",
            "approved_on": "2026-12-19", "runner_source_sha256": runner_identity(),
            "batch_runner_sha256": runner_identity(BATCH_ENTRY), "tool_call_policy": TOOL_CALL_POLICY,
            "grader_source_sha256": grader_identity(), "analysis": {"resamples": 2000, "seed": 0},
            "spending_authorization": authorization, "limit_usd": limit_usd,
            "scope_limits": {m: limit_usd for m in models}, **changes}


def ledger_of(authorization: str, *, simulated: bool = True):
    """The ledger an approval's reference names (A11: located by the authorization, never chosen by the caller)."""
    from revenuescope.runner.spend import SpendLedger, ledger_path
    return SpendLedger.open_existing(ledger_path(authorization, simulated=simulated))


def registry(path: Path, *entries: dict) -> Path:
    Path(path).write_text(json.dumps({"schema": REGISTRY_SCHEMA, "approvals": list(entries)}))
    return Path(path)


def plan_file(path: Path, data: dict) -> Path:
    Path(path).write_text(json.dumps(data, indent=2))
    return Path(path)


def v02_plan(**changes) -> dict:
    """A one-task public Stage 1 plan with a priced simulated profile."""
    return {"schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev",
            "task_ids": ["dev_corvane_001_t01"], "conditions": ["A"], "repetitions": 1, "schedule_seed": 3,
            "purpose": "verification", "condition_a": {"search_policy": "strict-and-v2", "max_retrieval_calls": 50,
                                                       "max_submissions": 3},
            "prompt": {"submission_policy": "adr-0005", "prompt_v2": True}, "profiles": [SIM_PROFILE], **changes}


def activate(plan_path: Path, approvals_path: Path, *, root: Path = DEV, **kw):
    """A12: an approval's ledger exists only after its one explicit activation (idempotent here, for test helpers that
    re-register amended approvals)."""
    from revenuescope.runner import authority
    from revenuescope.runner.spend import activation_path
    auth = authority.authorize(plan_path, root, approvals_path=approvals_path, **kw)
    if not activation_path(auth.ledger_path).exists():
        authority.activate(plan_path, root, activated_by="test", note="test activation", approvals_path=approvals_path,
                           **kw)
    return auth


def confirm_booked(ledger) -> None:
    """A12: a simulated provider whose billing record equals each booked charge, recorded as an operator
    confirmation so later executions are not blocked (billing tests use real reconciliation instead)."""
    for pending in ledger.unverified_responses():
        ledger.confirm_billing(pending["reservation"], provider_usd=pending["booked_usd"], reviewer="simulated provider",
                               note="test: the provider record equals the booked charge")
