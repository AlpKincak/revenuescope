"""The one authoritative paid execution path (ADR-0007 A10).

    execute(plan_path, root, batch_id=..., store_root=..., ledger=..., transport_factory=..., git_commit=...)

* **Authorization first.** ``authority.authorize`` validates the approved plan bytes, stage, runner, policies, grader,
  analysis settings, frozen dataset and the presented ledger, and returns the plan derived from the approved bytes.
  Nothing a caller passes can replace the grid.
* **Billing before activity.** ``reconcile`` (optional) books provider-reported charges into the ledger before any
  new request; a discrepancy halts the ledger and therefore this execution.
* **One loop.** The batch then runs through the single execution loop (``matched._run_batch``): one exclusive execution lock, a persisted schedule
  and ledger binding, claims before requests, transcript before row, producer evidence in the ledger, and a halt on
  any uncertain state.

Paid inference is local only. Managed (Valkyrie) execution against a real provider is disabled at every entry point.
"""

from pathlib import Path

from .authority import APPROVALS, Authorization, authorize
from .matched import _run_batch, prepare_batch
from .spend import LedgerHalted, SpendLedger


def binding_for(auth: Authorization, model: str | None) -> dict:
    return {"stage": auth.stage, "plan_sha256": auth.plan_sha256, "model": model}


def execute(plan_path: Path, root: Path, *, batch_id: str, store_root: Path, ledger: SpendLedger, transport_factory,
            git_commit: str, approvals_path: Path = APPROVALS, freeze: dict | None = None, split: str | None = None,
            model: str | None = None, created_at: str | None = None, reconcile=None) -> dict:
    """Authorize, reconcile known charges, then run (or resume) the approved batch."""
    auth = authorize(plan_path, root, ledger=ledger, approvals_path=approvals_path, freeze=freeze, split=split,
                     model=model)
    if reconcile is not None:
        reconcile(ledger)
    if ledger.state()["halted"]:
        raise LedgerHalted("The spending ledger is halted by a billing discrepancy; resolve it before any paid activity")
    return _run_batch(auth.plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit, ledger=ledger,
                      transport_factory=transport_factory, created_at=created_at, binding=binding_for(auth, model),
                      authorization=auth)


def prepare(plan_path: Path, root: Path, *, batch_id: str, store_root: Path, ledger: SpendLedger, git_commit: str,
            approvals_path: Path = APPROVALS, freeze: dict | None = None, split: str | None = None,
            model: str | None = None, created_at: str | None = None) -> Authorization:
    """Authorize and persist the schedule and ledger binding without sending anything (Stage 1 does this before its
    preflight, so every scheduled cell is visible even if the preflight is refused)."""
    auth = authorize(plan_path, root, ledger=ledger, approvals_path=approvals_path, freeze=freeze, split=split,
                     model=model)
    prepare_batch(auth.plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit, ledger=ledger,
                  created_at=created_at, binding=binding_for(auth, model))
    return auth
