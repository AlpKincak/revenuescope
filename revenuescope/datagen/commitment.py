"""Public commitment record for a frozen confidential v0.2 root (docs/v02/CONFIDENTIALITY.md).

Reads the confidential root and the validation and reachability reports produced there. Writes a Markdown record that
contains **only aggregates**: hashes, counts, family and difficulty distributions, sizes and check outcomes. It holds
no world name, record, objective, key or seed.

    python -m revenuescope.datagen.commitment --root <confidential root> --checks <checks.json>
        --reachability <reach.json> --public-commit <sha> --output datasets/v0.2/COMMITMENT.md
        [--token-budget <token-budget.json> --freeze datasets/v0.2/freeze.json --frozen-on YYYY-MM-DD]

With ``--freeze`` it also writes the machine-readable freeze record: the two confidential hashes, the public
development set's hash, the dataset protocol's hash (search policy, cap, record format, token budgets), counts,
provenance and validation status. Tests compare the live protocol and development index against it, so neither can
change silently; a substantive change needs a new dataset version and a new commitment.
"""

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

from . import GENERATOR_VERSION


PROVENANCE = (
    "The cores, objectives and hand answers of the calibration and evaluation worlds were written by Claude models "
    "(Anthropic) acting as authoring agents in Claude Code, so their contents passed through Anthropic's API while "
    "they were written; the background records come from the seeded generator. The worlds are therefore not unseen "
    "by Anthropic, and contamination cannot be ruled out, above all for Anthropic models. Results must state this.")
VALIDATION = {
    "answer_keys": "AI-authored (Claude); the authoring agents report writing each before the reference solver ran "
                   "(not independently verifiable)",
    "deterministic_solver": "agrees with every key; the full v0.2 check suite passes on every world",
    "independent_blind_review": "not run (AI blind review of confidential worlds needs separate approval)",
    "human_domain_expert_review": "pending; stratified sample and packets prepared (docs/v02/REVIEW.md)",
    "required_wording": "automatically validated, AI-authored; human expert review pending",
}


def record(root: Path, checks: dict, reach: dict, public_commit: str, protocol=None, budget: dict | None = None) -> str:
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
             f"| Condition A | `{reach['search_policy']}`, cap {reach['rule_value']} (P-7 rule) |"]
    if protocol is not None:
        lines += [f"| Dataset protocol (SHA-256 of its configuration) | `{protocol.sha256}` |",
                  f"| Record format (A tool results, B and C prompts) | `{protocol.record_format}` |"]
    lines.append("")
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
    if checks.get("worlds") and "tables" in checks["worlds"][0]:
        lines.insert(lines.index("**Validation (deterministic, no model):**") + 2,
                     f"- tables-v1 parity: tables holding only core records: "
                     f"{sum(w['tables']['core_only'] for w in checks['worlds'])}")
    if budget is not None:
        fmt = budget["summary"]["formats"][protocol.record_format if protocol is not None else "tables-v1"]["prompts"]
        lines += ["**Prompt sizes (largest world, tables-v1, counted locally):**"]
        for counter in [c for c in budget["counters"] if c != "chars"]:
            lines.append(f"- {counter}: B {fmt['B'][counter]['max']:,}, C {fmt['C'][counter]['max']:,} tokens")
        lines.append("")
    lines += ["**Provenance:** " + PROVENANCE, ""]
    return "\n".join(lines)


def freeze_record(root: Path, checks: dict, reach: dict, public_commit: str, protocol, dev_index: dict,
                  frozen_on: str) -> dict:
    index_path = Path(root) / "index.json"
    index = json.loads(index_path.read_text())
    splits = {}
    for split in ("heldout", "pilot"):
        group = [e for e in index["environments"] if e["split"] == split]
        splits[split] = {"worlds": len(group), "tasks": sum(len(e["difficulties"]) for e in group)}
    splits["dev"] = {"worlds": len(dev_index["environments"]),
                     "tasks": sum(len(e["difficulties"]) for e in dev_index["environments"])}
    return {
        "dataset": "v0.2", "status": "frozen", "frozen_on": frozen_on,
        "confidential_index_sha256": hashlib.sha256(index_path.read_bytes()).hexdigest(),
        "confidential_dataset_hash": index["dataset_hash"],
        "development_dataset_hash": dev_index["dataset_hash"],
        "generator": {"version": GENERATOR_VERSION, "public_commit": public_commit},
        "protocol_sha256": protocol.sha256, "record_format": protocol.record_format,
        "max_retrieval_calls": protocol.max_retrieval_calls, "search_policy": protocol.policy.policy_id,
        "splits": splits,
        "validation": {**VALIDATION, "worlds_passing_checks": f"{checks['summary']['worlds_passed']}/{checks['summary']['worlds']}",
                       "longest_focused_route": reach["longest_focused_route"]},
        "provenance": PROVENANCE,
        "release_policy": "confidential until the first v0.2 report is published and either 12 months have passed or "
                          "a successor set exists (docs/RELEASES.md)",
        "change_policy": "frozen: any substantive change to worlds, keys, objectives or this protocol makes a new "
                         "dataset version with a new commitment; this record is never edited",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--checks", type=Path, required=True)
    parser.add_argument("--reachability", type=Path, required=True)
    parser.add_argument("--public-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--token-budget", type=Path, help="token_budget report of the confidential root")
    parser.add_argument("--freeze", type=Path, help="also write the machine-readable freeze record here")
    parser.add_argument("--frozen-on", help="freeze date (YYYY-MM-DD), required with --freeze")
    parser.add_argument("--dev-index", type=Path, default=Path("datasets/v0.2/index.json"))
    args = parser.parse_args(argv)
    from revenuescope.runner.protocols import load_protocol

    protocol = load_protocol("v0.2")
    checks, reach = json.loads(args.checks.read_text()), json.loads(args.reachability.read_text())
    budget = json.loads(args.token_budget.read_text()) if args.token_budget else None
    text = record(args.root, checks, reach, args.public_commit, protocol, budget)
    args.output.write_text(text, encoding="utf-8")
    if args.freeze:
        if not args.frozen_on:
            parser.error("--freeze needs --frozen-on")
        freeze = freeze_record(args.root, checks, reach, args.public_commit, protocol,
                               json.loads(args.dev_index.read_text()), args.frozen_on)
        args.freeze.write_text(json.dumps(freeze, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
