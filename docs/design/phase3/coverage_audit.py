"""Coverage and shortcut audit of the RevenueScope v0.1.1 dataset (Phase 3 design evidence; analysis only).

Reads the public data and the private keys and worlds, which are public in v0.1.1, makes no model calls and changes
nothing. Run from the repository root:

    uv run --locked python docs/design/phase3/coverage_audit.py [--json out.json]
"""

import argparse
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from revenuescope.diagnostics.worlds import World, rule_anchors, world_dirs

ROOT = Path(".")


def walk(expr, out):
    (op, arg), = expr.items()
    if op in ("all", "any"):
        for x in arg:
            walk(x, out)
    elif op == "not":
        out["negation"] += 1
        walk(arg, out)
    elif op == "in_scope":
        out[f"in_scope:{arg['role']}"] += 1
        out[f"as_of:{arg['as_of'] if arg['as_of'] in ('reporting_date', 'created_date') else 'literal date'}"] += 1
    elif op == "channel":
        out[f"channel:{arg['kind']}"] += 1
        out[f"as_of:{arg['as_of'] if arg['as_of'] in ('reporting_date', 'created_date') else 'literal date'}"] += 1
    else:
        out[op] += 1


def owns_depth(world: World) -> int:
    children = defaultdict(set)
    for e in world.graph["relationships"]:
        if e["relation_type"] == "owns":
            children[e["source_id"]].add(e["target_id"])

    def depth(node, seen=()):
        return 1 + max((depth(c, seen + (node,)) for c in children.get(node, ()) if c not in seen), default=0)
    return max((depth(n) for n in list(children)), default=0) - 1 if children else 0


def numeric(local_id: str) -> str:
    return "".join(re.findall(r"\d+", local_id.split(":", 1)[1]))


def audit() -> dict:
    tasks, worlds = [], {}
    for path in world_dirs(ROOT):
        world = World.load(path)
        rels = world.graph["relationships"]
        fin = world.graph["financial_records"]
        worlds[world.environment_id] = {
            "split": world.environment_id.split("_")[0], "visible_records": len(world.records),
            "records_by_app": dict(Counter(r["app"] for r in world.records.values())),
            "companies": sum(1 for e in world.graph["entities"] if e["entity_type"] == "company"),
            "financial_records": len(fin), "record_types": dict(Counter(f["record_type"] for f in fin)),
            "relationships": dict(Counter(e["relation_type"] for e in rels)),
            "dated_owns_edges": sum(1 for e in rels if e["relation_type"] == "owns" and (e["valid_from"] or e["valid_to"])),
            "dated_reseller_edges": sum(1 for e in rels if e["relation_type"] == "reseller_for" and (e["valid_from"] or e["valid_to"])),
            "ownership_depth": owns_depth(world),
            "split_roles": sum(1 for f in fin if f["end_customer_id"] != f["contracting_party_id"]),
        }
        answers = {}
        for task_id in sorted(world.tasks):
            pub, key = world.tasks[task_id], world.keys[task_id]
            ops = Counter()
            walk(key["rule_spec"]["predicate"], ops)
            classes = world.classify(task_id)
            minimal = min(key["sufficient_evidence_sets"], key=len)
            eligible = sorted(key["eligible_record_ids"])
            answer = sorted(key["included_canonical_ids"])
            answers[task_id] = set(answer)
            # ID-order shortcut: is the answer the first |G| eligible records by visible ID number?
            first_alias = {d: min((a for a in world.aliases(d)), key=lambda a: (len(numeric(a)), numeric(a), a)) for d in eligible}
            by_local = sorted(eligible, key=lambda d: (len(numeric(first_alias[d])), numeric(first_alias[d])))
            aligned = all(numeric(first_alias[d]).lstrip("0")[-2:] == d[1:].lstrip("0")[-2:] for d in eligible)
            text = " ".join(f"{r['title']} {r['text']}" for r in world.records.values()).lower()
            tasks.append({
                "task_id": task_id, "environment_id": world.environment_id, "split": world.environment_id.split("_")[0],
                "family": pub["family"], "difficulty": pub["difficulty"], "metric": pub["metric"],
                "date_basis": pub["date_basis"], "record_types": key["rule_spec"]["record_types"],
                "status_in": key["rule_spec"].get("status_in"), "rule_features": dict(ops),
                "answer_size": len(answer), "eligible": len(eligible),
                "required_groups": len(key["required_relationship_groups"]),
                "required_relation_types": sorted({a["relation_type"] for g in key["required_relationship_groups"]
                                                   for alt in g["alternatives"] for a in alt}),
                "dated_requirements": sum(1 for g in key["required_relationship_groups"] for alt in g["alternatives"]
                                          for a in alt if a["valid_from"] or a["valid_to"]),
                "evidence_apps": sorted({r.split(":")[0] for r in minimal}),
                "evidence_needs_slack": any(r.startswith("slack:") for r in minimal),
                "lookalikes_in_evidence": sum(1 for r in minimal if classes[r] == "unrelated"),
                "anchors": len(rule_anchors(key["rule_spec"])),
                "answer_is_first_ids": by_local[:len(answer)] == answer and 0 < len(answer) < len(eligible),
                "local_numbers_mirror_canonical": aligned,
                "cue_words_in_records": sorted(w for w in ("in scope", "out of scope", "exclude", "include", "do not count")
                                               if w in text),
            })
        names = sorted(world.tasks)
        worlds[world.environment_id]["objective_contrasts"] = [
            len(answers[names[a]] ^ answers[names[b]]) for a in range(len(names)) for b in range(a + 1, len(names))]
        worlds[world.environment_id]["identical_answers"] = sum(
            answers[names[a]] == answers[names[b]] for a in range(len(names)) for b in range(a + 1, len(names)))
    return {"tasks": tasks, "worlds": worlds}


