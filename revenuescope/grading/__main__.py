"""Grade immutable runner JSONL with an explicitly supplied private context."""

import argparse
from pathlib import Path

from .io import grade_rows, read_jsonl, write_jsonl
from .context import load_environment
from .io import select_attempts
from .scorer import ArtifactError, strict_loads


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--context", help="Luc's development-only private context bundle")
    source.add_argument("--environment", action="append", help="Alp's environment directory; repeat for multiple worlds")
    parser.add_argument("--output", required=True)
    parser.add_argument("--selection", help="Predeclared JSON object: logical run_id -> selected attempt_index")
    parser.add_argument("--scope-only", action="store_true",
                        help="Defer relationship metrics while the qualifier/inference policy is unratified")
    args = parser.parse_args()
    protected = {Path(args.runs).resolve()}
    if args.context:
        protected.add(Path(args.context).resolve())
    if Path(args.output).resolve() in protected:
        parser.error("Scores must be separate from raw runs and private context")
    try:
        selection = strict_loads(Path(args.selection).read_text(encoding="utf-8")) if args.selection else None
        rows = select_attempts(read_jsonl(args.runs), selection)
        if args.context:
            contexts = [strict_loads(Path(args.context).read_text(encoding="utf-8"))]
        else:
            contexts = [load_environment(path) for path in args.environment]
        by_environment = {context["graph"]["environment_id"]: context for context in contexts}
        if len(by_environment) != len(contexts):
            raise ArtifactError("Duplicate environment context")
        scores = []
        for row in rows:
            if row["environment_id"] not in by_environment:
                raise ArtifactError(f"No context for environment {row['environment_id']}")
            scores.extend(grade_rows([row], by_environment[row["environment_id"]],
                                     score_relationships=not args.scope_only))
        write_jsonl(args.output, scores)
    except (ArtifactError, OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Grading input error: {exc}\n")
    print(f"Scored {len(scores)} attempts -> {args.output}")


if __name__ == "__main__":
    main()
