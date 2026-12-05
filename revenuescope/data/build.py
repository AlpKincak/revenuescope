"""Render hand-authored world specs (authoring/specs/*.py) into env directories.

Usage::

    python -m revenuescope.data.build            # build every spec
    python -m revenuescope.data.build atlas      # build one spec by module name

Each spec declares canonical facts, the model-visible app records, the private
local->canonical ID map and, per task, a hand-derived expected answer plus the
machine-readable rule_spec. The build fails unless the reference solver,
evaluating rule_spec over the facts, reproduces the hand answer exactly; the
stored key is the hand answer, so the solver acts as an independent check
rather than the source of truth.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

from revenuescope.data import io
from revenuescope.data.validate import validate_env
from revenuescope.solver.rules import World, assertion_is_relevant, assertion_is_true, rule_reads_edges, solve

SPEC_DIR = io.REPO_ROOT / "authoring" / "specs"
DATASET_VERSION = "0.1.0"


def load_spec(name: str) -> ModuleType:
    path = SPEC_DIR / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"revenuescope_spec_{name}", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _assertion(t: tuple | dict) -> dict[str, Any]:
    if isinstance(t, dict):
        return t
    src, rtype, tgt, vf, vt = t
    return {"source_id": src, "relation_type": rtype, "target_id": tgt, "valid_from": vf, "valid_to": vt}


def _record(r: dict[str, Any]) -> dict[str, Any]:
    base = {"agreement_id": None, "valid_from": None, "valid_to": None}
    base.update(r)
    return base


def build_world(spec: ModuleType) -> dict[str, Any]:
    env = spec.ENV
    records = [_record(r) for r in spec.RECORDS]
    rels = [_assertion(t) for t in spec.RELATIONSHIPS]
    # Record-role and agreement edges are derived from record fields so the
    # graph and the fields cannot disagree.
    for r in records:
        rels.append(_assertion((r["end_customer_id"], "end_customer_of", r["id"], None, None)))
        rels.append(_assertion((r["contracting_party_id"], "contracting_party_of", r["id"], None, None)))
        if r["agreement_id"]:
            rels.append(_assertion((r["id"], "covered_by", r["agreement_id"], None, None)))
    rels.sort(key=lambda e: (e["relation_type"], e["source_id"], e["target_id"], e["valid_from"] or "", e["valid_to"] or ""))
    return {
        "schema_version": io.SCHEMA_VERSION,
        "environment_id": env["environment_id"],
        "split": env["split"],
        "title": env["title"],
        "description": env["description"],
        "entities": [{"id": i, "name": n, "entity_type": t} for i, n, t in spec.ENTITIES],
        "financial_records": sorted(records, key=lambda r: r["id"]),
        "relationships": rels,
    }


def _rel_fact_id(rel: dict[str, Any], used: set[str]) -> str:
    base = f"oracle:rel_{rel['source_id']}_{rel['relation_type']}_{rel['target_id']}".lower()
    fid, n = base, 2
    while fid in used:
        fid, n = f"{base}_{n}", n + 1
    used.add(fid)
    return fid


def build_oracle(world_doc: dict[str, Any], id_map_doc: dict[str, Any]) -> dict[str, Any]:
    used: set[str] = set()
    rel_facts = []
    for rel in world_doc["relationships"]:
        fact = dict(rel)
        fact["oracle_fact_id"] = _rel_fact_id(rel, used)
        rel_facts.append(fact)
    return {
        "schema_version": io.SCHEMA_VERSION,
        "environment_id": world_doc["environment_id"],
        "completeness_note": (
            "This factual view lists every entity, financial record and typed relationship in the "
            "business world, including irrelevant ones. The relationship list is complete: if an edge "
            "is absent, that relationship does not exist. Validity intervals are [valid_from, valid_to) "
            "with null meaning unbounded. It does not say which records answer any question."
        ),
        "relation_vocabulary": {
            "owns": "parent company -> subsidiary company",
            "reseller_for": "reseller/distributor company -> customer company it resells to",
            "end_customer_of": "company -> financial record it deploys/uses (end customer)",
            "contracting_party_of": "company -> financial record it signs and is billed for",
            "covered_by": "financial record -> agreement it belongs to",
            "supersedes": "newer financial record -> older record it replaces (effective from valid_from)",
            "assigned_to": "financial record -> person",
        },
        "entities": [dict(e, oracle_fact_id=f"oracle:ent_{e['id'].lower()}") for e in world_doc["entities"]],
        "financial_records": [dict(r, oracle_fact_id=f"oracle:rec_{r['id'].lower()}") for r in world_doc["financial_records"]],
        "relationships": rel_facts,
        "identity_mappings": id_map_doc["mappings"],
    }


def _oracle_evidence(oracle: dict[str, Any], eligible: list[str], rule_spec: dict[str, Any]) -> list[list[str]]:
    """ADR-0004: one sufficient oracle evidence set = every eligible record fact plus every stored edge
    of a type the rule reads (owns / reseller_for / supersedes). The validator re-solves from it alone."""
    ids = {f"oracle:rec_{r.lower()}" for r in eligible}
    reads = rule_reads_edges(rule_spec)
    ids.update(f["oracle_fact_id"] for f in oracle["relationships"] if f["relation_type"] in reads)
    return [sorted(ids)]


def _apply_relevance(world: World, rule_spec: dict[str, Any], eligible: list[str], groups: list[dict[str, Any]],
                     optional: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """ADR-0004 (Codex REVIEW-01 F1): required alternatives keep only assertions the objective tests;
    the rest move to optional. An alternative left empty was an untested route and is removed; a group
    with no alternatives left is not a requirement of this objective and is dropped."""
    moved, out, seen = [], [], set()
    for g in groups:
        alts = []
        for alt in g["alternatives"]:
            keep = [a for a in alt if assertion_is_relevant(world, rule_spec, eligible, a)]
            moved += [a for a in alt if a not in keep]
            if keep and keep not in alts:
                alts.append(keep)
        if not alts:
            continue
        sig = io.dumps(sorted(io.dumps(alt) for alt in alts))
        if sig in seen:
            continue
        seen.add(sig)
        changed = alts != g["alternatives"]
        out.append({**g, "alternatives": alts,
                    "description": g["description"] + (" [ADR-0004: facts not tested by this objective moved to optional]"
                                                       if changed else "")})
    opt, opt_seen = [], set()
    for a in optional + moved:
        if io.dumps(a) not in opt_seen:
            opt_seen.add(io.dumps(a))
            opt.append(a)
    return out, opt


def build_env(spec: ModuleType) -> Path:
    env = spec.ENV
    env_id = env["environment_id"]
    out = io.REPO_ROOT / env["output_dir"]
    world_doc = build_world(spec)
    world = World(world_doc)

    visible: dict[str, list[dict[str, Any]]] = {app: [] for app in io.APPS}
    for row in spec.VISIBLE:
        app = row["record_id"].split(":", 1)[0]
        full = {"record_id": row["record_id"], "app": app, "record_type": row["record_type"],
                "title": row["title"], "text": row.get("text", ""), "fields": row.get("fields", {}),
                "created_at": row["created_at"]}
        visible[app].append(full)

    mappings = []
    for lid, cid in sorted(spec.ID_MAP.items()):
        kind = "financial_record" if cid.startswith("D") else "entity"
        mappings.append({"local_id": lid, "canonical_id": cid, "kind": kind})
    id_map_doc = {"schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "mappings": mappings}
    oracle = build_oracle(world_doc, id_map_doc)

    tasks, keys = [], []
    for t in spec.TASKS:
        task_id = f"{env_id}_{t['suffix']}"
        allowed = t.get("allowed_record_types", spec.ALLOWED_RECORD_TYPES)
        task = {
            "schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "task_id": task_id,
            "pair_group_id": env_id, "family": env["family"], "difficulty": t["difficulty"],
            "objective": t["objective"].strip(), "metric": t["metric"],
            "reporting_date": t["reporting_date"], "date_basis": t["date_basis"],
            "currency": "USD", "allowed_record_types": allowed,
        }
        expected = sorted(t["hand_expected"])
        total = sum(world.records[i]["value_usd_cents"] for i in expected)
        if "hand_total_usd_cents" in t and t["hand_total_usd_cents"] != total:
            raise SystemExit(f"{task_id}: hand total {t['hand_total_usd_cents']} != sum of hand set {total}")
        solved = solve(world_doc, t["reporting_date"], t["rule_spec"])
        if solved.included_canonical_ids != expected:
            raise SystemExit(f"{task_id}: solver {solved.included_canonical_ids} != hand answer {expected}")
        groups = [{"requirement_id": g["requirement_id"], "description": g["description"],
                   "alternatives": [[_assertion(a) for a in alt] for alt in g["alternatives"]]}
                  for g in t["required_relationship_groups"]]
        optional = [_assertion(a) for a in t.get("optional_relationships", [])]
        for a in [a for g in groups for alt in g["alternatives"] for a in alt] + optional:
            if not assertion_is_true(world, a, t["reporting_date"]):
                raise SystemExit(f"{task_id}: annotated relationship is not a world fact: {a}")
        eligible = sorted(r for r, rec in world.records.items() if rec["record_type"] in allowed)
        groups, optional = _apply_relevance(world, t["rule_spec"], eligible, groups, optional)
        key = {
            "schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "task_id": task_id,
            "included_canonical_ids": expected, "total_usd_cents": total,
            "required_relationship_groups": groups, "optional_relationships": optional,
            "sufficient_evidence_sets": [sorted(s) for s in t["sufficient_evidence_sets"]],
            "oracle_sufficient_evidence_sets": _oracle_evidence(oracle, eligible, t["rule_spec"]),
            "eligible_record_ids": eligible,
            "eligible_universe_usd_cents": sum(world.records[r]["value_usd_cents"] for r in eligible),
            "rationale": t["rationale"].strip(),
            "rule_spec": t["rule_spec"],
            "hand_check": {"author": "Alp", "solver_agrees": True,
                           "independent_review": t.get("independent_review", "pending (Luc)")},
        }
        tasks.append(task)
        keys.append(key)

    # Write (fresh) env directory.
    for app in io.APPS:
        io.write_jsonl(out / "visible" / f"{app}.jsonl", sorted(visible[app], key=lambda r: r["record_id"]))
    task_dir = out / "visible" / "tasks"
    key_dir = out / "private" / "keys"
    for d in (task_dir, key_dir):
        if d.exists():
            for old in d.glob("*.json"):
                old.unlink()
    for task, key in zip(tasks, keys):
        io.write_json(task_dir / f"{task['task_id']}.json", task)
        io.write_json(key_dir / f"{key['task_id']}.json", key)
    io.write_json(out / "oracle" / "oracle_facts.json", oracle)
    io.write_json(out / "private" / "world.json", world_doc)
    io.write_json(out / "private" / "id_map.json", id_map_doc)

    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "manifest.json")
    manifest = {
        "schema_version": io.SCHEMA_VERSION, "environment_id": env_id, "split": env["split"],
        "family": env["family"], "dataset_version": DATASET_VERSION,
        "task_ids": [t["task_id"] for t in tasks],
        "files": {str(p.relative_to(out)): io.sha256_file(p) for p in files},
    }
    io.write_json(out / "manifest.json", manifest)
    return out


def write_dataset_manifest() -> Path:
    """Repo-level manifest of every built env and a dataset hash (data/ only)."""
    envs = []
    for env_dir in io.discover_env_dirs():
        m = io.read_json(env_dir / "manifest.json")
        envs.append({"environment_id": m["environment_id"], "split": m["split"], "family": m["family"],
                     "path": str(env_dir.relative_to(io.REPO_ROOT)), "task_ids": m["task_ids"],
                     "manifest_sha256": io.sha256_file(env_dir / "manifest.json")})
    import hashlib
    digest = hashlib.sha256("".join(e["manifest_sha256"] for e in envs if e["split"] != "dev").encode()).hexdigest()
    doc = {"schema_version": io.SCHEMA_VERSION, "dataset_version": DATASET_VERSION,
           "dataset_hash": digest, "environments": envs}
    path = io.REPO_ROOT / "data" / "manifest.json"
    io.write_json(path, doc)
    return path


def main(argv: list[str]) -> int:
    names = argv or sorted(p.stem for p in SPEC_DIR.glob("*.py") if not p.stem.startswith("_"))
    failed = 0
    for name in names:
        out = build_env(load_spec(name))
        errs = validate_env(out)
        print(f"{'OK' if not errs else 'FAIL':5s} {name:28s} -> {out.relative_to(io.REPO_ROOT)}")
        for e in errs:
            print(f"    - {e}")
        failed += bool(errs)
    print(f"dataset manifest: {write_dataset_manifest().relative_to(io.REPO_ROOT)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
