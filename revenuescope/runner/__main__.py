"""Emit Atlas mock attempts or preview a B/C run plan."""

import argparse
import json
import os
from pathlib import Path

from .live_smoke import run_live_smoke
from .mock import MockProvider
from .mock_batch_cli import run_fixture_batch
from .plan import preview_plan
from .records import run_mock_attempt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--mock", action="store_true")
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--mock-batch", action="store_true")
    mode.add_argument("--live-smoke", action="store_true")
    parser.add_argument("--batch-id")
    parser.add_argument("--case", choices=MockProvider.CASES)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--split", choices=("dev", "pilot", "heldout"))
    parser.add_argument("--conditions")
    parser.add_argument("--dataset-root", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--approve-live", action="store_true")
    parser.add_argument("--dataset-commit")
    parser.add_argument("--approved-request-ceiling-cents", type=int)
    parser.add_argument("--continue-with-scores", type=Path)
    args = parser.parse_args()

    if not args.live_smoke and any((
        args.approve_live, args.dataset_commit is not None,
        args.approved_request_ceiling_cents is not None,
        args.continue_with_scores is not None,
    )):
        parser.error("Live approval options are for --live-smoke")
    if args.dry_run or args.mock_batch or args.live_smoke:
        if args.case is not None:
            parser.error("--case is for --mock")
        if args.config is None or args.split is None or args.conditions is None:
            parser.error("Batch modes require --config, --split, and --conditions")
        if args.dry_run and any(
            value is not None for value in (args.dataset_root, args.seed, args.batch_id)
        ):
            parser.error("--dataset-root, --seed, and --batch-id are not used by --dry-run")
        if args.mock_batch and (args.dataset_root is None or not args.batch_id):
            parser.error("--mock-batch requires --dataset-root and a nonempty --batch-id")
        if args.live_smoke and (
            args.dataset_root is None or not args.batch_id or not args.dataset_commit
            or args.approved_request_ceiling_cents is None or not args.approve_live
            or args.seed is not None
        ):
            parser.error(
                "--live-smoke requires --dataset-root, --batch-id, --dataset-commit, "
                "--approved-request-ceiling-cents and --approve-live; the seed comes from the config"
            )
        if args.live_smoke:
            base_url = os.environ.get("REVENUESCOPE_PROVIDER_BASE_URL")
            api_key = os.environ.get("OPENAI_API_KEY")
            if not base_url or not api_key:
                parser.error("--live-smoke requires REVENUESCOPE_PROVIDER_BASE_URL and OPENAI_API_KEY")
        try:
            plan = preview_plan(args.config, split=args.split, condition_list=args.conditions)
            if args.mock_batch:
                output = run_fixture_batch(
                    plan, root=args.dataset_root, batch_id=args.batch_id, seed=args.seed or 0,
                )
            elif args.live_smoke:
                output = run_live_smoke(
                    plan, root=args.dataset_root, batch_id=args.batch_id, dataset_commit=args.dataset_commit,
                    request_ceiling_cents=args.approved_request_ceiling_cents,
                    base_url=base_url, api_key=api_key, smoke_scores=args.continue_with_scores,
                )
            else:
                output = plan
        except ModuleNotFoundError as exc:
            if exc.name not in ("revenuescope.data", "revenuescope.data.io"):
                raise
            parser.error("--mock-batch requires Alp's shared data loaders in this checkout")
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(output, indent=2, sort_keys=True, allow_nan=False))
        return

    if any(value is not None for value in (
        args.config, args.split, args.conditions, args.dataset_root, args.seed,
    )):
        parser.error("Batch options are for --dry-run or --mock-batch")
    batch_id = "atlas-mock" if args.batch_id is None else args.batch_id
    if not batch_id or "/" in batch_id:
        parser.error("--batch-id must be a nonempty ID without slashes")
    cases = (args.case,) if args.case else MockProvider.CASES
    for case in cases:
        row = run_mock_attempt(MockProvider(case), batch_id=batch_id, case=case)
        print(json.dumps(row, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
