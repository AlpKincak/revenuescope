"""The one authoritative paid execution path (ADR-0007 A10, A11).

    execute(plan_path, root, batch_id=..., store_root=..., transport_factory=..., git_commit=...)

* **Authorization first.** ``authority.authorize`` validates the approved plan bytes, stage, runner, policies, grader,
  analysis settings, spending terms and frozen dataset, and returns the plan derived from the approved bytes. Nothing a
  caller passes can replace the grid.
* **The approval's ledger (A11, I1).** Under the exclusive execution lock, ``authority.open_ledger`` opens the spending
  authorization's one ledger with exactly the approved aggregate and per-model limits. No caller supplies a ledger, a
  ledger path or a limit, so every batch, output directory and restart under one approval spends against one cap.
* **Billing before activity (I3, A12).** ``reconcile`` (optional) books provider-reported charges into the ledger
  before any new request; a discrepancy halts the ledger and therefore this execution. Every earlier request under the
  authorization that may have been billed must then have billing evidence; otherwise ``BillingUnresolved`` and nothing
  is sent. An uncertain attempt in this batch's store is reported first (``UncertainState``).
* **One loop (I2).** The batch then runs through the single execution loop (``matched._run_batch``): a persisted
  schedule and ledger binding, claims before requests, transcript before row, producer evidence in the ledger, and a
  halt on any uncertain state.

Paid inference is local only. Managed (Valkyrie) execution against a real provider is disabled at every entry point.
"""

from pathlib import Path

from .authority import APPROVALS, Authorization, authorize, open_ledger
from .matched import _run_batch, check_store, exclusive_execution, prepare_batch
from .spend import BillingUnresolved, LedgerHalted, SpendLedger


def require_billing_resolved(ledger: SpendLedger) -> None:
    """No further paid request while the ledger is halted or any request that may have been billed lacks billing
    evidence (A12, A13)."""
    if ledger.state()["halted"]:
        raise LedgerHalted("The spending ledger is halted by a billing discrepancy; resolve it before any paid activity")
    pending = ledger.unresolved_billing()
    if pending:
        listed = ", ".join(f"{u['reservation']} ({u['outcome']})" for u in pending[:5])
        raise BillingUnresolved(f"{len(pending)} request(s) that may have been billed have no verified provider charge: "
                                f"{listed}; reconcile them from provider records or record an audited decision "
                                "(python -m revenuescope.runner.recovery billing) before any further paid request")


def binding_for(auth: Authorization, model: str | None) -> dict:
    return {"stage": auth.stage, "plan_sha256": auth.plan_sha256, "model": model}


def execute(plan_path: Path, root: Path, *, batch_id: str, store_root: Path, transport_factory, git_commit: str,
            approvals_path: Path = APPROVALS, freeze: dict | None = None, split: str | None = None,
            model: str | None = None, created_at: str | None = None, reconcile=None) -> dict:
    """Authorize, open the approval's ledger, reconcile known charges, then run (or resume) the approved batch."""
    auth = authorize(plan_path, root, approvals_path=approvals_path, freeze=freeze, split=split, model=model)
    with exclusive_execution(simulated=auth.simulated):
        ledger = open_ledger(auth)
        if reconcile is not None:
            reconcile(ledger)
        check_store(store_root, auth.plan, batch_id, ledger)
        require_billing_resolved(ledger)
        return _run_batch(auth.plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit,
                          ledger=ledger, transport_factory=transport_factory, created_at=created_at,
                          binding=binding_for(auth, model), authorization=auth)


def prepare(plan_path: Path, root: Path, *, batch_id: str, store_root: Path, git_commit: str,
            approvals_path: Path = APPROVALS, freeze: dict | None = None, split: str | None = None,
            model: str | None = None, created_at: str | None = None) -> tuple[Authorization, SpendLedger]:
    """Authorize and persist the schedule and ledger binding without sending anything (Stage 1 does this before its
    preflight, so every scheduled cell is visible even if the preflight is refused). Callers hold the execution lock
    across this and the requests that follow it."""
    auth = authorize(plan_path, root, approvals_path=approvals_path, freeze=freeze, split=split, model=model)
    with exclusive_execution(simulated=auth.simulated):
        ledger = open_ledger(auth)
        prepare_batch(auth.plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit, ledger=ledger,
                      created_at=created_at, binding=binding_for(auth, model))
    return auth, ledger
