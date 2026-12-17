"""Public commitment record for a frozen confidential v0.2 root (docs/v02/CONFIDENTIALITY.md).

Reads the confidential root and the validation and reachability reports produced there. Writes a Markdown record that
contains **only aggregates**: hashes, counts, family and difficulty distributions, sizes and check outcomes. It holds
no world name, record, objective, key or seed.

    python -m revenuescope.datagen.commitment --root <confidential root> --checks <checks.json>
        --reachability <reach.json> --public-commit <sha> --output datasets/v0.2/COMMITMENT.md
"""

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from . import GENERATOR_VERSION


def record(root: Path, checks: dict, reach: dict, public_commit: str) -> str:
    index_path = Path(root) / "index.json"
    index = json.loads(index_path.read_text())
    envs = [e for e in index["environments"] if e["split"] in ("pilot", "heldout")]
    lines = ["# v0.2 confidential set: commitment record", "",
             "The calibration (`pilot`) and evaluation (`heldout`) worlds are confidential (ADR-0007, P-5). This "
             "record commits to them without revealing them. At release, anyone can recompute both hashes from the "
             "released files.", "",
             "| Item | Value |", "|---|---|",
             f"| SHA-256 of the confidential `index.json` | `{hashlib.sha256(index_path.read_bytes()).hexdigest()}` |",
             f"| Dataset hash (over world manifest hashes) | `{index['dataset_hash']}` |",
             f"| Generator | `{GENERATOR_VERSION}` at public commit `{public_commit}` |",
             f"| Condition A | `{reach['search_policy']}`, cap {reach['rule_value']} (P-7 rule) |", ""]
    for split, label in (("heldout", "Evaluation"), ("pilot", "Calibration")):
        group = [e for e in envs if e["split"] == split]
        if not group:
            continue
        difficulties = Counter(d for e in group for d in e["difficulties"].values())
        families = Counter(e["family_label"] for e in group)
        sizes = [e["visible_records"] for e in group]
        lines += [f"**{label}:** {len(group)} worlds, {sum(len(e['difficulties']) for e in group)} tasks",
                  f"- families: " + ", ".join(f"{f} {n}" for f, n in sorted(families.items())),
                  f"- difficulty: " + ", ".join(f"level {d}: {n}" for d, n in sorted(difficulties.items())),
                  f"- visible records per world: min {min(sizes)}, median {int(statistics.median(sizes))}, max {max(sizes)}", ""]
    summary = checks["summary"]
    routes = [t["focused_calls"] for t in reach["tasks"] if t["split"] in ("pilot", "heldout")]
    lines += ["**Validation (deterministic, no model):**",
              f"- validation suite: {summary['worlds_passed']}/{summary['worlds']} worlds pass",
              f"- non-control tasks with an equal-dollar trap: {summary['non_control_tasks_with_equal_dollar_trap']}",
              f"- ID-order test: combined z = {summary['combined_auc_z']} (threshold |z| <= 3)",
              f"- Condition A focused routes: median {int(statistics.median(routes))}, max {max(routes)} calls "
              f"(limit 25); all derivable: {reach['passed']}",
              f"- key-blind sweep at the cap completes the relevant evidence on "
              f"{reach['selectivity_margin']['key_blind_sweep_completes_relevant_evidence']} tasks",
              "", "**Review status:** automatically validated, AI-authored; human expert review pending "
              "(docs/v02/REVIEW.md).", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--checks", type=Path, required=True)
    parser.add_argument("--reachability", type=Path, required=True)
    parser.add_argument("--public-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    text = record(args.root, json.loads(args.checks.read_text()), json.loads(args.reachability.read_text()),
                  args.public_commit)
    args.output.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
