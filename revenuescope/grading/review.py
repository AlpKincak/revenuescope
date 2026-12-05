"""Compare a previously saved blind team review with private keys, offline."""

import argparse
from pathlib import Path

from .context import load_environment
from .scorer import digest, stable_json, strict_loads


def compare(review, environment_dirs):
    answers = {row["task_id"]: row for row in review["tasks"]}
    results = []
    for path in environment_dirs:
        bundle = load_environment(path)
        aliases = {row["local_id"]: row["canonical_id"] for row in bundle["id_map"]["mappings"]}
        for key in bundle["keys"]:
            if key["task_id"] not in answers:
                continue
            answer = answers[key["task_id"]]
            prediction = sorted({aliases[rid] for rid in answer["included_record_ids"]})
            results.append(dict(task_id=key["task_id"], selected_ids=prediction,
                                submitted_cents=answer["total_usd_cents"],
                                scope_agrees=prediction == key["included_canonical_ids"],
                                amount_agrees=answer["total_usd_cents"] == key["total_usd_cents"]))
    if {row["task_id"] for row in results} != set(answers):
        raise ValueError("Not all independently reviewed tasks were compared exactly once")
    return dict(review_hash=digest(review), compared_tasks=len(results),
                all_agree=all(row["scope_agrees"] and row["amount_agrees"] for row in results),
                tasks=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", required=True)
    parser.add_argument("--environment", action="append", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = compare(strict_loads(Path(args.review).read_text(encoding="utf-8")), args.environment)
    with Path(args.output).open("x", encoding="utf-8") as stream:
        stream.write(stable_json(result) + "\n")
    print(f"Compared {result['compared_tasks']} tasks; all_agree={result['all_agree']}")
    if not result["all_agree"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
