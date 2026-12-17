"""v0.2 validation suite (ADR-0007; Phase 3 proposal section 6). Deterministic, gold-aware, no model involved.

Per world:
1. ``validator``: the existing environment validator (schemas, IDs, money, dates, acyclic ownership, oracle equals the
   canonical world, no canonical IDs in visible text, reference solver equals the stored hand key).
2. ``sufficiency``: the answer re-derived from only the facts stated by each provenance evidence set.
3. ``contrast``: the three answers differ pairwise and the world has a control objective (difficulty <= 2).
4. ``misreadings``: plausible misreadings (rule variants and world perturbations); for every misreading that changes
   the answer, the objective must state the disambiguating rule (wording lint).
5. ``traps``: wrong record sets among the related candidates with exactly the correct total (target: >= 80% of tasks).
6. ``shortcuts``: simple baselines (status-only, brand name, largest values, first-k by visible ID, canonical ID or
   creation time) must not reproduce an answer; visible-ID order must not predict membership (per task |z| <= 3.5,
   combined over worlds |z| <= 3, where z is the AUC standardised under random order and averaged per world).
7. ``style``: core and background records are rendered alike (same record types and field sets; text lengths similar).
8. ``tables``: every ``tables-v1`` table (application, record type, set of keys) that holds a core record also holds
   background records, so grouping records into tables singles out nothing (ADR-0007, A1).

Usage::

    python -m revenuescope.datagen.checks --root datasets/v0.2 [--output report.json]
"""

import argparse
import copy
import json
import sys
from datetime import date, timedelta
from pathlib import Path

from revenuescope.data import io
from revenuescope.data.validate import validate_env
from revenuescope.solver.rules import solve

from .build import rule_reach

PHRASES = {
    "role_swap": ("end customer", "contracting party"),
    "as_of_swap": ("reporting date", "creation date", "created"),
    "traverse_toggle": ("itself", "directly or indirectly"),
    "channel_drop": ("reseller", "signs and is billed", "directly"),
    "channel_swap": ("reseller", "directly", "indirect"),
    "superseded_drop": ("replac",),
    "active_drop": ("in effect",),
    "status_widen": ("status",),
    "boundary_shift": ("from and including", "inclusive", "exclusive", "on or after"),
    "minority_as_control": ("more than 50%", "majority"),
    "franchise_as_owned": ("franchise",),
    "crm_hierarchy_as_truth": ("system of record",),
}
WIDEN = {"open": "closed_won", "signed": "draft"}


# ---- rule and world variants ---------------------------------------------------------------------------------------
def _map(expr, fn):
    replaced = fn(expr)
    if replaced is not None:
        return replaced
    (op, arg), = expr.items()
    if op in ("all", "any"):
        return {op: [_map(x, fn) for x in arg]}
    if op == "not":
        return {op: _map(arg, fn)}
    return expr


def rule_variants(rule: dict) -> dict:
    true = {"all": []}

    def role(e):
        (op, arg), = e.items()
        if op == "in_scope":
            swap = {"end_customer": "contracting_party", "contracting_party": "end_customer"}[arg["role"]]
            return {op: {**arg, "role": swap}}

    def as_of(e):
        (op, arg), = e.items()
        if op in ("in_scope", "channel") and arg["as_of"] in ("reporting_date", "created_date"):
            return {op: {**arg, "as_of": {"reporting_date": "created_date", "created_date": "reporting_date"}[arg["as_of"]]}}

    def traverse(e):
        (op, arg), = e.items()
        if op == "in_scope":
            return {op: {**arg, "traverse_ownership": not arg.get("traverse_ownership", True)}}

    def channel_drop(e):
        return true if "channel" in e else None

    def channel_swap(e):
        (op, arg), = e.items()
        if op == "channel":
            return {op: {**arg, "kind": {"direct": "indirect", "indirect": "direct"}[arg["kind"]]}}

    def superseded(e):
        (op, arg), = e.items()
        return true if op == "not" and "superseded_on" in arg else None

    def active(e):
        return true if "active_on" in e else None

    out = {}
    for name, fn in (("role_swap", role), ("as_of_swap", as_of), ("traverse_toggle", traverse),
                     ("channel_drop", channel_drop), ("channel_swap", channel_swap), ("superseded_drop", superseded),
                     ("active_drop", active)):
        variant = {**rule, "predicate": _map(rule["predicate"], fn)}
        if variant != rule:
            out[name] = variant
    widened = sorted(set(rule["status_in"]) | {WIDEN[s] for s in rule["status_in"] if s in WIDEN})
    if widened != sorted(rule["status_in"]):
        out["status_widen"] = {**rule, "status_in": widened}
    return out


