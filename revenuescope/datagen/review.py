"""Independent-review materials for v0.2 (docs/v02/REVIEW.md): a seeded stratified sample and blind review packets.

Gold-aware tooling, like the checks: it reads keys to tag tasks and to write the sealed part of each packet. It is
never imported by model-facing code. Run it only inside the confidential store; its output stays there.

Sample (P-9): ``per_family`` evaluation tasks from each family F1-F5, each from a different world; every difficulty
level present; every rule feature below present at least once. Drawn by seeded rejection sampling, so the same seed
always gives the same sample; the seed and the draw are recorded in ``SAMPLE.md`` before any review starts.

Rule features: from each task's rule and its first sufficient evidence set, ``contracting_party``,
``reseller_channel``, ``creation_date``, ``amendment``, ``rename_or_duplicate`` and ``minority_stake``; from the world's
hand-authored core (decoys every task of the world shares), ``franchise`` (a franchise agreement); and
``crm_hierarchy`` when the evidence set includes a CRM account's parent link. Stale CRM hierarchies (F5) are covered by
the family stratum.

Packet per task (``<out>/<task_id>/``):
* ``TASK.md``: the objective exactly as models receive it, and the reviewer's steps;
* ``records/``: the world's visible records, one CSV per tables-v1 table, plus ``records.json`` (tables-v1, exact);
* ``facts/``: the Condition C facts as CSV per group, for the second, optional pass;
* ``ANSWER_FORM.md``: the blind answer form;
* ``sealed/KEY.md``: the AI-authored key with visible IDs and its provenance; to be opened only after the blind
  answer is recorded.

    python -m revenuescope.datagen.review --root <store> --seed <int> --out <store>/review/practitioner-v0.2
"""

import argparse
import csv
import json
import random
import sys
from collections import Counter
from pathlib import Path

from revenuescope.data import io
from revenuescope.runner.encoding import fact_tables, record_tables, render_tables

FEATURES = ("contracting_party", "reseller_channel", "creation_date", "amendment", "rename_or_duplicate",
            "minority_stake", "franchise", "crm_hierarchy")


def _walk(expr: dict):
    (op, arg), = expr.items()
    yield op, arg
    if op in ("all", "any"):
        for item in arg:
            yield from _walk(item)
    elif op == "not":
        yield from _walk(arg)


def _env_dirs(root: Path, split: str) -> list[Path]:
    base = Path(root) / "data" / split
    return sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def task_features(env_dir: Path, task_id: str) -> set[str]:
    key = io.load_keys(env_dir)[task_id]
    visible = {r["record_id"]: r for app in io.APPS for r in io.load_visible(env_dir)[app]}
    ops = list(_walk(key["rule_spec"]["predicate"]))
    evidence = [visible[i] for i in key["sufficient_evidence_sets"][0] if i in visible] if key["sufficient_evidence_sets"] else []
    types = {r["record_type"] for r in evidence}
    tags = set()
    if any(op == "in_scope" and arg.get("role") == "contracting_party" for op, arg in ops):
        tags.add("contracting_party")
    if any(op == "channel" for op, _ in ops):
        tags.add("reseller_channel")
    if any(isinstance(arg, dict) and arg.get("as_of") == "created_date" for _, arg in ops):
        tags.add("creation_date")
    if "amendment" in types or "amendment" in key["rule_spec"].get("record_types", []):
        tags.add("amendment")
    if "name_change_notice" in types or any(r["record_type"] == "legal_entity" and r["fields"].get("other_crm_accounts")
                                            for r in evidence):
        tags.add("rename_or_duplicate")

    def stakes(r):
        if r["record_type"] == "corporate_transaction":
            yield r["fields"].get("percent")
        if r["record_type"] == "ownership_register":
            for holding in r["fields"].get("holdings") or []:
                if isinstance(holding, dict):
                    yield holding.get("percent")

    if any(isinstance(p, (int, float)) and p < 50 for r in evidence for p in stakes(r)):
        tags.add("minority_stake")
    origin = io.read_json(Path(env_dir) / "private" / "generation.json")["origin"]
    core = [r for rid, r in visible.items() if origin.get(rid) == "core"]
    if "franchise_agreement" in types or any(r["record_type"] == "franchise_agreement" for r in core):
        tags.add("franchise")
    if any(r["record_type"] == "account" and r["fields"].get("parent_account") for r in evidence):
        tags.add("crm_hierarchy")
    return tags


