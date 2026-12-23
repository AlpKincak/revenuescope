"""Audited manual reconciliation of an uncertain attempt state (ADR-0007 A10).

Execution halts when it cannot establish what happened to an attempt. A person then checks the provider's billing and
the store, and records one decision, which is written to the ledger (who, why, when) and to the store:

* ``discard`` — a claimed attempt has no committed row (for example the process died mid-attempt). Any partial
  transcript is moved to ``quarantine/``. The claim is closed and the attempt can run again with the same index; the
  charges already booked for the discarded work stay in the ledger.
* ``record`` — an attempt's row and transcript are committed but its producer record is missing (the process died
  between the commit and the ledger write). The reviewer confirms the artifacts are intact; the record is written
  with the reviewer's name.

A Stage 1 preflight is reconciled the same way (A11, I2): its run is ``<batch>/preflight`` with attempt 0, and only
``discard`` applies (it has no row or transcript).

A billing discrepancy (A11, I3) halts the authorization's ledger. After checking the provider's billing records, a
person records a ``resolve`` event; nothing is removed, so every settled and adjusted charge stays committed.

A request that may have been billed and has no billing evidence (A12, A13) blocks further paid requests. That includes
timeouts, dropped connections, server errors and requests a crash interrupted, which have no generation record to look
up. A person records the charge from the provider's own records (``--usd``), or accepts the booked amount
(``--accept-booked``); either is a ``verify`` event with the reviewer and note. After a crash, ``attempt`` lists the
reservations of that attempt that still need this.

A12: every recovery operation holds the same exclusive execution lock as paid execution, so it refuses while an
execution is active (``ExecutionBusy``), and an attempt reconciliation refuses a store bound to another ledger.

Nothing else is automated: an uncertain state never resolves itself. The ledger is found from the spending
authorization reference (``spend.ledger_path``), never from a path the operator types.

    python -m revenuescope.runner.recovery attempt --authorization REF --store S --batch B --run R --attempt N \\
        --decision discard --reviewer alp --note "provider dashboard shows 2 requests, both booked"
    python -m revenuescope.runner.recovery discrepancy --authorization REF --reviewer alp \\
        --note "gateway invoice confirms $0.104; adjustment booked"
    python -m revenuescope.runner.recovery billing --authorization REF --reservation RID --usd 0.0042 \\
        --reviewer alp --note "gateway dashboard generation record"
"""

import argparse
import hashlib
import json
from pathlib import Path

from .attempt_store import AttemptStore
from .matched import (
    SPEND_BINDING, ExecutionBusy, _transcript_path, close_claim, exclusive_execution, open_claims, row_bytes,
)
from .private import private_dir
from .spend import SpendLedger, ledger_path


def _held(ledger: SpendLedger):
    """The execution lock of the state directory that holds this ledger (``<state>/ledgers/<x>.jsonl``)."""
    return exclusive_execution(state=Path(ledger.path).resolve().parent.parent)


def resolve(store_root: Path, ledger: SpendLedger, *, batch_id: str, run_id: str, attempt: int, decision: str,
            reviewer: str, note: str) -> dict:
    """Reconcile one uncertain attempt or preflight, holding the execution lock (A12)."""
    if not reviewer or not note:
        raise ValueError("A reconciliation needs a reviewer and a note")
    with _held(ledger):
        binding_path = Path(store_root) / SPEND_BINDING
        binding = json.loads(binding_path.read_text(encoding="utf-8")) if binding_path.is_file() else {}
        if binding.get("ledger_id") != ledger.ledger_id or binding.get("authorization") != ledger.authorization:
            raise ValueError("This store is not bound to this spending authorization's ledger; nothing was changed")
        return _resolve(store_root, ledger, batch_id=batch_id, run_id=run_id, attempt=attempt, decision=decision,
                        reviewer=reviewer, note=note)