def _shift(day: str | None) -> str | None:
    return None if day is None else (date.fromisoformat(day) + timedelta(days=1)).isoformat()


def world_variants(world_doc: dict, visible: list[dict], id_map: dict) -> dict:
    out = {}
    shifted = copy.deepcopy(world_doc)
    for e in shifted["relationships"]:
        if e["relation_type"] in ("owns", "reseller_for", "supersedes"):
            e["valid_from"], e["valid_to"] = _shift(e["valid_from"]), _shift(e["valid_to"])
    out["boundary_shift"] = shifted

    def edge(src, tgt, start=None):
        return {"source_id": src, "relation_type": "owns", "target_id": tgt, "valid_from": start, "valid_to": None}

    stakes = [edge(id_map[h["parent"]], id_map[h["subsidiary"]]) for r in visible if r["record_type"] == "ownership_register"
              for h in r["fields"]["holdings"] if h["percent"] <= 50]
    if stakes:
        out["minority_as_control"] = {**world_doc, "relationships": world_doc["relationships"] + stakes}
    franchises = [edge(id_map[r["fields"]["franchisor"]], id_map[r["fields"]["franchisee"]], r["fields"]["start_date"])
                  for r in visible if r["record_type"] == "franchise_agreement"]
    if franchises:
        out["franchise_as_owned"] = {**world_doc, "relationships": world_doc["relationships"] + franchises}
    crm = [edge(id_map[r["fields"]["parent_account"]], id_map[r["record_id"]]) for r in visible
           if r["record_type"] == "account" and r["fields"].get("parent_account")]
    crm_world = {**world_doc, "relationships": [e for e in world_doc["relationships"] if e["relation_type"] != "owns"] + crm}
    out["crm_hierarchy_as_truth"] = crm_world
    return out


# ---- per-check helpers ---------------------------------------------------------------------------------------------
def sufficiency(world_doc: dict, key: dict, provenance: list, reporting: str) -> list[str]:
    """Solve on the sub-world whose facts are stated by each evidence set."""
    problems = []
    records = {r["id"]: r for r in world_doc["financial_records"]}
    for i, ev in enumerate(key["sufficient_evidence_sets"]):
        ev = set(ev)
        stated = {tuple(f) for f, alts in provenance if any(set(a) <= ev for a in alts)}
        recs = []
        for rid, r in records.items():
            if ("record", rid) not in stated:
                continue
            r = dict(r)
            if r["contracting_party_id"] != r["end_customer_id"] and ("role", rid) not in stated:
                r["contracting_party_id"] = r["end_customer_id"]     # billing role unknown without its statement
            recs.append(r)
        rels = [e for e in world_doc["relationships"] if e["relation_type"] in ("owns", "reseller_for", "supersedes")
                and (e["relation_type"], e["source_id"], e["target_id"], e["valid_from"], e["valid_to"]) in stated]
        for r in recs:
            rels.append({"source_id": r["end_customer_id"], "relation_type": "end_customer_of", "target_id": r["id"],
                         "valid_from": None, "valid_to": None})
            rels.append({"source_id": r["contracting_party_id"], "relation_type": "contracting_party_of",
                         "target_id": r["id"], "valid_from": None, "valid_to": None})
        sub = {**world_doc, "financial_records": recs, "relationships": rels}
        got = solve(sub, reporting, key["rule_spec"]).included_canonical_ids
        if got != key["included_canonical_ids"]:
            problems.append(f"evidence set {i} re-derives {got}, not the key")
    return problems