def candidates(root: Path, split: str = "heldout") -> list[dict]:
    out = []
    for env in _env_dirs(root, split):
        family = io.read_json(env / "manifest.json")["generator"]["family_label"]
        for task in io.load_public_tasks(env):
            out.append({"task_id": task["task_id"], "world": env.name, "family": family,
                        "difficulty": task["difficulty"], "features": sorted(task_features(env, task["task_id"]))})
    return out


def draw_sample(pool: list[dict], seed: int, per_family: int = 3, max_tries: int = 100_000) -> tuple[list[dict], int]:
    """Seeded rejection sampling under the P-9 constraints. Returns the sample and the accepted try number."""
    rng = random.Random(seed)
    families = sorted({c["family"] for c in pool})
    levels = sorted({c["difficulty"] for c in pool})
    reachable = {f for c in pool for f in c["features"]}
    for attempt in range(1, max_tries + 1):
        sample = []
        for family in families:
            worlds = sorted({c["world"] for c in pool if c["family"] == family})
            for world in rng.sample(worlds, per_family):
                sample.append(rng.choice(sorted((c for c in pool if c["world"] == world), key=lambda c: c["task_id"])))
        if {c["difficulty"] for c in sample} == set(levels) and reachable <= {f for c in sample for f in c["features"]}:
            return sorted(sample, key=lambda c: c["task_id"]), attempt
    raise ValueError("No sample met the constraints; record the failure and revisit the design")


