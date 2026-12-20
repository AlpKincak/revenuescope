"""One authorization check for paid execution and official reporting (ADR-0007 A10).

A paid batch, and an official report, exist only for a plan file whose SHA-256 is approved in
``decisions/evaluation-approvals.json`` for one **stage**. ``authorize`` is the single validation both use. It returns
the executable plan derived from the *approved bytes* (never from a plan object a caller supplies), so the grid that
runs is the grid that was approved.

An approval names:

* ``stage``: ``stage1`` (public development split, operability), ``calibration`` (confidential pilot split) or
  ``evaluation`` (confidential held-out split);
* ``plan_sha256``, ``approved_by``, ``approved_on``;
* ``runner_source_sha256`` and ``batch_runner_sha256`` (the runner identities), ``tool_call_policy``,
  ``grader_source_sha256`` and ``analysis`` (the registered 2,000 resamples, seed 0);
* ``spending_authorization`` (the ledger's authorization reference) and ``limit_usd`` (the permitted cap), with
  optional per-model ``scope_limits``.

Every field must match the running code, the frozen dataset and the presented ledger; the ledger's current limits
may not exceed the approved cap. Calibration and evaluation plans must name ``"task_ids": "all"`` and the registered
design (A, B, C; three repetitions).
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .matched import MatchedPlan, load_plan
from .package import BATCH_ENTRY, runner_identity
from .protocols import load_protocol
from .tool_client import TOOL_CALL_POLICY

ROOT = Path(__file__).resolve().parents[2]
APPROVALS = ROOT / "decisions" / "evaluation-approvals.json"
FREEZE = ROOT / "datasets" / "v0.2" / "freeze.json"
REGISTRY_SCHEMA = "revenuescope-evaluation-approvals-2"   # A10: stage, limit_usd, scope_limits
REGISTERED_ANALYSIS = {"resamples": 2000, "seed": 0}
REGISTERED_DESIGN = {"conditions": ["A", "B", "C"], "repetitions": 3}
STAGES = {
    "stage1": {"split": "dev", "purposes": ("verification",), "complete_grid": False},
    "calibration": {"split": "pilot", "purposes": ("calibration",), "complete_grid": True},
    "evaluation": {"split": "heldout", "purposes": ("evaluation",), "complete_grid": True},
}
APPROVAL_FIELDS = ("stage", "plan_sha256", "approved_by", "approved_on", "runner_source_sha256",
                   "batch_runner_sha256", "tool_call_policy", "grader_source_sha256", "analysis",
                   "spending_authorization", "limit_usd")


class NotAuthorized(ValueError):
    """No approval covers this plan, stage, runner, dataset or ledger; every problem is listed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def grader_identity() -> str:
    """SHA-256 over the frozen grader's source files (path and bytes)."""
    digest = hashlib.sha256()
    for path in sorted((ROOT / "revenuescope" / "grading").glob("*.py")):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def stage_freeze(stage: str) -> dict:
    """The frozen commitment a stage's dataset must match."""
    record = json.loads(FREEZE.read_text(encoding="utf-8"))
    if stage == "stage1":
        return {"index_sha256": None, "dataset_hash": record["development_dataset_hash"],
                "protocol_sha256": record["protocol_sha256"]}
    return {"index_sha256": record["confidential_index_sha256"], "dataset_hash": record["confidential_dataset_hash"],
            "protocol_sha256": record["protocol_sha256"]}


def approval_for(plan_bytes: bytes, approvals_path: Path = APPROVALS) -> dict:
    registry = json.loads(Path(approvals_path).read_text(encoding="utf-8"))
    if registry.get("schema") != REGISTRY_SCHEMA:
        raise NotAuthorized("Unknown approvals registry")
    matches = [a for a in registry.get("approvals", []) if a.get("plan_sha256") == _sha(plan_bytes)]
    if len(matches) != 1:
        raise NotAuthorized(f"The plan {_sha(plan_bytes)[:12]} has no (or more than one) approval")
    missing = [k for k in APPROVAL_FIELDS if matches[0].get(k) in (None, "", {})]
    if missing:
        raise NotAuthorized(f"The approval lacks {missing}")
    return matches[0]


