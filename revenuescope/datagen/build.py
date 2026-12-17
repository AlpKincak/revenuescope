"""Build v0.2 environments from cores and seeds (ADR-0007).

Usage::

    python -m revenuescope.datagen.build --plan datasets/v0.2/dev-worlds.json --root datasets/v0.2
    python -m revenuescope.datagen.build --plan <private>/worlds.json --root <private>   # confidential splits

A plan lists ``{"core": <path relative to the plan>, "seed": <string>, "split": dev|pilot|heldout}`` entries, with an
optional ``background_records`` (the approximate visible size of the world, overriding the core's value). Each
world is written to ``<root>/data/<split>/<split>_<name>_001`` in the standard layout, then checked by the existing
validator; the build fails unless the reference solver reproduces every hand answer. ``<root>/index.json`` lists the
built worlds with their manifest hashes and the dataset hash (the commitment for a freeze).
"""

import argparse
import copy
import dataclasses
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from revenuescope.data import io
from revenuescope.data.build import _oracle_evidence, build_oracle
from revenuescope.data.validate import validate_env
from revenuescope.solver.rules import World, assertion_is_relevant, rule_usage, solve, valid_on

from . import DATASET_VERSION, GENERATOR_VERSION
from .background import generate
from .core import Core
from .lint import lint
from .render import Model, Rendered, render
from .rng import Rng

READ_EDGES = ("owns", "reseller_for", "supersedes")


