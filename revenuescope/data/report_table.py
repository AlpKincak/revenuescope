"""Format Luc's aggregate results CSV into the REPORT.md §6 table (presentation only).

Input: the grader's ``environment-metrics.csv`` with columns
``batch,model,condition,environment,metric,mean,n,observed_total`` (one row per environment × metric).
This computes NO new metric. It only pools environments into splits (pilot / heldout, from the
environment_id prefix) as an n-weighted mean, i.e. the mean over all runs that have a value, and prints
n and observed runs next to every number so invalid outputs stay visible.

Usage::

    python3 -m revenuescope.data.report_table path/to/environment-metrics.csv [--metrics exact_scope,...]
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict


def pool(rows: list[dict[str, str]]) -> tuple[dict, dict, list[str]]:
    """(model, split, condition) -> metric -> [sum(mean*n), sum(n)], observed runs per group, metric order."""
    acc: dict = defaultdict(lambda: defaultdict(lambda: [0.0, 0]))
    observed: dict = defaultdict(dict)
    metrics: list[str] = []
    for r in rows:
        split = r["environment"].split("_")[0]
        key = (r["model"], split, r["condition"])
        if r["metric"] not in metrics:
            metrics.append(r["metric"])
        n = int(r["n"] or 0)
        if n and r["mean"] not in ("", "null", "None", "nan"):
            acc[key][r["metric"]][0] += float(r["mean"]) * n
            acc[key][r["metric"]][1] += n
        else:
            acc[key][r["metric"]]  # register the metric with n = 0
        observed[key][r["environment"]] = int(r["observed_total"] or 0)
    return acc, {k: sum(v.values()) for k, v in observed.items()}, metrics


def render(rows: list[dict[str, str]], only: list[str] | None = None) -> str:
    acc, observed, metrics = pool(rows)
    metrics = [m for m in metrics if not only or m in only]
    head = "| model | split | condition | observed runs | " + " | ".join(metrics) + " |"
    lines = [head, "|" + "---|" * (4 + len(metrics))]
    for (model, split, cond) in sorted(acc):
        cells = []
        for m in metrics:
            total, n = acc[(model, split, cond)].get(m, [0.0, 0])
            cells.append(f"{total / n:.2f} (n={n})" if n else f"— (n=0)")
        lines.append(f"| {model} | {split} | {cond} | {observed[(model, split, cond)]} | " + " | ".join(cells) + " |")
    lines.append("")
    lines.append("Means pool environments within a split, weighted by n (runs with a value). n < observed runs means "
                 "some runs had no value (e.g. invalid output). Source: Luc's grader CSV; no metric recomputed here.")
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv_path")
    ap.add_argument("--metrics", default=None, help="comma-separated subset, in this order")
    args = ap.parse_args()
    with open(args.csv_path, newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    print(render(rows, args.metrics.split(",") if args.metrics else None), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
