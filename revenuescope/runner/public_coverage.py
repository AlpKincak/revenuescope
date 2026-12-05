"""Write a condition A search-coverage report from public fixture inputs only."""

import argparse
import json
from pathlib import Path

from .attempt_store import write_immutable
from .inputs import load_public_task, load_visible_records
from .retrieval_audit import probe_public_coverage


def coverage_report(root: Path, total_tool_calls: int) -> dict:
    if type(total_tool_calls) is not int or total_tool_calls < 2:
        raise ValueError("The tool budget must allow both search and submission")
    worlds = [root / "fixtures/atlas"]
    for split in ("pilot", "heldout"):
        worlds.extend(sorted(path for path in (root / "data" / split).iterdir() if path.is_dir()))
    outcomes = []
    for world in worlds:
        records = load_visible_records(world)
        for path in sorted((world / "visible/tasks").glob("*.json")):
            task = load_public_task(world, path.stem)
            audit = probe_public_coverage(records, task.objective, max_search_calls=total_tool_calls - 1)
            outcomes.append({
                "environment_id": task.environment_id,
                "task_id": task.task_id,
                "search_calls": audit.tool_calls,
                "visible_source_count": len(records),
                "retrieved_source_count": len(audit.observed_ids),
                "missing_source_ids": list(audit.missing_by_alternative[0]),
                "tool_error": audit.tool_error,
                "complete": audit.complete,
            })
    return {
        "mode": "offline-public-retrieval-probe",
        "total_tool_call_budget": total_tool_calls,
        "reserved_submission_calls": 1,
        "complete_tasks": sum(row["complete"] for row in outcomes),
        "tasks": outcomes,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--tool-calls", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = coverage_report(args.dataset_root, args.tool_calls)
    write_immutable(args.output, (json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    print(f"Complete public coverage on {report['complete_tasks']}/{len(report['tasks'])} tasks.")


if __name__ == "__main__":
    main()