def load_core(path: Path) -> tuple[Core, str]:
    path = Path(path)
    problems = lint(path)          # a core is executed, so it may only declare DSL data
    if problems:
        raise SystemExit(f"{path}: refused by the core lint: " + "; ".join(problems[:5]))
    spec = importlib.util.spec_from_file_location(f"revenuescope_core_{path.stem}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    core = module.CORE
    errors = core.check()
    if errors:
        raise SystemExit(f"{path}: " + "; ".join(errors))
    return core, hashlib.sha256(path.read_bytes()).hexdigest()


def map_rule(expr, canonical: dict):
    """Replace author keys in a rule_spec (anchors, agreement_in) by canonical IDs."""
    if isinstance(expr, dict):
        out = {}
        for k, v in expr.items():
            if k == "anchor":
                out[k] = canonical[v]
            elif k == "agreement_in":
                out[k] = [canonical[a] for a in v]
            else:
                out[k] = map_rule(v, canonical)
        return out
    if isinstance(expr, list):
        return [map_rule(x, canonical) for x in expr]
    return expr


def network(world_doc: dict, anchors: set[str]) -> set[str]:
    """Anchors plus every company connected to them by owns or reseller_for at any date (diagnostics D11)."""
    adjacent: dict[str, set[str]] = {}
    for e in world_doc["relationships"]:
        if e["relation_type"] in ("owns", "reseller_for"):
            adjacent.setdefault(e["source_id"], set()).add(e["target_id"])
            adjacent.setdefault(e["target_id"], set()).add(e["source_id"])
    seen, frontier = set(anchors), list(anchors)
    while frontier:
        for n in adjacent.get(frontier.pop(), ()):
            if n not in seen:
                seen.add(n)
                frontier.append(n)
    return seen


def rule_reach(world_doc: dict, expr: dict) -> set[str]:
    """Companies the rule's anchors can reach on some date: a traversing anchor plus everything it owns directly or
    indirectly at any date; a non-traversing anchor alone. Candidate records of these companies are the task's
    related records (ADR-0007 P-4)."""
    (op, arg), = expr.items()
    if op in ("all", "any"):
        return set().union(*(rule_reach(world_doc, x) for x in arg))
    if op == "not":
        return rule_reach(world_doc, arg)
    if op not in ("in_scope", "channel"):
        return set()
    tree, frontier = {arg["anchor"]}, [arg["anchor"]]
    while frontier and arg.get("traverse_ownership", True):
        parent = frontier.pop()
        for e in world_doc["relationships"]:
            if e["relation_type"] == "owns" and e["source_id"] == parent and e["target_id"] not in tree:
                tree.add(e["target_id"])
                frontier.append(e["target_id"])
    return tree


def date_basis(expr: dict) -> str:
    """``at_creation`` when every scope test (in_scope, channel) is judged on the creation date, else
    ``current_as_of`` (the v0.1.1 convention, e.g. Cobalt t02 versus the mixed Cobalt t03)."""
    tests: list[str] = []

    def walk(e: dict) -> None:
        (op, arg), = e.items()
        if op in ("all", "any"):
            for x in arg:
                walk(x)
        elif op == "not":
            walk(arg)
        elif op in ("in_scope", "channel"):
            tests.append(arg["as_of"])
    walk(expr)
    return "at_creation" if tests and all(t == "created_date" for t in tests) else "current_as_of"


def edge_in_reach(edge: dict, reach: set[str], related: set[str]) -> bool:
    """A rule-read edge belongs to the task when it touches the rule's reach (ownership and channel edges) or a
    related candidate record (replacements). Unrelated background edges never do."""
    if edge["relation_type"] == "supersedes":
        return edge["source_id"] in related or edge["target_id"] in related
    return edge["source_id"] in reach or edge["target_id"] in reach


def all_anchors(expr: dict) -> set[str]:
    """Every company a rule tests, including non-traversing anchors."""
    (op, arg), = expr.items()
    if op in ("all", "any"):
        return set().union(*(all_anchors(x) for x in arg))
    if op == "not":
        return all_anchors(arg)
    return {arg["anchor"]} if op in ("in_scope", "channel") else set()


def _without(world_doc: dict, edge: dict) -> dict:
    doc = copy.copy(world_doc)
    doc["relationships"] = [e for e in world_doc["relationships"] if e is not edge]
    return doc


def _assertion(edge: dict, rule: dict, reporting: str) -> dict:
    """Undated (holds on the reporting date, ADR-0003) for reporting-date-only rules, else the stored dated edge."""
    dates = json.dumps(rule)
    if "created_date" not in dates and valid_on(edge["valid_from"], edge["valid_to"], reporting) and \
            (edge["valid_from"] or edge["valid_to"]):
        return {**{k: edge[k] for k in ("source_id", "relation_type", "target_id")}, "valid_from": None, "valid_to": None}
    return {k: edge[k] for k in ("source_id", "relation_type", "target_id", "valid_from", "valid_to")}


def relationship_annotations(world_doc: dict, world: World, rule: dict, reporting: str, eligible: list[str],
                             answer: list[str], names: dict) -> tuple[list[dict], list[dict]]:
    """Required groups = rule-read edges whose removal changes the answer; optional = other tested edges."""
    required, optional = [], []
    reach = rule_reach(world_doc, rule["predicate"])
    related = {d for d in eligible if world.records[d]["end_customer_id"] in reach
               or world.records[d]["contracting_party_id"] in reach}
    for edge in world_doc["relationships"]:
        if edge["relation_type"] not in READ_EDGES or not assertion_is_relevant(world, rule, eligible, edge):
            continue
        if not edge_in_reach(edge, reach, related | set(answer)):
            continue
        assertion = _assertion(edge, rule, reporting)
        if solve(_without(world_doc, edge), reporting, rule).included_canonical_ids != answer:
            dates = "" if assertion["valid_from"] is None and assertion["valid_to"] is None else \
                f" [{edge['valid_from'] or 'start'}, {edge['valid_to'] or 'open'})"
            words = {"owns": "owns", "reseller_for": "is an authorised reseller for", "supersedes": "supersedes"}
            required.append({"description": f"{names.get(edge['source_id'], edge['source_id'])} "
                                            f"{words[edge['relation_type']]} {names.get(edge['target_id'], edge['target_id'])}"
                                            f"{dates}", "alternatives": [[assertion]]})
        else:
            optional.append(assertion)
    for i, group in enumerate(required, 1):
        group["requirement_id"] = f"R{i}"
    return required, optional


def evidence_sets(rendered: Rendered, world_doc: dict, rule: dict, eligible: list[str], answer: list[str],
                  world: World) -> list[list[str]]:
    """ADR-0007 P-4: the visible records stating the facts the rule needs: answer and related candidate records
    (those of companies the rule's anchors can reach),
    billing roles when the rule reads them, the tested ownership/channel/replacement edges and identity links of the
    network companies holding a role. Up to two alternatives (first and last provenance source of each fact)."""
    usage = rule_usage(rule)
    reach = rule_reach(world_doc, rule["predicate"])
    records = {r["id"]: r for r in world_doc["financial_records"]}
    related = [d for d in eligible if records[d]["end_customer_id"] in reach or records[d]["contracting_party_id"] in reach]
    facts = [("record", d) for d in sorted(set(related) | set(answer))]
    reads_roles = "contracting_party" in usage["roles"] or bool(usage["channel"])
    facts += [("role", d) for d in related
              if reads_roles and records[d]["end_customer_id"] != records[d]["contracting_party_id"]]
    for e in world_doc["relationships"]:
        if e["relation_type"] in READ_EDGES and assertion_is_relevant(world, rule, eligible, e) and \
                edge_in_reach(e, reach, set(related) | set(answer)):
            facts.append((e["relation_type"], e["source_id"], e["target_id"], e["valid_from"], e["valid_to"]))
    holders = {records[d][k] for d in related for k in ("end_customer_id", "contracting_party_id")}
    facts += [("identity", e) for e in sorted(holders) if ("identity", e) in rendered.provenance]
    missing = [f for f in facts if f not in rendered.provenance]
    if missing:
        raise SystemExit(f"facts with no visible provenance: {missing[:5]}")
    first = set().union(*(rendered.provenance[f][0] for f in facts))
    last = set().union(*(rendered.provenance[f][-1] for f in facts))
    return [sorted(first)] + ([sorted(last)] if last != first else [])


def build_world(entry: dict, plan_dir: Path, root: Path) -> Path:
    core, core_sha = load_core(plan_dir / entry["core"])
    if "background_records" in entry:      # world size is a plan decision (ADR-0007 P-7 selectivity margin)
        core = dataclasses.replace(core, background_records=entry["background_records"])
    split, seed = entry["split"], entry["seed"]
    env_id = f"{split}_{core.name}_001"
    rng = Rng(hashlib.sha256(f"{GENERATOR_VERSION}|{seed}|{core_sha}".encode()).digest())
    estimate = sum(len(c.crm_names()) + 1 for c in core.companies) + int(1.4 * len(core.records)) + len(core.notes) \
        + 2 * len(core.agreements) + 6
    model = Model.merge(core, generate(core, rng.fork("background"), estimate))
    rendered = render(model, rng.fork("render"), env_id, split)
    world_doc = rendered.world
    world = World(world_doc)
    names = {e["id"]: e["name"] for e in world_doc["entities"]}

    allowed = list(core.allowed_record_types)
    eligible = sorted(r for r, rec in world.records.items() if rec["record_type"] in allowed)
    id_map_doc = {"schema_version": io.SCHEMA_VERSION, "environment_id": env_id,
                  "mappings": [{"local_id": lid, "canonical_id": cid,
                                "kind": "financial_record" if cid.startswith("D") else "entity"}
                               for lid, cid in sorted(rendered.id_map.items())]}
    oracle = build_oracle(world_doc, id_map_doc)
    tasks, keys = [], []
    for t in core.tasks:
        task_id = f"{env_id}_{t.suffix}"
        rule = map_rule(t.rule, rendered.canonical)
        expected = sorted(rendered.canonical[k] for k in t.expected)
        solved = solve(world_doc, core.reporting_date, rule)
        if solved.included_canonical_ids != expected:
            back = {v: k for k, v in rendered.canonical.items()}
            raise SystemExit(f"{task_id}: solver {[back[i] for i in solved.included_canonical_ids]} != hand answer "
                             f"{sorted(t.expected)}")
        # The public label is derived from the rule (mixed rules are labelled current_as_of, as in v0.1.1 Cobalt t03;
        # the objective states every date). An author's at_creation must at least match a creation-date test.
        if t.date_basis == "at_creation" and "created_date" not in json.dumps(t.rule):
            raise SystemExit(f"{task_id}: date_basis at_creation but the rule never judges scope on the creation date")
        groups, optional = relationship_annotations(world_doc, world, rule, core.reporting_date, eligible, expected, names)
        tasks.append({"schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "task_id": task_id,
                      "pair_group_id": env_id, "family": core.public_family, "difficulty": t.difficulty,
                      "objective": " ".join(t.objective.split()), "metric": t.metric,
                      "reporting_date": core.reporting_date, "date_basis": date_basis(t.rule["predicate"]),
                      "currency": "USD",
                      "allowed_record_types": allowed})
        keys.append({
            "schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "task_id": task_id,
            "included_canonical_ids": expected, "total_usd_cents": solved.total_usd_cents,
            "required_relationship_groups": groups, "optional_relationships": optional,
            "sufficient_evidence_sets": evidence_sets(rendered, world_doc, rule, eligible, expected, world),
            "oracle_sufficient_evidence_sets": _oracle_evidence(oracle, eligible, rule),
            "eligible_record_ids": eligible,
            "eligible_universe_usd_cents": sum(world.records[r]["value_usd_cents"] for r in eligible),
            "rationale": " ".join(t.rationale.split()), "rule_spec": rule,
            "hand_check": {"author": "Claude (authoring agent); hand answer written before the solver ran",
                           "solver_agrees": True, "independent_review": "none yet (no human practitioner review)",
                           "evidence_derivation": "provenance (ADR-0007 P-4)"},
        })

    out = Path(root) / "data" / split / env_id
    visible: dict[str, list] = {app: [] for app in io.APPS}
    for row in rendered.visible:
        visible[row["app"]].append(row)
    for app in io.APPS:
        io.write_jsonl(out / "visible" / f"{app}.jsonl", sorted(visible[app], key=lambda r: r["record_id"]))
    for d in (out / "visible" / "tasks", out / "private" / "keys"):
        if d.exists():
            for old in d.glob("*.json"):
                old.unlink()
    for task, key in zip(tasks, keys):
        io.write_json(out / "visible" / "tasks" / f"{task['task_id']}.json", task)
        io.write_json(out / "private" / "keys" / f"{key['task_id']}.json", key)
    io.write_json(out / "oracle" / "oracle_facts.json", oracle)
    io.write_json(out / "private" / "world.json", world_doc)
    io.write_json(out / "private" / "id_map.json", id_map_doc)
    io.write_json(out / "private" / "generation.json", {
        "environment_id": env_id, "core_family": core.family,
        "key_to_canonical": dict(sorted(rendered.canonical.items())),
        "origin": dict(sorted(rendered.origin.items())),
        "provenance": sorted([list(f), sorted(sorted(a) for a in alts)] for f, alts in rendered.provenance.items()),
        "core_keys": sorted(k for k, v in model.origin.items() if v == "core"),
    })
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "manifest.json")
    io.write_json(out / "manifest.json", {
        "schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "split": split, "family": core.public_family,
        "dataset_version": DATASET_VERSION, "task_ids": [t["task_id"] for t in tasks],
        "generator": {"version": GENERATOR_VERSION, "core_sha256": core_sha,
                      "seed_sha256": hashlib.sha256(seed.encode()).hexdigest(), "family_label": core.family,
                      "background_records": core.background_records},
        "visible_record_count": len(rendered.visible),
        "files": {str(p.relative_to(out)): io.sha256_file(p) for p in files},
    })
    errors = validate_env(out)
    if errors:
        raise SystemExit(f"{env_id} failed validation: " + "; ".join(errors[:10]))
    return out


