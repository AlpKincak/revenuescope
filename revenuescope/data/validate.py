"""Shape + semantic validation for a RevenueScope environment directory.

Usage::

    python -m revenuescope.data.validate            # every env in the repo
    python -m revenuescope.data.validate <env_dir>  # one env

Exit code 0 when every check passes. JSON Schema shape checks run when the
``jsonschema`` package is importable; semantic checks are pure Python.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

from revenuescope.data import io
from revenuescope.solver.rules import World, assertion_is_relevant, assertion_is_true, solve

RELATION_TYPES = {
    # relation_type: (source kind, target kind)
    "owns": ("company", "company"),
    "reseller_for": ("company", "company"),
    "end_customer_of": ("company", "record"),
    "contracting_party_of": ("company", "record"),
    "assigned_to": ("record", "person"),
    "covered_by": ("record", "agreement"),
    "supersedes": ("record", "record"),
}
ENTITY_TYPES = {"company", "person", "agreement"}
RECORD_TYPES = {"opportunity", "contract_version", "renewal", "amendment"}
RECORD_STATUSES = {"open", "closed_won", "closed_lost", "signed", "draft", "cancelled"}
FAMILIES = {"commercial", "temporal", "contracts"}
METRICS = {"open_pipeline_acv", "committed_acv"}
DATE_BASES = {"current_as_of", "at_creation"}
SPLITS = {"dev", "pilot", "heldout"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TS_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
CANON_ENTITY_RE = re.compile(r"^E\d{3}$")
CANON_RECORD_RE = re.compile(r"^D\d{3}$")
LOCAL_ID_RE = re.compile(r"^(crm|slack|finance):[a-z0-9_]+$")
CANON_LEAK_RE = re.compile(r"\b[DE]\d{3}\b")
PUBLIC_TASK_KEYS = {
    "schema_version", "environment_id", "task_id", "pair_group_id", "family",
    "difficulty", "objective", "metric", "reporting_date", "date_basis",
    "currency", "allowed_record_types",
}
PRIVATE_KEY_FIELDS = {
    "included_canonical_ids", "total_usd_cents", "required_relationship_groups",
    "sufficient_evidence_sets", "rationale", "rule_spec",
}


def _is_money(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _is_date_or_null(v: Any) -> bool:
    return v is None or (isinstance(v, str) and bool(DATE_RE.match(v)))


def _kind_of(world: World, cid: str) -> str | None:
    if cid in world.records:
        return "record"
    ent = world.entities.get(cid)
    return ent["entity_type"] if ent else None


def validate_world(world_doc: dict[str, Any], errors: list[str]) -> World:
    if world_doc.get("split") not in SPLITS:
        errors.append(f"world.split invalid: {world_doc.get('split')!r}")
    seen: set[str] = set()
    for e in world_doc["entities"]:
        if not CANON_ENTITY_RE.match(e["id"]):
            errors.append(f"entity id malformed: {e['id']}")
        if e["id"] in seen:
            errors.append(f"duplicate canonical id: {e['id']}")
        seen.add(e["id"])
        if e["entity_type"] not in ENTITY_TYPES:
            errors.append(f"entity {e['id']} bad entity_type {e['entity_type']}")
    for r in world_doc["financial_records"]:
        rid = r["id"]
        if not CANON_RECORD_RE.match(rid):
            errors.append(f"record id malformed: {rid}")
        if rid in seen:
            errors.append(f"duplicate canonical id: {rid}")
        seen.add(rid)
        if r["record_type"] not in RECORD_TYPES:
            errors.append(f"{rid} bad record_type {r['record_type']}")
        if r["status"] not in RECORD_STATUSES:
            errors.append(f"{rid} bad status {r['status']}")
        if not _is_money(r["value_usd_cents"]):
            errors.append(f"{rid} value_usd_cents must be a nonnegative int (not bool)")
        if not (isinstance(r["created_date"], str) and DATE_RE.match(r["created_date"])):
            errors.append(f"{rid} created_date malformed")
        for k in ("valid_from", "valid_to"):
            if not _is_date_or_null(r[k]):
                errors.append(f"{rid} {k} malformed")
        if r["valid_from"] and r["valid_to"] and not r["valid_from"] < r["valid_to"]:
            errors.append(f"{rid} valid_from must precede valid_to")
    world = World(world_doc)
    for r in world_doc["financial_records"]:
        for k in ("end_customer_id", "contracting_party_id"):
            if _kind_of(world, r[k]) != "company":
                errors.append(f"{r['id']} {k} must reference a company: {r[k]}")
        if r["agreement_id"] is not None and _kind_of(world, r["agreement_id"]) != "agreement":
            errors.append(f"{r['id']} agreement_id must reference an agreement entity")
    for rel in world_doc["relationships"]:
        rtype = rel["relation_type"]
        if rtype not in RELATION_TYPES:
            errors.append(f"unknown relation_type {rtype}")
            continue
        src_kind, tgt_kind = RELATION_TYPES[rtype]
        if _kind_of(world, rel["source_id"]) != src_kind:
            errors.append(f"{rtype} source {rel['source_id']} must be {src_kind}")
        if _kind_of(world, rel["target_id"]) != tgt_kind:
            errors.append(f"{rtype} target {rel['target_id']} must be {tgt_kind}")
        for k in ("valid_from", "valid_to"):
            if not _is_date_or_null(rel[k]):
                errors.append(f"relationship {rel} {k} malformed")
    # Record fields and graph must agree exactly (contract 7.2).
    for r in world_doc["financial_records"]:
        for rtype, field in (("end_customer_of", "end_customer_id"), ("contracting_party_of", "contracting_party_id")):
            srcs = [e["source_id"] for e in world.edges(rtype) if e["target_id"] == r["id"]]
            if srcs != [r[field]]:
                errors.append(f"{r['id']}: {rtype} edges {srcs} disagree with {field}={r[field]}")
        cov = [e["target_id"] for e in world.edges("covered_by") if e["source_id"] == r["id"]]
        expected = [r["agreement_id"]] if r["agreement_id"] else []
        if cov != expected:
            errors.append(f"{r['id']}: covered_by edges {cov} disagree with agreement_id")
    # Ownership must be acyclic on every boundary day.
    days = {d for e in world.edges("owns") for d in (e["valid_from"], e["valid_to"]) if d} | {"1900-01-01"}
    for day in days:
        for ent in world.entities:
            if ent in world.scope(ent, day) - {ent} or any(
                ent in world.scope(child, day) for child in world.scope(ent, day) - {ent}
            ):
                errors.append(f"ownership cycle through {ent} on {day}")
    return world


def validate_env(env_dir: Path) -> list[str]:
    env_dir = Path(env_dir)
    errors: list[str] = []
    world_doc = io.load_world(env_dir)
    env_id = world_doc["environment_id"]
    world = validate_world(world_doc, errors)

    visible = io.load_visible(env_dir)
    local_ids: dict[str, dict[str, Any]] = {}
    for app, rows in visible.items():
        for row in rows:
            rid = row["record_id"]
            if row.get("app") != app or not rid.startswith(app + ":"):
                errors.append(f"{rid}: app/prefix mismatch with file {app}.jsonl")
            if not LOCAL_ID_RE.match(rid):
                errors.append(f"{rid}: malformed local id")
            if rid in local_ids:
                errors.append(f"duplicate visible record id {rid}")
            local_ids[rid] = row
            if set(row) != {"record_id", "app", "record_type", "title", "text", "fields", "created_at"}:
                errors.append(f"{rid}: visible record keys {sorted(row)} != contract")
            if not TS_RE.match(row.get("created_at", "")):
                errors.append(f"{rid}: created_at must be UTC ISO 8601 (YYYY-MM-DDTHH:MM:SSZ)")
            if not isinstance(row.get("fields"), dict):
                errors.append(f"{rid}: fields must be an object")
            blob = io.dumps(row)
            if CANON_LEAK_RE.search(blob):
                errors.append(f"{rid}: visible record contains a canonical-looking ID")
            for ref_key in ("references",):
                for ref in row.get("fields", {}).get(ref_key, []) or []:
                    if ref not in local_ids and not any(ref == r["record_id"] for rows2 in visible.values() for r in rows2):
                        errors.append(f"{rid}: dangling reference {ref}")

    id_map = io.load_id_map(env_dir)
    mapping: dict[str, str] = {}
    for m in id_map["mappings"]:
        lid, cid, kind = m["local_id"], m["canonical_id"], m["kind"]
        if lid in mapping:
            errors.append(f"local id {lid} mapped more than once")
        mapping[lid] = cid
        if lid not in local_ids:
            errors.append(f"id_map local id {lid} is not a visible record")
        expected_kind = "financial_record" if cid in world.records else ("entity" if cid in world.entities else None)
        if expected_kind is None:
            errors.append(f"id_map canonical id {cid} unknown")
        elif kind != expected_kind:
            errors.append(f"id_map {lid}: kind {kind} != {expected_kind}")
    for rid in world.records:
        if rid not in mapping.values():
            errors.append(f"financial record {rid} has no observable local ID")

    oracle = io.load_oracle_facts(env_dir)
    oracle_ids = set()
    for section in ("entities", "financial_records", "relationships"):
        for fact in oracle[section]:
            if fact["oracle_fact_id"] in oracle_ids:
                errors.append(f"duplicate oracle fact id {fact['oracle_fact_id']}")
            oracle_ids.add(fact["oracle_fact_id"])
    if len(oracle["financial_records"]) != len(world.records) or len(oracle["relationships"]) != len(world.relationships):
        errors.append("oracle facts must contain every world record and relationship (distractors preserved)")

    # Oracle values must equal canonical facts exactly (not just counts).
    def _strip(facts: list[dict[str, Any]]) -> list[str]:
        return sorted(io.dumps({k: v for k, v in f.items() if k != "oracle_fact_id"}) for f in facts)

    for section, canon in (("entities", world_doc["entities"]), ("financial_records", world_doc["financial_records"]),
                           ("relationships", world_doc["relationships"])):
        if _strip(oracle[section]) != _strip(canon):
            errors.append(f"oracle {section} values differ from canonical world facts")
    if _strip(oracle.get("identity_mappings", [])) != _strip(id_map["mappings"]):
        errors.append("oracle identity_mappings differ from private id_map")
    oracle_blob = io.dumps(oracle)
    for forbidden in ("included_canonical_ids", "total_usd_cents", "rule_spec", "required_relationship_groups"):
        if forbidden in oracle_blob:
            errors.append(f"oracle facts leak private field {forbidden}")

    tasks = io.load_public_tasks(env_dir)
    keys = io.load_keys(env_dir)
    if {t["task_id"] for t in tasks} != set(keys):
        errors.append("public tasks and private keys do not match one-to-one")
    pair_groups: dict[str, list[str]] = {}
    for task in tasks:
        tid = task["task_id"]
        if set(task) != PUBLIC_TASK_KEYS:
            errors.append(f"{tid}: public task keys {sorted(set(task) ^ PUBLIC_TASK_KEYS)} differ from contract")
        if task["environment_id"] != env_id or not tid.startswith(env_id + "_t"):
            errors.append(f"{tid}: environment/task id mismatch")
        if task["family"] not in FAMILIES or task["metric"] not in METRICS or task["date_basis"] not in DATE_BASES:
            errors.append(f"{tid}: bad family/metric/date_basis enum")
        if task["difficulty"] not in (1, 2, 3, 4) or task["currency"] != "USD":
            errors.append(f"{tid}: bad difficulty/currency")
        if CANON_LEAK_RE.search(io.dumps(task)):
            errors.append(f"{tid}: public task contains a canonical-looking ID")
        pair_groups.setdefault(task["pair_group_id"], []).append(tid)
        key = keys.get(tid)
        if key is None:
            continue
        missing = PRIVATE_KEY_FIELDS - set(key)
        if missing:
            errors.append(f"{tid}: key missing {sorted(missing)}")
            continue
        inc = key["included_canonical_ids"]
        if inc != sorted(set(inc)):
            errors.append(f"{tid}: included_canonical_ids must be sorted and unique")
        if any(i not in world.records for i in inc):
            errors.append(f"{tid}: included id not a financial record")
        if not _is_money(key["total_usd_cents"]) or key["total_usd_cents"] != sum(world.records[i]["value_usd_cents"] for i in inc if i in world.records):
            errors.append(f"{tid}: total_usd_cents does not equal sum of included values")
        for i in inc:
            if world.records[i]["record_type"] not in task["allowed_record_types"]:
                errors.append(f"{tid}: included {i} not an allowed record type")
        solved = solve(world_doc, task["reporting_date"], key["rule_spec"])
        if solved.included_canonical_ids != inc or solved.total_usd_cents != key["total_usd_cents"]:
            errors.append(f"{tid}: reference solver {solved} disagrees with hand key {inc}/{key['total_usd_cents']}")
        for group in key["required_relationship_groups"]:
            if not group["alternatives"]:
                errors.append(f"{tid} {group['requirement_id']}: no alternatives")
            for alt in group["alternatives"]:
                for a in alt:
                    if not assertion_is_true(world, a, task["reporting_date"]):
                        errors.append(f"{tid} {group['requirement_id']}: required assertion is not a world fact: {a}")
                    if not assertion_is_relevant(world, key["rule_spec"], key.get("eligible_record_ids", []), a):
                        errors.append(f"{tid} {group['requirement_id']}: required assertion not tested by the objective "
                                      f"(ADR-0004; make it optional): {a}")
        for a in key.get("optional_relationships", []):
            if not assertion_is_true(world, a, task["reporting_date"]):
                errors.append(f"{tid}: optional assertion is not a world fact: {a}")
        if not key["sufficient_evidence_sets"]:
            errors.append(f"{tid}: needs at least one sufficient evidence set")
        for ev_set in key["sufficient_evidence_sets"]:
            for sid in ev_set:
                if sid not in local_ids:
                    errors.append(f"{tid}: evidence id {sid} is not a visible record")
        for ev_set in key.get("oracle_sufficient_evidence_sets", []):
            for sid in ev_set:
                if sid not in oracle_ids:
                    errors.append(f"{tid}: oracle evidence id {sid} unknown")
            # ADR-0004: "sufficient" means the answer is re-derivable from these facts alone.
            chosen = set(ev_set)
            reduced = {"entities": world_doc["entities"],
                       "financial_records": [{k: v for k, v in f.items() if k != "oracle_fact_id"}
                                             for f in oracle["financial_records"] if f["oracle_fact_id"] in chosen],
                       "relationships": [{k: v for k, v in f.items() if k != "oracle_fact_id"}
                                         for f in oracle["relationships"] if f["oracle_fact_id"] in chosen]}
            try:
                again = solve(reduced, task["reporting_date"], key["rule_spec"])
                ok = again.included_canonical_ids == inc
            except Exception:  # noqa: BLE001 - a missing fact may break the solver; that is insufficiency
                ok = False
            if not ok:
                errors.append(f"{tid}: oracle evidence set is not sufficient to re-derive the answer")
        eligible = key.get("eligible_record_ids", [])
        if any(i not in eligible for i in inc):
            errors.append(f"{tid}: included ids must be within eligible_record_ids")
    # Every core contrast group must change membership somewhere (roadmap 3).
    for pg, tids in pair_groups.items():
        sets = {tuple(keys[t]["included_canonical_ids"]) for t in tids if t in keys}
        if len(tids) >= 2 and len(sets) < 2:
            errors.append(f"pair group {pg}: no membership change across objectives")
        universes = {tuple(keys[t].get("eligible_record_ids", [])) for t in tids if t in keys}
        if len(universes) > 1:
            errors.append(f"pair group {pg}: eligible universes differ across tasks")

    # Manifest hashes must match file contents.
    manifest = io.read_json(env_dir / "manifest.json")
    for rel_path, digest in manifest["files"].items():
        p = env_dir / rel_path
        if not p.exists() or io.sha256_file(p) != digest:
            errors.append(f"manifest hash mismatch: {rel_path}")
    errors.extend(_schema_errors(env_dir))
    return errors


def _schema_errors(env_dir: Path) -> list[str]:
    try:
        import jsonschema  # type: ignore
    except ImportError:
        return []
    schema_dir = io.REPO_ROOT / "schemas"
    errs: list[str] = []

    def check(doc: Any, schema_name: str, label: str) -> None:
        schema = io.read_json(schema_dir / schema_name)
        validator = jsonschema.Draft202012Validator(schema)
        for err in validator.iter_errors(doc):
            errs.append(f"schema {schema_name} {label}: {err.message} at {list(err.path)}")

    check(io.load_world(env_dir), "world.schema.json", "world")
    check(io.load_id_map(env_dir), "id_map.schema.json", "id_map")
    check(io.load_oracle_facts(env_dir), "oracle_facts.schema.json", "oracle")
    for app, rows in io.load_visible(env_dir).items():
        for row in rows:
            check(row, "visible_record.schema.json", row["record_id"])
    for task in io.load_public_tasks(env_dir):
        check(task, "public_task.schema.json", task["task_id"])
    for tid, key in io.load_keys(env_dir).items():
        check(key, "private_key.schema.json", tid)
    return errs


def main(argv: list[str]) -> int:
    env_dirs = [Path(a) for a in argv] or io.discover_env_dirs()
    failed = 0
    for env_dir in env_dirs:
        errs = validate_env(env_dir)
        status = "OK" if not errs else f"FAIL ({len(errs)})"
        print(f"{status:10s} {env_dir.relative_to(io.REPO_ROOT) if env_dir.is_absolute() else env_dir}")
        for e in errs:
            print(f"    - {e}")
        failed += bool(errs)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