def equal_dollar(values: list[int], total: int, unit: int = 50000) -> int | None:
    """Number of subsets of ``values`` (cents) summing to ``total``, minus the correct one; None if not on the grid."""
    if total % unit or any(v % unit for v in values):
        return None
    target = total // unit
    counts = [0] * (target + 1)
    counts[0] = 1
    for v in values:
        v //= unit
        for s in range(target, v - 1, -1):
            counts[s] += counts[s - v]
    return counts[target] - 1


def auc_z(scores: list[float], labels: list[bool]) -> float | None:
    """Standardised AUC under the null of random order (Mann-Whitney, no ties): (AUC - 0.5) / SD."""
    n1 = sum(labels)
    n2 = len(labels) - n1
    value = auc(scores, labels)
    if value is None:
        return None
    return (value - 0.5) / ((n1 + n2 + 1) / (12 * n1 * n2)) ** 0.5


def auc(scores: list[float], labels: list[bool]) -> float | None:
    pos = [s for s, l in zip(scores, labels) if l]
    neg = [s for s, l in zip(scores, labels) if not l]
    if not pos or not neg:
        return None
    wins = sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg)
    return wins / (len(pos) * len(neg))


# ---- world report --------------------------------------------------------------------------------------------------
def check_world(env_dir: Path) -> dict:
    env_dir = Path(env_dir)
    errors: list[str] = []
    warnings: list[str] = []
    errors += [f"validator: {e}" for e in validate_env(env_dir)]
    world_doc = io.load_world(env_dir)
    visible = [r for app in io.APPS for r in io.load_visible(env_dir)[app]]
    by_id = {r["record_id"]: r for r in visible}
    id_map = {m["local_id"]: m["canonical_id"] for m in io.load_id_map(env_dir)["mappings"]}
    gen = io.read_json(env_dir / "private" / "generation.json")
    tasks = {t["task_id"]: t for t in io.load_public_tasks(env_dir)}
    keys = io.load_keys(env_dir)
    records = {r["id"]: r for r in world_doc["financial_records"]}
    names = {e["id"]: e["name"] for e in world_doc["entities"]}
    aliases: dict[str, list[str]] = {}
    for lid, cid in sorted(id_map.items()):
        aliases.setdefault(cid, []).append(lid)
    primary = {cid: next((l for l in ids if l.startswith("crm:")), ids[0]) for cid, ids in aliases.items()}
    wvariants = world_variants(world_doc, visible, id_map)
    report = {"environment_id": world_doc["environment_id"], "visible_records": len(visible), "tasks": {}}

    answers = {}
    for tid in sorted(keys):
        key, task = keys[tid], tasks[tid]
        rule, reporting, answer = key["rule_spec"], task["reporting_date"], key["included_canonical_ids"]
        answers[tid] = tuple(answer)
        objective = task["objective"].lower()
        row: dict = {"difficulty": task["difficulty"], "answer_size": len(answer)}
        # 2. sufficiency
        problems = sufficiency(world_doc, key, gen["provenance"], reporting)
        errors += [f"{tid} sufficiency: {p}" for p in problems]
        row["evidence_set_sizes"] = [len(s) for s in key["sufficient_evidence_sets"]]
        row["evidence_apps"] = sorted({r.split(":")[0] for r in key["sufficient_evidence_sets"][0]})
        # 4. misreadings
        active = []
        variants = [(n, world_doc, r) for n, r in rule_variants(rule).items()]
        variants += [(n, w, rule) for n, w in wvariants.items()]
        for name, w, r in variants:
            got = solve(w, reporting, r).included_canonical_ids
            if got != answer:
                active.append(name)
                if not any(p in objective for p in PHRASES[name]):
                    errors.append(f"{tid} wording lint: misreading {name} changes the answer but the objective does "
                                  f"not state the rule ({' / '.join(PHRASES[name])})")
        row["active_misreadings"] = active
        if task["difficulty"] >= 2 and not active:
            warnings.append(f"{tid}: no plausible misreading changes the answer")
        # 5. traps among related candidates
        reach = rule_reach(world_doc, rule["predicate"])
        related = [d for d in key["eligible_record_ids"]
                   if records[d]["end_customer_id"] in reach or records[d]["contracting_party_id"] in reach]
        row["related_candidates"] = len(related)
        row["equal_dollar_wrong_sets"] = equal_dollar([records[d]["value_usd_cents"] for d in related],
                                                      key["total_usd_cents"])
        # 6. shortcuts
        statuses, types = set(rule["status_in"]), set(rule["record_types"])
        candidates = [d for d in key["eligible_record_ids"] if records[d]["record_type"] in types]
        eligible = [d for d in candidates if records[d]["status"] in statuses]
        k = len(answer)
        baselines = {
            "status_only": sorted(eligible),
            "largest_values": sorted(sorted(eligible, key=lambda d: -records[d]["value_usd_cents"])[:k]),
            "first_k_visible_id": sorted(sorted(eligible, key=lambda d: primary[d])[:k]),
            "first_k_canonical_id": sorted(eligible)[:k],
            "first_k_created": sorted(sorted(eligible, key=lambda d: (records[d]["created_date"], d))[:k]),
            "last_k_created": sorted(sorted(eligible, key=lambda d: (records[d]["created_date"], d))[-k:]) if k else [],
        }
        anchors = sorted(reach)
        brand = {names[a].split()[0].lower() for a in anchors}
        baselines["brand_name"] = sorted(d for d in eligible if any(
            b in by_id[primary[d]]["title"].lower() for b in brand))
        hits = [n for n, got in baselines.items() if got == answer and k]
        if hits:
            errors.append(f"{tid} shortcut: {', '.join(hits)} reproduces the answer")
        # ID order among candidates of the rule's record types, by the random token (type prefixes sort by type)
        labels = [d in answer for d in candidates]
        order = {lid: i for i, lid in enumerate(sorted(primary[d].rsplit("_", 1)[1] for d in candidates))}
        scores = [float(order[primary[d].rsplit("_", 1)[1]]) for d in candidates]
        row["auc_visible_id"] = auc(scores, labels)
        row["auc_visible_id_z"] = auc_z(scores, labels)
        if row["auc_visible_id_z"] is not None and abs(row["auc_visible_id_z"]) > 3.5:
            errors.append(f"{tid} shortcut: visible ID order predicts membership (z = {row['auc_visible_id_z']:.2f})")
        row["auc_canonical_id"] = auc([float(int(d[1:])) for d in key["eligible_record_ids"]], labels)
        report["tasks"][tid] = row
    # 3. contrast
    tids = sorted(answers)
    for i, a in enumerate(tids):
        for b in tids[i + 1:]:
            if answers[a] == answers[b]:
                errors.append(f"contrast: {a} and {b} have the same answer")
    if not any(tasks[t]["difficulty"] <= 2 for t in tids):
        errors.append("contrast: no control objective (difficulty 1 or 2)")
    # 7. style parity
    style = {}
    for (app_type) in sorted({(r["app"], r["record_type"]) for r in visible if gen["origin"].get(r["record_id"]) == "core"}):
        core = [r for r in visible if (r["app"], r["record_type"]) == app_type and gen["origin"][r["record_id"]] == "core"]
        bg = [r for r in visible if (r["app"], r["record_type"]) == app_type and gen["origin"][r["record_id"]] != "core"]
        entry = {"core": len(core), "background": len(bg)}
        if not bg:
            errors.append(f"style: {app_type} appears only in the core")
        else:
            core_fields = {tuple(sorted(r["fields"])) for r in core}
            bg_fields = {tuple(sorted(r["fields"])) for r in bg}
            if not core_fields <= bg_fields:
                errors.append(f"style: {app_type} field sets differ between core and background")
            cl = sum(len(r["text"]) for r in core) / len(core)
            bl = sum(len(r["text"]) for r in bg) / len(bg)
            entry["mean_text_length"] = [round(cl), round(bl)]
            if bl and not 0.4 <= (cl + 1) / (bl + 1) <= 2.5:
                warnings.append(f"style: {app_type} core text length {cl:.0f} vs background {bl:.0f}")
        style[f"{app_type[0]}:{app_type[1]}"] = entry
    report["style"] = style
    # 8. table parity (tables-v1)
    from revenuescope.runner.encoding import record_tables

    tables = record_tables(visible)
    core_only = [f"{t['app']}:{t['record_type']}" for t in tables
                 if all(gen["origin"].get(row[0]) == "core" for row in t["rows"])]
    errors += [f"tables: a tables-v1 table of {name} holds only core records" for name in core_only]
    report["tables"] = {"tables": len(tables), "core_only": len(core_only),
                        "min_background_share": round(min(
                            sum(gen["origin"].get(row[0]) != "core" for row in t["rows"]) / len(t["rows"])
                            for t in tables), 3)}
    report["errors"], report["warnings"] = errors, warnings
    report["passed"] = not errors
    return report


