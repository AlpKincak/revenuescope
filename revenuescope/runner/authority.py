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
* ``spending_authorization`` (a reference that names this approval's one ledger), ``limit_usd`` (the aggregate cap)
  and ``scope_limits`` (a cap for **every** model of the plan, required).

Every field must match the running code and the frozen dataset. Calibration and evaluation plans must name
``"task_ids": "all"`` and the registered design (A, B, C; three repetitions).

ADR-0007 A11 (invariant I1): the approval, not the caller, determines the ledger. A spending authorization reference
appears in exactly one approval; ``open_ledger`` opens that authorization's one ledger at its canonical path
(``spend.ledger_path``) with exactly the approved aggregate and per-model limits, recording any change of the approval
as an audited ``amend`` event. No supported path accepts a ledger, a ledger path or a limit from its caller, so an
omitted option, a new output directory or a restart cannot remove or reset a limit.

ADR-0007 A12: the ledger is created only by an explicit, audited, one-time ``activate``; every execution resumes it,
and halts if its history is missing or inconsistent (``spend.LedgerHistoryMissing``).
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .inference import InferenceProfile
from .matched import MatchedPlan, load_plan
from .package import BATCH_ENTRY, runner_identity
from .protocols import load_protocol
from .spend import LedgerHistoryMissing, NotActivated, SpendLedger, history_problems, ledger_path
from .tool_client import TOOL_CALL_POLICY

ROOT = Path(__file__).resolve().parents[2]
APPROVALS = ROOT / "decisions" / "evaluation-approvals.json"
FREEZE = ROOT / "datasets" / "v0.2" / "freeze.json"
REGISTRY_SCHEMA = "revenuescope-evaluation-approvals-3"   # A10: stage, limits; A11: scope_limits required, unique refs
REGISTERED_ANALYSIS = {"resamples": 2000, "seed": 0}
REGISTERED_DESIGN = {"conditions": ["A", "B", "C"], "repetitions": 3}
STAGES = {
    "stage1": {"split": "dev", "purposes": ("verification",), "complete_grid": False},
    "calibration": {"split": "pilot", "purposes": ("calibration",), "complete_grid": True},
    "evaluation": {"split": "heldout", "purposes": ("evaluation",), "complete_grid": True},
}
APPROVAL_FIELDS = ("stage", "plan_sha256", "approved_by", "approved_on", "runner_source_sha256",
                   "batch_runner_sha256", "tool_call_policy", "grader_source_sha256", "analysis",
                   "spending_authorization", "limit_usd", "scope_limits")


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


def _amount(value) -> bool:
    return type(value) in (int, float) and 0 < value < 1e6


def approval_for(plan_bytes: bytes, approvals_path: Path = APPROVALS) -> dict:
    """The one approval of this plan file, with its spending terms validated (A11, I1): a positive aggregate cap; a
    cap for exactly the plan's models, each positive and within the aggregate; and a spending authorization reference
    that no other approval names (one reference, one ledger, one cap)."""
    registry = json.loads(Path(approvals_path).read_text(encoding="utf-8"))
    if registry.get("schema") != REGISTRY_SCHEMA:
        raise NotAuthorized("Unknown approvals registry")
    approvals = registry.get("approvals", [])
    matches = [a for a in approvals if a.get("plan_sha256") == _sha(plan_bytes)]
    if len(matches) != 1:
        raise NotAuthorized(f"The plan {_sha(plan_bytes)[:12]} has no (or more than one) approval")
    approval = matches[0]
    missing = [k for k in APPROVAL_FIELDS if approval.get(k) in (None, "", {})]
    if missing:
        raise NotAuthorized(f"The approval lacks {missing}")
    problems = []
    reference = approval["spending_authorization"]
    if not isinstance(reference, str) or sum(1 for a in approvals if a.get("spending_authorization") == reference) != 1:
        problems.append("the spending authorization reference must be a string named by exactly one approval")
    if not _amount(approval["limit_usd"]):
        problems.append("the approved aggregate cap must be a positive amount")
    models = {p.get("model_id") for p in json.loads(plan_bytes).get("profiles", [])}
    scopes = approval["scope_limits"]
    if not isinstance(scopes, dict) or set(scopes) != models:
        problems.append(f"the approval must set a cap for exactly the plan's models {sorted(models)}")
    elif any(not _amount(v) or (_amount(approval["limit_usd"]) and v > approval["limit_usd"]) for v in scopes.values()):
        problems.append("every per-model cap must be a positive amount within the aggregate cap")
    if problems:
        raise NotAuthorized("; ".join(problems))
    return approval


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
    simulated: bool = False          # every profile of the approved plan is a simulated (.invalid) endpoint
    issued_by: object = None

    def valid_for(self, plan: MatchedPlan) -> bool:
        return self.issued_by is _ISSUED and self.plan is plan

    @property
    def reference(self) -> str:
        return self.approval["spending_authorization"]

    @property
    def ledger_path(self) -> Path:
        return ledger_path(self.reference, simulated=self.simulated)


def _approval_record(auth: Authorization) -> dict:
    return {"stage": auth.stage, "plan_sha256": auth.plan_sha256, "approved_by": auth.approval["approved_by"],
            "approved_on": auth.approval["approved_on"],
            "entry_sha256": _sha(json.dumps(auth.approval, sort_keys=True).encode("utf-8"))}


ACTIVATE_HINT = "activate it once with: python -m revenuescope.runner.authority activate --plan PLAN"


def open_ledger(auth: Authorization) -> SpendLedger:
    """Resume the authorization's one activated ledger, with exactly the approved limits (A11, A12). Called only by the
    execution paths, under the exclusive execution lock. Never creates a ledger."""
    if auth.issued_by is not _ISSUED:
        raise NotAuthorized("only an authorization issued by authorize() opens a ledger")
    try:
        return SpendLedger.for_approval(auth.ledger_path, authorization=auth.reference,
                                        limit_usd=auth.approval["limit_usd"],
                                        scope_limits=auth.approval["scope_limits"], approval=_approval_record(auth))
    except NotActivated:
        raise NotAuthorized(f"the spending authorization {auth.reference!r} is not activated; {ACTIVATE_HINT}") from None


def activate(plan_path: Path, root: Path, *, activated_by: str, note: str, approvals_path: Path = APPROVALS,
             freeze: dict | None = None, split: str | None = None) -> SpendLedger:
    """The explicit, audited, one-time activation of an approval's ledger (A12), under the exclusive execution lock."""
    from .matched import exclusive_execution
    auth = authorize(plan_path, root, approvals_path=approvals_path, freeze=freeze, split=split)
    with exclusive_execution(simulated=auth.simulated):
        return SpendLedger.activate(auth.ledger_path, authorization=auth.reference,
                                    limit_usd=auth.approval["limit_usd"], scope_limits=auth.approval["scope_limits"],
                                    approval=_approval_record(auth), activated_by=activated_by, note=note)


def existing_ledger(auth: Authorization) -> SpendLedger:
    """The authorization's ledger for verification; never creates one, and refuses a missing or inconsistent history
    (A12)."""
    try:
        problems = history_problems(auth.ledger_path)
    except NotActivated:
        raise NotAuthorized(f"the spending authorization {auth.reference!r} is not activated") from None
    if problems:
        raise LedgerHistoryMissing("the spending ledger's history is missing or inconsistent: " + "; ".join(problems))
    ledger = SpendLedger.open_existing(auth.ledger_path)
    if ledger.authorization != auth.reference:
        raise NotAuthorized("the ledger at the authorization's path belongs to another authorization")
    return ledger


def ledger_status(auth: Authorization) -> dict:
    """Read-only: activation, history and state of the approval's ledger (for ``status`` and the Stage 1 CLI)."""
    try:
        problems = history_problems(auth.ledger_path)
    except NotActivated:
        return {"activated": False, "ledger": str(auth.ledger_path)}
    if problems:
        return {"activated": True, "ledger": str(auth.ledger_path), "history_problems": problems}
    ledger = SpendLedger.open_existing(auth.ledger_path)
    return {"activated": True, "ledger": str(auth.ledger_path), "state": ledger.state(),
            "unverified_responses": ledger.unverified_responses()}


def authorize(plan_path: Path, root: Path, *, approvals_path: Path = APPROVALS, freeze: dict | None = None,
              split: str | None = None, model: str | None = None) -> Authorization:
    """Validate the approved plan, stage, runner, policies, grader, analysis, spending terms and dataset; return the
    plan to execute. ``model`` selects one model's sub-plan, derived deterministically from the approved bytes (Stage 1
    runs one batch per model). ``freeze`` and ``split`` override the stage's frozen split only in tests (public
    stand-ins). The ledger is not the caller's: ``open_ledger`` derives it from the approval."""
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
    simulated = all(InferenceProfile.from_dict(p).simulated for p in data["profiles"])
    if model is not None:
        profiles = [p for p in data["profiles"] if p["model_id"] == model]
        if len(profiles) != 1:
            raise NotAuthorized(f"the approved plan has no single profile for {model}")
        data = {**data, "profiles": profiles}
    return Authorization(approval=approval, stage=stage, split=split, plan=load_plan(data), plan_data=data,
                         plan_sha256=_sha(plan_bytes), simulated=simulated, issued_by=_ISSUED)


def template(plan_path: Path, *, stage: str, authorization: str, approved_by: str, approved_on: str,
             limit_usd: float, scope_limits: dict[str, float]) -> dict:
    """An approval entry for this plan file and the running code (never written; added to the registry only by an
    approved change). It is validated as ``approval_for`` would validate it."""
    plan_bytes = Path(plan_path).read_bytes()
    entry = {"stage": stage, "plan_path": str(plan_path), "plan_sha256": _sha(plan_bytes), "approved_by": approved_by,
             "approved_on": approved_on, "runner_source_sha256": runner_identity(),
             "batch_runner_sha256": runner_identity(BATCH_ENTRY), "tool_call_policy": TOOL_CALL_POLICY,
             "grader_source_sha256": grader_identity(), "analysis": dict(REGISTERED_ANALYSIS),
             "spending_authorization": authorization, "limit_usd": limit_usd, "scope_limits": scope_limits}
    if stage not in STAGES:
        raise NotAuthorized(f"Unknown stage {stage!r}")
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "registry.json"
        probe.write_text(json.dumps({"schema": REGISTRY_SCHEMA, "approvals": [entry]}), encoding="utf-8")
        approval_for(plan_bytes, probe)
    return entry


def main(argv: list[str] | None = None) -> int:
    """``template`` prints an approval entry to add by an approved change; ``activate`` creates the approval's ledger
    once (A12); ``status`` shows a plan's approval and the state of its ledger (read-only; nothing is sent)."""
    import argparse
    parser = argparse.ArgumentParser(description=main.__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    tpl = commands.add_parser("template")
    tpl.add_argument("--plan", type=Path, required=True)
    tpl.add_argument("--stage", choices=sorted(STAGES), required=True)
    tpl.add_argument("--authorization", required=True)
    tpl.add_argument("--approved-by", required=True)
    tpl.add_argument("--approved-on", required=True)
    tpl.add_argument("--limit-usd", type=float, required=True)
    tpl.add_argument("--scope", action="append", default=[], metavar="MODEL=USD", required=True)
    status = commands.add_parser("status")
    status.add_argument("--plan", type=Path, required=True)
    status.add_argument("--root", type=Path, default=ROOT / "datasets" / "v0.2")
    act = commands.add_parser("activate")
    act.add_argument("--plan", type=Path, required=True)
    act.add_argument("--root", type=Path, default=ROOT / "datasets" / "v0.2")
    act.add_argument("--operator", required=True)
    act.add_argument("--note", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "template":
            scopes = {k: float(v) for k, v in (item.split("=", 1) for item in args.scope)}
            print(json.dumps(template(args.plan, stage=args.stage, authorization=args.authorization,
                                      approved_by=args.approved_by, approved_on=args.approved_on,
                                      limit_usd=args.limit_usd, scope_limits=scopes), indent=2, sort_keys=True))
        elif args.command == "activate":
            ledger = activate(args.plan, args.root, activated_by=args.operator, note=args.note)
            print(json.dumps({"activated": True, "ledger": str(ledger.path), "ledger_id": ledger.ledger_id},
                             indent=2, sort_keys=True))
        else:
            auth = authorize(args.plan, args.root)
            print(json.dumps({"stage": auth.stage, "spending_authorization": auth.reference,
                              "limit_usd": auth.approval["limit_usd"], "scope_limits": auth.approval["scope_limits"],
                              **ledger_status(auth)}, indent=2, sort_keys=True))
    except (NotAuthorized, ValueError, LedgerHistoryMissing) as exc:
        parser.exit(2, f"{exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
