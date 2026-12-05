"""Emit draft Atlas mock attempts as JSONL."""

import argparse
import json

from .mock import MockProvider
from .records import run_mock_attempt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mock", action="store_true", required=True)
    parser.add_argument("--batch-id", default="atlas-mock")
    parser.add_argument("--case", choices=MockProvider.CASES)
    args = parser.parse_args()
    if not args.batch_id or "/" in args.batch_id:
        parser.error("--batch-id must be a nonempty ID without slashes")
    cases = (args.case,) if args.case else MockProvider.CASES
    for case in cases:
        row = run_mock_attempt(MockProvider(case), batch_id=args.batch_id, case=case)
        print(json.dumps(row, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
