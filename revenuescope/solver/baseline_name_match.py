"""Predeclared heuristic baseline (roadmap §9): name matching + naive group aggregation.

Definition (frozen before any model evaluation, 2026-12-05):
  * Input per environment: the target brand keyword a reader would take from the objective
    (e.g. "Helix"), listed in BRAND below. Only model-visible files are read to build the answer.
  * Candidate financial records: CRM records of type opportunity/renewal_opportunity when the metric is
    open_pipeline_acv (status must be "open"); finance order_form/amendment records when the metric is
    committed_acv (status must be "signed").
  * A candidate is selected if the name of its CRM account (fields.account -> account_name) or finance
    customer (fields.customer -> legal_name) contains the brand keyword, case-insensitive.
  * No ownership traversal, channel, date, supersession or deduplication logic; the same rule is applied to
    all three objectives of an environment (naive aggregation).
Outputs contract-shaped submissions to results/baselines/name_match/<task_id>.json and prints a SANITY
exact-scope check against the private keys (the official score comes from Luc's grader, not this file).

Usage: python3 -m revenuescope.solver.baseline_name_match
"""

from __future__ import annotations

import sys

from revenuescope.data import io

BRAND = {
    "dev_atlas_001": "atlas", "pilot_helix_001": "helix", "pilot_orion_001": "orion",
    "pilot_quanta_001": "quanta", "heldout_cobalt_001": "cobalt", "heldout_kestrel_001": "kestrel",
    "heldout_lumen_001": "lumen", "heldout_ridgeway_001": "ridgeway", "heldout_tidewater_001": "tidewater", "heldout_marlin_001": "marlin",
    "heldout_granite_001": "granite", "heldout_harbor_001": "harbor",
}
OUT = io.REPO_ROOT / "results" / "baselines" / "name_match"


def submission_for(task: dict, visible: dict) -> dict:
    by_id = {r["record_id"]: r for rows in visible.values() for r in rows}
    brand = BRAND[task["environment_id"]]
    picked, total = [], 0
    if task["metric"] == "open_pipeline_acv":
        cands = [r for r in visible["crm"] if r["record_type"] in ("opportunity", "renewal_opportunity")
                 and r["fields"].get("status") == "open"]
        name_of = lambda r: by_id.get(r["fields"].get("account"), {}).get("fields", {}).get("account_name", "")
        value_of = lambda r: r["fields"].get("acv_usd_cents", 0)
    else:
        cands = [r for r in visible["finance"] if r["record_type"] in ("order_form", "amendment")
                 and r["fields"].get("status") == "signed"]
        name_of = lambda r: by_id.get(r["fields"].get("customer"), {}).get("fields", {}).get("legal_name", "")
        value_of = lambda r: r["fields"].get("annual_value_usd_cents", 0)
    for r in cands:
        if brand in name_of(r).lower():
            picked.append(r["record_id"])
            total += value_of(r)
    return {"included_record_ids": sorted(picked), "total_usd_cents": total,
            "evidence_record_ids": sorted(picked), "task_relevant_relationships": []}


def main() -> int:
    rows = []
    for env_dir in io.discover_env_dirs():
        visible = io.load_visible(env_dir)
        keys = io.load_keys(env_dir)
        id_map = {m["local_id"]: m["canonical_id"] for m in io.load_id_map(env_dir)["mappings"]}
        for task in io.load_public_tasks(env_dir):
            sub = submission_for(task, visible)
            io.write_json(OUT / f"{task['task_id']}.json", sub)
            pred = sorted({id_map.get(i, f"?{i}") for i in sub["included_record_ids"]})
            key = keys[task["task_id"]]
            exact = pred == key["included_canonical_ids"]
            rows.append((task["task_id"], exact, sub["total_usd_cents"] == key["total_usd_cents"], pred, key["included_canonical_ids"]))
    for tid, exact, num, pred, gold in rows:
        print(f"{tid:28s} exact={'Y' if exact else 'n'} total={'Y' if num else 'n'}  pred={','.join(pred):34s} gold={','.join(gold)}")
    held = [r for r in rows if r[0].startswith(("pilot", "heldout"))]
    print(f"SANITY (not official grader): exact scope {sum(r[1] for r in held)}/{len(held)} pilot+held-out tasks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