def write_index(root: Path) -> dict:
    envs = []
    for split in ("dev", "pilot", "heldout"):
        base = Path(root) / "data" / split
        for env_dir in sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []:
            m = io.read_json(env_dir / "manifest.json")
            tasks = {t["task_id"]: t["difficulty"] for t in io.load_public_tasks(env_dir)}
            envs.append({"environment_id": m["environment_id"], "split": split, "family": m["family"],
                         "family_label": m["generator"]["family_label"], "visible_records": m["visible_record_count"],
                         "difficulties": tasks, "manifest_sha256": io.sha256_file(env_dir / "manifest.json")})
    digest = hashlib.sha256("".join(e["manifest_sha256"] for e in envs).encode()).hexdigest()
    doc = {"dataset_version": DATASET_VERSION, "generator_version": GENERATOR_VERSION, "dataset_hash": digest,
           "environments": envs}
    io.write_json(Path(root) / "index.json", doc)
    return doc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--only", help="build only this core name")
    args = parser.parse_args(argv)
    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    for entry in plan["worlds"]:
        if args.only and Path(entry["core"]).stem != args.only:
            continue
        out = build_world(entry, args.plan.parent, args.root)
        print(f"OK    {out.name:32s} {io.read_json(out / 'manifest.json')['visible_record_count']:4d} visible records")
    doc = write_index(args.root)
    print(f"index: {len(doc['environments'])} worlds, dataset hash {doc['dataset_hash']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