def _resolve(store_root: Path, ledger: SpendLedger, *, batch_id: str, run_id: str, attempt: int, decision: str,
             reviewer: str, note: str) -> dict:
    rows = {r["attempt_index"]: r for r in AttemptStore(store_root / "attempts").attempts(run_id)}
    if decision == "discard":
        claims = open_claims(store_root, run_id, attempt)
        if attempt in rows or not claims:
            raise ValueError("Nothing to discard: the attempt is committed or has no open claim")
        partial = _transcript_path(store_root, run_id, attempt)
        moved = None
        if partial.exists():
            moved = store_root / "quarantine" / f"{hashlib.sha256(run_id.encode()).hexdigest()}-{attempt}-{claims[-1]}.json"
            private_dir(moved.parent)
            partial.rename(moved)
        for n in claims:
            close_claim(store_root, run_id, attempt, n, "resolved: discard", reviewer=reviewer, note=note)
        entry = {"decision": "discard", "quarantined": None if moved is None else moved.name}
    elif decision == "record":
        row = rows.get(attempt)
        transcript = _transcript_path(store_root, run_id, attempt)
        if row is None or not transcript.is_file():
            raise ValueError("Nothing to record: the attempt's row or transcript is missing")
        if any(e["run_id"] == run_id and e["attempt_index"] == attempt for e in ledger.attempts(batch_id)):
            raise ValueError("The producer record already exists")
        ledger.record_attempt(batch_id=batch_id, run_id=run_id, attempt_index=attempt, status=row["status"],
                              raw_sha256=hashlib.sha256(row_bytes(row)).hexdigest(),
                              transcript_sha256=hashlib.sha256(transcript.read_bytes()).hexdigest(),
                              recovered_by=reviewer)
        entry = {"decision": "record"}
    else:
        raise ValueError("decision must be discard or record")
    ledger.record_resolution(batch_id=batch_id, run_id=run_id, attempt_index=attempt, reviewer=reviewer, note=note,
                             **entry)
    return {**entry, "unresolved_billing": [u["reservation"] for u in ledger.unresolved_billing(batch_id)
                                            if u["run_id"] == run_id]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    attempt = commands.add_parser("attempt", help="reconcile an uncertain attempt or preflight")
    discrepancy = commands.add_parser("discrepancy", help="resolve a billing discrepancy halt")
    billing = commands.add_parser("billing", help="record the charge of a request without billing evidence")
    billing.add_argument("--reservation", required=True, help="its reservation ID (authority status lists them)")
    charge = billing.add_mutually_exclusive_group(required=True)
    charge.add_argument("--usd", type=float, help="the charge from the provider's own records")
    charge.add_argument("--accept-booked", action="store_true", help="no provider record exists; keep the booked amount")
    for sub in (attempt, discrepancy, billing):
        sub.add_argument("--authorization", required=True, help="the spending authorization reference")
        sub.add_argument("--reviewer", required=True)
        sub.add_argument("--note", required=True)
    attempt.add_argument("--store", type=Path, required=True)
    for flag in ("--batch", "--run"):
        attempt.add_argument(flag, required=True)
    attempt.add_argument("--attempt", type=int, required=True)
    attempt.add_argument("--decision", choices=("discard", "record"), required=True)
    args = parser.parse_args(argv)
    path = ledger_path(args.authorization, simulated=False)
    if not path.is_file():
        parser.exit(2, "No ledger exists for this spending authorization.\n")
    ledger = SpendLedger.open_existing(path)
    try:
        if args.command == "attempt":
            result = resolve(args.store, ledger, batch_id=args.batch, run_id=args.run, attempt=args.attempt,
                             decision=args.decision, reviewer=args.reviewer, note=args.note)
        else:
            with _held(ledger):
                if args.command == "discrepancy":
                    before = ledger.state()
                    if not before["halted"]:
                        parser.exit(2, "The ledger is not halted; nothing to resolve.\n")
                    ledger.resolve_discrepancy(reviewer=args.reviewer, note=args.note)
                    result = {"resolved": before["halted"], "committed_usd": ledger.state()["committed_usd"]}
                else:
                    result = ledger.confirm_billing(args.reservation, provider_usd=None if args.accept_booked
                                                    else args.usd, reviewer=args.reviewer, note=args.note)
    except ExecutionBusy:
        parser.exit(2, "An execution is active (the exclusive execution lock is held); wait for it to exit. Nothing "
                       "was changed.\n")
    except ValueError as exc:
        parser.exit(2, f"{exc}\n")
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
