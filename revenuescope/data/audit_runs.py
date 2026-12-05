"""DATA-04 failure audit: turn raw run rows into readable, business-level failure traces.

This is an AUDIT VIEW for Alp's domain review, not the official score (Luc's grader is). It reads raw
run rows (contract §7.8, Layla's JSONL) plus the private keys/world/id_map and prints, per run:
predicted vs correct records with company names and dollar amounts, missing/extra records, gross
scope error, an equal-dollar flag (right total, wrong scope), and the key's business rationale.
It also prints per-environment membership transitions (t01/t02/t03) for each model × condition.

Usage::

    python3 -m revenuescope.data.audit_runs results/pilot/raw/*.jsonl [--out results/analysis/audit_pilot.md]
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from revenuescope.data import io


def _env_index() -> dict[str, Path]:
    out = {}
    for d in io.discover_env_dirs():
        out[io.read_json(d / "manifest.json")["environment_id"]] = d
    return out


def _fmt_usd(cents: int | None) -> str:
    return "—" if cents is None else f"${cents / 100:,.0f}"


class EnvView:
    def __init__(self, env_dir: Path):
        world = io.load_world(env_dir)
        self.names = {e["id"]: e["name"] for e in world["entities"]}
        self.records = {r["id"]: r for r in world["financial_records"]}
        self.id_map = {m["local_id"]: m["canonical_id"] for m in io.load_id_map(env_dir)["mappings"]}
        self.keys = io.load_keys(env_dir)
        self.local_titles = {r["record_id"]: r["title"] for rows in io.load_visible(env_dir).values() for r in rows}

    def describe(self, rid: str) -> str:
        r = self.records[rid]
        ec, cp = self.names[r["end_customer_id"]], self.names[r["contracting_party_id"]]
        who = ec if ec == cp else f"{ec} (via {cp})"
        return f"{rid} {r['record_type']} {who} {_fmt_usd(r['value_usd_cents'])} [{r['status']}]"

    def canonical(self, ids: list[str]) -> tuple[set[str], list[str]]:
        known, unknown = set(), []
        for i in ids:
            cid = self.id_map.get(i, i if i in self.records else None)
            if cid in self.records:
                known.add(cid)
            else:
                unknown.append(i)
        return known, unknown


def audit(rows: list[dict]) -> str:
    envs = _env_index()
    views: dict[str, EnvView] = {}
    out = ["# Failure audit (Alp, DATA-04) — audit view, not the official score", ""]
    membership = defaultdict(dict)  # (env, model, condition, repeat) -> task -> set
    tally = defaultdict(lambda: {"runs": 0, "valid": 0, "exact": 0, "trap": 0})
    for row in rows:
        env = row["environment_id"]
        view = views.setdefault(env, EnvView(envs[env]))
        key = view.keys[row["task_id"]]
        gold = set(key["included_canonical_ids"])
        head = f"## {row['task_id']} | {row['model_id']} | condition {row['condition']} | status {row['status']}"
        sub = row.get("submission_parsed")
        t = tally[(row["model_id"], env.split("_")[0], row["condition"])]
        t["runs"] += 1
        if row["status"] != "completed" or not sub:
            out += [head, "", f"- No valid submission ({row.get('error')}).", ""]
            continue
        pred, unknown = view.canonical(sub.get("included_record_ids", []))
        membership[(env, row["model_id"], row["condition"], row.get("repeat_index", 0))][row["task_id"]] = pred
        missing, extra = sorted(gold - pred), sorted(pred - gold)
        gross = sum(view.records[i]["value_usd_cents"] for i in missing + extra)
        total_ok = sub.get("total_usd_cents") == key["total_usd_cents"]
        verdict = "EXACT SCOPE" if not missing and not extra and not unknown else "WRONG SCOPE"
        t["valid"] += 1
        t["exact"] += verdict == "EXACT SCOPE"
        if verdict == "WRONG SCOPE" and total_ok:
            verdict += " — EQUAL-DOLLAR TRAP (total matches, records do not)"
            t["trap"] += 1
        out += [head, "", f"- **{verdict}**; submitted total {_fmt_usd(sub.get('total_usd_cents'))} vs correct "
                f"{_fmt_usd(key['total_usd_cents'])}; gross scope error {_fmt_usd(gross)} "
                f"({gross / key['eligible_universe_usd_cents']:.0%} of eligible universe)"]
        if unknown:
            out.append(f"- Unknown/invalid IDs: {', '.join(unknown)}")
        out += [f"- Missing: {view.describe(i)}" for i in missing]
        out += [f"- Extra: {view.describe(i)}" for i in extra]
        rels = sub.get("task_relevant_relationships") or []
        if rels:
            out.append("- Asserted relationships: " + "; ".join(
                f"{r.get('source_id')} {r.get('relation_type')} {r.get('target_id')}"
                + (f" [{r.get('valid_from')}, {r.get('valid_to')})" if r.get("valid_from") or r.get("valid_to") else "")
                for r in rels))
        out += [f"- Key rationale: {key['rationale']}", ""]

    summary = ["## Summary (cross-check only; official numbers come from Luc's grader)", "",
               "| model | split | condition | runs | valid submissions | exact scope | right total, wrong records |",
               "|---|---|---|---:|---:|---:|---:|"]
    summary += [f"| {m} | {sp} | {c} | {v['runs']} | {v['valid']} | {v['exact']} | {v['trap']} |"
                for (m, sp, c), v in sorted(tally.items())]
    out[2:2] = summary + [""]
    out += ["# Objective-conditioned transitions (predicted vs correct membership)", ""]
    for (env, model, cond, rep), by_task in sorted(membership.items()):
        view = views[env]
        tids = sorted(view.keys)
        if len(by_task) < 2:
            continue
        out += [f"## {env} | {model} | {cond} | repeat {rep}", "",
                "| record | " + " | ".join(t[-3:] + " pred/gold" for t in tids) + " |",
                "|---|" + "---|" * len(tids)]
        for rid in view.keys[tids[0]]["eligible_record_ids"]:
            cells = []
            for t in tids:
                g = "in" if rid in view.keys[t]["included_canonical_ids"] else "out"
                p = ("in" if rid in by_task[t] else "out") if t in by_task else "?"
                cells.append(f"{p}/{g}" + (" ❌" if p not in (g, "?") else ""))
            out.append(f"| {view.describe(rid)} | " + " | ".join(cells) + " |")
        out.append("")
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    rows = []
    for p in args.paths:
        rows += io.read_jsonl(Path(p))
    text = audit(rows)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(args.out)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