def _cell(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def _write_csv(path: Path, columns: list[str], rows: list[list]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(columns)
        writer.writerows([[_cell(v) for v in row] for row in rows])


ANSWER_FORM = """# Blind answer form: {task_id}

Fill this in **before** opening `sealed/`. Use only `TASK.md` and `records/` (then, optionally, `facts/`).

- Reviewer identifier: ____
- Started / finished (time): ____ / ____
- Included financial records (visible IDs, one per line):

- Total (USD, exact cents): ____
- Evidence records you relied on (visible IDs):

- Relationships that decide inclusion or exclusion (source, relation, target, dates, supporting IDs):

- Ambiguities or alternative defensible answers (with the records involved):

- Confidence (low / medium / high): ____

After you have recorded the above, open `sealed/KEY.md` and add:

- Agreement with the key on record membership (yes / no / partly): ____ Why: ____
- Realism of the records and corporate structure (1-5): ____
- Clarity of the wording (1-5): ____
- Does the key's scope match professional judgment (yes / no / depends)? Reason: ____
"""

TASK_TEXT = """# Task {task_id}

## Objective (exactly as models receive it)

{objective}

## Steps

1. Read the objective. Solve it from `records/` (one CSV per table; `records.json` holds the same records exactly).
   A cell holding `null` is a recorded empty value; a column a record lacks is not in its table.
2. Record your answer in `ANSWER_FORM.md`. Do not open `sealed/` yet.
3. Optionally, check your answer against `facts/` (the resolved facts models get in Condition C).
4. Open `sealed/KEY.md` and complete the second part of the form.

The world is fictional. Do not upload these files anywhere or paste them into any AI tool.
"""


def write_packet(root: Path, task_id: str, out: Path) -> None:
    world = task_id.rsplit("_t", 1)[0]
    env = next(e for split in ("heldout", "pilot", "dev") for e in _env_dirs(root, split) if e.name == world)
    task = next(t for t in io.load_public_tasks(env) if t["task_id"] == task_id)
    key = io.load_keys(env)[task_id]
    visible = [r for app in io.APPS for r in io.load_visible(env)[app]]
    id_map = io.load_id_map(env)["mappings"]
    aliases: dict[str, list[str]] = {}
    for m in sorted(id_map, key=lambda m: m["local_id"]):
        aliases.setdefault(m["canonical_id"], []).append(m["local_id"])
    names = {e["id"]: e["name"] for e in io.load_world(env)["entities"]}
    packet = out / task_id
    (packet / "sealed").mkdir(parents=True, exist_ok=True)
    (packet / "TASK.md").write_text(TASK_TEXT.format(task_id=task_id, objective=task["objective"]), encoding="utf-8")
    (packet / "ANSWER_FORM.md").write_text(ANSWER_FORM.format(task_id=task_id), encoding="utf-8")
    tables = record_tables(visible)
    (packet / "records").mkdir(exist_ok=True)
    (packet / "records" / "records.json").write_text(render_tables(tables) + "\n", encoding="utf-8")
    for n, table in enumerate(tables, 1):
        _write_csv(packet / "records" / f"{n:02d}_{table['app']}_{table['record_type']}.csv", table["columns"],
                   table["rows"])
    facts = io.load_oracle_facts(env)
    for group in ("entities", "identity_mappings", "financial_records", "relationships"):
        for n, table in enumerate(fact_tables(facts[group]), 1):
            _write_csv(packet / "facts" / f"{group}_{n}.csv", table["columns"], table["rows"])

    def show(cid: str) -> str:
        label = names.get(cid, "")
        return f"{', '.join(aliases.get(cid, [cid]))}" + (f" ({label})" if label else "")

    lines = [f"# Sealed key: {task_id}", "", "**Open only after the blind answer is recorded.**", "",
             f"- Provenance: {json.dumps(key['hand_check'], ensure_ascii=False)}",
             f"- Total: {key['total_usd_cents'] / 100:,.2f} USD ({key['total_usd_cents']} cents)", "",
             "## Included financial records (all visible aliases)", ""]
    lines += [f"- {show(cid)}" for cid in key["included_canonical_ids"]]
    lines += ["", "## Relationships the answer depends on", ""]
    for group in key["required_relationship_groups"]:
        lines.append(f"- {group['requirement_id']}: {group['description']}")
    lines += ["", "## One sufficient evidence set (visible IDs)", "", ", ".join(key["sufficient_evidence_sets"][0])
              if key["sufficient_evidence_sets"] else "(none)", "", "## Rationale", "", str(key.get("rationale", "")), ""]
    (packet / "sealed" / "KEY.md").write_text("\n".join(lines), encoding="utf-8")


def sample_record(sample: list[dict], seed: int, attempt: int, pool: list[dict]) -> str:
    lines = ["# Stratified practitioner sample (v0.2 evaluation tasks)", "",
             f"- Seed: {seed}; accepted on try {attempt} of seeded rejection sampling (revenuescope.datagen.review).",
             f"- Pool: {len(pool)} evaluation tasks; sample: {len(sample)} tasks.",
             "- Constraints: 3 tasks per family, each from a different world; every difficulty level; every rule "
             "feature at least once.", "", "| Task | Family | Difficulty | Features |", "|---|---|---|---|"]
    lines += [f"| {c['task_id']} | {c['family']} | {c['difficulty']} | {', '.join(c['features']) or '-'} |"
              for c in sample]
    feats = Counter(f for c in sample for f in c["features"])
    lines += ["", "Feature coverage: " + ", ".join(f"{f} {feats.get(f, 0)}" for f in FEATURES),
              "Difficulty: " + ", ".join(f"level {d}: {n}" for d, n in sorted(Counter(c['difficulty'] for c in sample).items())),
              ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--per-family", type=int, default=3)
    args = parser.parse_args(argv)
    pool = candidates(args.root)
    sample, attempt = draw_sample(pool, args.seed, args.per_family)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "SAMPLE.md").write_text(sample_record(sample, args.seed, attempt, pool), encoding="utf-8")
    for c in sample:
        write_packet(args.root, c["task_id"], args.out / "packets")
    feats = Counter(f for c in sample for f in c["features"])
    print(json.dumps({"tasks": len(sample), "families": dict(Counter(c["family"] for c in sample)),
                      "difficulty": dict(sorted(Counter(c["difficulty"] for c in sample).items())),
                      "features": {f: feats.get(f, 0) for f in FEATURES}, "accepted_try": attempt}, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