def check_root(root: Path) -> dict:
    worlds = []
    for split in ("dev", "pilot", "heldout"):
        base = Path(root) / "data" / split
        if base.is_dir():
            worlds += [check_world(p) for p in sorted(base.iterdir()) if p.is_dir()]
    rows = [t for w in worlds for t in w["tasks"].values()]
    traps = [t["equal_dollar_wrong_sets"] for t in rows if t["equal_dollar_wrong_sets"] is not None]
    aucs = [t["auc_visible_id"] for t in rows if t["auc_visible_id"] is not None]
    # tasks of one world share their records, so z is averaged per world (variance <= 1) before combining
    world_z = []
    for w in worlds:
        z = [t["auc_visible_id_z"] for t in w["tasks"].values() if t["auc_visible_id_z"] is not None]
        if z:
            world_z.append(sum(z) / len(z))
    non_control = [t for t in rows if t["difficulty"] >= 2 and t["equal_dollar_wrong_sets"] is not None]
    summary = {
        "worlds": len(worlds), "tasks": len(rows), "worlds_passed": sum(w["passed"] for w in worlds),
        "tasks_with_equal_dollar_trap": f"{sum(1 for t in traps if t > 0)}/{len(traps)}",
        "mean_abs_auc_visible_id": round(sum(abs(a - 0.5) for a in aucs) / len(aucs), 3) if aucs else None,
    }
    summary["combined_auc_z"] = round(sum(world_z) / len(world_z) ** 0.5, 2) if world_z else None
    summary["non_control_tasks_with_equal_dollar_trap"] = \
        f"{sum(1 for t in non_control if t['equal_dollar_wrong_sets'] > 0)}/{len(non_control)}"
    # pre-set: ID order is random by construction; |combined z| > 3 would indicate a generator defect
    summary["auc_threshold_met"] = summary["combined_auc_z"] is None or abs(summary["combined_auc_z"]) <= 3
    return {"check": "v0.2 validation suite (deterministic, no model)", "summary": summary, "worlds": worlds}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    report = check_root(args.root)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for w in report["worlds"]:
        print(f"{'PASS' if w['passed'] else 'FAIL'}  {w['environment_id']:28s} {w['visible_records']:4d} records  "
              + "  ".join(f"{t.rsplit('_', 1)[1]}:d{r['difficulty']} traps={r['equal_dollar_wrong_sets']} "
                          f"misreadings={len(r['active_misreadings'])}" for t, r in w["tasks"].items()))
        for e in w["errors"]:
            print("   ERROR", e)
        for e in w["warnings"]:
            print("   warn ", e)
    print(json.dumps(report["summary"]))
    return 0 if all(w["passed"] for w in report["worlds"]) and report["summary"]["auc_threshold_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
