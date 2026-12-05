"""Structural equal-dollar analysis of the dataset (no model involved).

For each task, count the subsets of the task's eligible record universe that are NOT the correct
scope but sum to exactly the correct total. A nonzero count means total-only grading cannot
distinguish that wrong scope from the right one.

Usage: python3 -m revenuescope.data.equal_dollar   (writes results/analysis/equal_dollar.md)
"""

from __future__ import annotations

import sys
from itertools import combinations

from revenuescope.data import io

OUT = io.REPO_ROOT / "results" / "analysis" / "equal_dollar.md"


def analyse() -> list[dict]:
    rows = []
    for env_dir in io.discover_env_dirs():
        if "fixtures" in env_dir.parts:
            continue
        world = {r["id"]: r for r in io.load_world(env_dir)["financial_records"]}
        for tid, key in sorted(io.load_keys(env_dir).items()):
            elig, gold, total = key["eligible_record_ids"], set(key["included_canonical_ids"]), key["total_usd_cents"]
            hits = [c for n in range(len(elig) + 1) for c in combinations(elig, n)
                    if set(c) != gold and sum(world[i]["value_usd_cents"] for i in c) == total]
            rows.append({"task_id": tid, "split": tid.split("_")[0], "universe": len(elig), "count": len(hits),
                         "example": min(hits, key=len) if hits else None})
    return rows


def main() -> int:
    rows = analyse()
    lines = ["# Equal-dollar wrong scopes in the dataset (structural, no model runs)", "",
             "| task | eligible records | wrong subsets with the exact correct total | smallest example |",
             "|---|---:|---:|---|"]
    for r in rows:
        lines.append(f"| {r['task_id']} | {r['universe']} | {r['count']} | {', '.join(r['example']) if r['example'] else '—'} |")
    for split in ("pilot", "heldout"):
        sub = [r for r in rows if r["split"] == split]
        lines.append(f"\n{split}: {sum(r['count'] > 0 for r in sub)}/{len(sub)} tasks have at least one wrong scope "
                     "whose total equals the correct total.")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-2:]))
    print(OUT.relative_to(io.REPO_ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
