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

Nothing else is automated: an uncertain state never resolves itself. The ledger is found from the spending
authorization reference (``spend.ledger_path``), never from a path the operator types.

    python -m revenuescope.runner.recovery attempt --authorization REF --store S --batch B --run R --attempt N \\
        --decision discard --reviewer alp --note "provider dashboard shows 2 requests, both booked"
    python -m revenuescope.runner.recovery discrepancy --authorization REF --reviewer alp \\
        --note "gateway invoice confirms $0.104; adjustment booked"
"""

import argparse
import hashlib
import json
from pathlib import Path

from .attempt_store import AttemptStore
from .matched import _transcript_path, close_claim, open_claims, row_bytes
from .spend import SpendLedger, ledger_path


def resolve(store_root: Path, ledger: SpendLedger, *, batch_id: str, run_id: str, attempt: int, decision: str,
            reviewer: str, note: str) -> dict:
    if not reviewer or not note:
        raise ValueError("A reconciliation needs a reviewer and a note")
    rows = {r["attempt_index"]: r for r in AttemptStore(store_root / "attempts").attempts(run_id)}
    if decision == "discard":
        claims = open_claims(store_root, run_id, attempt)
        if attempt in rows or not claims:
            raise ValueError("Nothing to discard: the attempt is committed or has no open claim")
        partial = _transcript_path(store_root, run_id, attempt)
        moved = None
        if partial.exists():
            moved = store_root / "quarantine" / f"{hashlib.sha256(run_id.encode()).hexdigest()}-{attempt}-{claims[-1]}.json"
            moved.parent.mkdir(parents=True, exist_ok=True)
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
    return entry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    attempt = commands.add_parser("attempt", help="reconcile an uncertain attempt or preflight")
    discrepancy = commands.add_parser("discrepancy", help="resolve a billing discrepancy halt")
    for sub in (attempt, discrepancy):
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
    if args.command == "discrepancy":
        before = ledger.state()
        if not before["halted"]:
            parser.exit(2, "The ledger is not halted; nothing to resolve.\n")
        ledger.resolve_discrepancy(reviewer=args.reviewer, note=args.note)
        result = {"resolved": before["halted"], "committed_usd": ledger.state()["committed_usd"]}
    else:
        result = resolve(args.store, ledger, batch_id=args.batch, run_id=args.run, attempt=args.attempt,
                         decision=args.decision, reviewer=args.reviewer, note=args.note)
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