def check_dataset(root: Path, freeze: dict, split: str) -> list[dict]:
    """Verify the dataset index, every world manifest and every listed file of ``split``; return its environments."""
    problems = []
    index_bytes = (root / "index.json").read_bytes()
    index = json.loads(index_bytes)
    if freeze.get("index_sha256") is not None and _sha(index_bytes) != freeze["index_sha256"]:
        problems.append("the dataset index does not hash to the frozen commitment")
    if index.get("dataset_hash") != freeze["dataset_hash"]:
        problems.append("the dataset hash differs from the freeze record")
    environments = [e for e in index["environments"] if e.get("split") == split]
    for env in environments:
        world = root / "data" / split / env["environment_id"]
        manifest_path = world / "manifest.json"
        if not manifest_path.is_file() or _sha(manifest_path.read_bytes()) != env["manifest_sha256"]:
            problems.append(f"world {env['environment_id']} does not match its committed manifest hash")
            continue
        for rel, digest in json.loads(manifest_path.read_text(encoding="utf-8")).get("files", {}).items():
            if not (world / rel).is_file() or _sha((world / rel).read_bytes()) != digest:
                problems.append(f"world {env['environment_id']}: {rel} does not match its manifest")
                break
    if not environments:
        problems.append(f"the dataset has no {split} worlds")
    if problems:
        raise NotAuthorized("; ".join(problems[:10]))
    return environments


_ISSUED = object()      # only authorize() issues Authorization objects the execution loop accepts


@dataclass(frozen=True)
class Authorization:
    approval: dict
    stage: str
    split: str
    plan: MatchedPlan
    plan_data: dict
    plan_sha256: str
    issued_by: object = None

    def valid_for(self, plan: MatchedPlan) -> bool:
        return self.issued_by is _ISSUED and self.plan is plan


def authorize(plan_path: Path, root: Path, *, ledger, approvals_path: Path = APPROVALS, freeze: dict | None = None,
              split: str | None = None, model: str | None = None) -> Authorization:
    """Validate the approved plan, stage, runner, policies, grader, analysis, dataset and ledger; return the plan to
    execute. ``model`` selects one model's sub-plan, derived deterministically from the approved bytes (Stage 1 runs
    one batch per model). ``freeze`` and ``split`` override the stage's frozen split only in tests (public stand-ins)."""
    plan_bytes = Path(plan_path).read_bytes()
    approval = approval_for(plan_bytes, approvals_path)
    stage = approval["stage"]
    if stage not in STAGES:
        raise NotAuthorized(f"Unknown stage {stage!r}")
    rules = STAGES[stage]
    split = split or rules["split"]
    freeze = freeze or stage_freeze(stage)
    data = json.loads(plan_bytes)
    problems = []
    if approval["runner_source_sha256"] != runner_identity() or approval["batch_runner_sha256"] != runner_identity(BATCH_ENTRY):
        problems.append("the approved runner differs from this runner")
    if approval["tool_call_policy"] != TOOL_CALL_POLICY:
        problems.append("the approval names another tool-call policy")
    if approval["grader_source_sha256"] != grader_identity():
        problems.append("the grader source differs from the approved frozen grader")
    if approval["analysis"] != REGISTERED_ANALYSIS:
        problems.append(f"the approval's analysis settings {approval['analysis']} are not the registered ones")
    if ledger is None or ledger.authorization != approval["spending_authorization"]:
        problems.append("the ledger's spending authorization is not the approved one")
    else:
        state = ledger.state()
        if state["limit_usd"] > float(approval["limit_usd"]) + 1e-9:
            problems.append(f"the ledger's limit ${state['limit_usd']} exceeds the approved cap ${approval['limit_usd']}")
        caps = approval.get("scope_limits") or {}
        for scope, limit in (state["scope_limits"] or {}).items():
            if limit > float(caps.get(scope, approval["limit_usd"])) + 1e-9:
                problems.append(f"the ledger's limit for {scope} exceeds the approved cap")
    if data.get("purpose") not in rules["purposes"] or data.get("split") != split:
        problems.append(f"the plan is not a {stage} plan on the {split} split")
    if load_protocol(data.get("dataset", "")).sha256 != freeze["protocol_sha256"]:
        problems.append("the protocol differs from the freeze record")
    if rules["complete_grid"]:
        if data.get("task_ids") != "all":
            problems.append('the plan must name "task_ids": "all"; an abridged grid is never approved')
        for key, value in REGISTERED_DESIGN.items():
            if data.get(key) != value:
                problems.append(f"the plan's {key} {data.get(key)!r} is not the registered {value!r}")
    if any(not p.get("pricing") for p in data.get("profiles", [])):
        problems.append("every profile of an approved plan must record its prices")
    if problems:
        raise NotAuthorized("; ".join(problems))
    environments = check_dataset(root, freeze, split)
    tasks = sorted(t for e in environments for t in e["difficulties"])
    if data["task_ids"] == "all":
        data = {**data, "task_ids": tasks}
    elif not set(data["task_ids"]) <= set(tasks):
        raise NotAuthorized("the plan names tasks outside the frozen split")
    if model is not None:
        profiles = [p for p in data["profiles"] if p["model_id"] == model]
        if len(profiles) != 1:
            raise NotAuthorized(f"the approved plan has no single profile for {model}")
        data = {**data, "profiles": profiles}
    return Authorization(approval=approval, stage=stage, split=split, plan=load_plan(data), plan_data=data,
                         plan_sha256=_sha(plan_bytes), issued_by=_ISSUED)
