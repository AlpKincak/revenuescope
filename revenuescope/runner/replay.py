"""Deterministic replay of a Condition A tool trace (reproduction without a model).

Every traced call is re-executed in a fresh ``ToolEnvironment`` over the same visible records under the recorded
search policy and budgets. Each replayed call must produce the same record IDs, result digest and error, and the
accepted submission must be the same. This verifies the environment, not the model.
"""

from .search import STRICT_AND_V1, SearchPolicy
from .tools import RETRIEVAL_BUDGET, SUBMISSION_ATTEMPTS, ToolEnvironment, replay_arguments


def replay_trace(
    row: dict, visible_records, *, policy: SearchPolicy = STRICT_AND_V1,
    max_retrieval_calls: int = RETRIEVAL_BUDGET, max_submissions: int = SUBMISSION_ATTEMPTS,
    record_format: str = "json",
) -> list[str]:
    """Return every mismatch between the stored trace and a fresh replay; an empty list means identical."""
    if row.get("condition") != "A":
        return [] if not row.get("tool_trace") else ["B/C rows must not carry a tool trace"]
    env = ToolEnvironment(
        visible_records, policy=policy, max_retrieval_calls=max_retrieval_calls, max_submissions=max_submissions,
        record_format=record_format,
    )
    mismatches = []
    for entry in row["tool_trace"]:
        env.call(entry["tool_name"], replay_arguments(entry["arguments"]))
        replayed = env.trace[-1]
        for key in ("index", "tool_name", "result_record_ids", "result_digest", "error"):
            if replayed[key] != entry[key]:
                mismatches.append(f"call {entry['index']}: {key} differs on replay")
    if row["status"] == "completed" and env.submission != row["submission_parsed"]:
        mismatches.append("accepted submission differs on replay")
    if row["status"] != "completed" and env.accepted:
        mismatches.append("replay accepted a submission the run did not")
    return mismatches


def main() -> int:
    """Replay every Condition A row of a batch against the dataset: ``--raw raw.jsonl --root .``."""
    import argparse
    import json
    from pathlib import Path

    from .inputs import load_visible_records

    parser = argparse.ArgumentParser(description="Replay Condition A tool traces (no model calls).")
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--manifest", type=Path, help="batch manifest; its dataset protocol sets policy and caps")
    args = parser.parse_args()
    from .protocols import protocol_from_config
    manifest = json.loads(args.manifest.read_text(encoding="utf-8")) if args.manifest else {}
    protocol = protocol_from_config(manifest.get("dataset_protocol"))
    worlds: dict[str, list] = {}
    replayed, problems = 0, []
    for line in args.raw.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["condition"] != "A":
            continue
        env = row["environment_id"]
        if env not in worlds:
            path = args.root / "fixtures" / "atlas" if env == "dev_atlas_001" else args.root / "data" / env.split("_", 1)[0] / env
            worlds[env] = load_visible_records(path)
        problems += [f"{row['run_id']}#{row['attempt_index']}: {m}" for m in replay_trace(
            row, worlds[env], policy=protocol.policy, max_retrieval_calls=protocol.max_retrieval_calls,
            max_submissions=protocol.max_submissions, record_format=protocol.record_format)]
        replayed += 1
    print(f"replayed {replayed} Condition A attempts; {'every tool result identical' if not problems else f'{len(problems)} mismatch(es)'}")
    for problem in problems:
        print("MISMATCH", problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