def summary(result: dict) -> dict:
    scored = [t for t in result["tasks"] if t["split"] != "dev"]
    feature = Counter()
    for t in scored:
        for k in t["rule_features"]:
            feature[k] += 1
    rel = Counter(rt for t in scored for rt in t["required_relation_types"])
    worlds = {k: v for k, v in result["worlds"].items() if v["split"] != "dev"}
    return {
        "scored_tasks": len(scored), "worlds": len(worlds),
        "family": dict(Counter(t["family"] for t in scored)), "difficulty": dict(sorted(Counter(t["difficulty"] for t in scored).items())),
        "metric": dict(Counter(t["metric"] for t in scored)), "date_basis": dict(Counter(t["date_basis"] for t in scored)),
        "tasks_using_rule_feature": dict(sorted(feature.items())), "tasks_requiring_relation_type": dict(sorted(rel.items())),
        "tasks_with_dated_requirements": sum(1 for t in scored if t["dated_requirements"]),
        "evidence_apps": dict(Counter(len(t["evidence_apps"]) for t in scored)),
        "evidence_needs_slack": sum(t["evidence_needs_slack"] for t in scored),
        "tasks_with_lookalike_in_evidence": sum(1 for t in scored if t["lookalikes_in_evidence"]),
        "answer_size": dict(sorted(Counter(t["answer_size"] for t in scored).items())),
        "eligible_size": [min(t["eligible"] for t in scored), max(t["eligible"] for t in scored)],
        "world_records": [min(w["visible_records"] for w in worlds.values()), max(w["visible_records"] for w in worlds.values())],
        "world_companies": [min(w["companies"] for w in worlds.values()), max(w["companies"] for w in worlds.values())],
        "ownership_depth": dict(Counter(w["ownership_depth"] for w in worlds.values())),
        "worlds_with_dated_owns": sum(1 for w in worlds.values() if w["dated_owns_edges"]),
        "worlds_with_reseller": sum(1 for w in worlds.values() if w["relationships"].get("reseller_for")),
        "worlds_with_dated_reseller": sum(1 for w in worlds.values() if w["dated_reseller_edges"]),
        "worlds_with_supersedes": sum(1 for w in worlds.values() if w["relationships"].get("supersedes")),
        "worlds_with_agreements": sum(1 for w in worlds.values() if w["relationships"].get("covered_by")),
        "relationship_types_unused": sorted({"owns", "reseller_for", "end_customer_of", "contracting_party_of", "covered_by",
                                             "supersedes", "assigned_to"} - {k for w in worlds.values() for k in w["relationships"]}),
        "objective_contrast_changed_records": sorted(c for w in worlds.values() for c in w["objective_contrasts"]),
        "worlds_with_identical_answers": sum(1 for w in worlds.values() if w["identical_answers"]),
        "shortcut_answer_is_first_ids": sum(t["answer_is_first_ids"] for t in scored),
        "shortcut_local_numbers_mirror_canonical": sum(t["local_numbers_mirror_canonical"] for t in scored),
        "cue_words": dict(Counter(w for t in scored for w in t["cue_words_in_records"])),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    result = audit()
    result["summary"] = summary(result)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
