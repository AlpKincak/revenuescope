"""Condition A budget and token analysis for larger worlds (Phase 3 design evidence; analysis only).

Pads each existing world with seeded synthetic *background*, a prototype and not the v0.2 generator, then measures,
with the production search tools:
- targeted routes to the task-relevant evidence;
- what a key-blind "grab everything" agent retrieves at several caps;
- prompt and context sizes per condition.

The background consists of unrelated accounts, their opportunities, legal entities, order forms and Slack chatter. A
share of its names reuse the target's brand word (look-alikes). It never touches the task's own records, so every
answer is unchanged. No model is called.

    uv run --locked python docs/design/phase3/scaling_probe.py [--json out.json]
"""

import argparse
import hashlib
import json
import math
import random
import statistics as st
from pathlib import Path

from revenuescope.diagnostics.reachability import execute, find_route
from revenuescope.diagnostics.worlds import World, rule_anchors, world_dirs
from revenuescope.runner.search import tokens
from revenuescope.runner.tools import ToolEnvironment, tool_specs

FIRST = ["Alder", "Basalt", "Cedar", "Dunmore", "Ember", "Fairview", "Granby", "Halden", "Iverson", "Juniper", "Kingsley",
         "Larkspur", "Meridian", "Northgate", "Oakridge", "Pinecrest", "Quarry", "Redwood", "Silverline", "Thornbury",
         "Upland", "Valecrest", "Westbrook", "Yarrow", "Zephyr", "Ashby", "Brightmoor", "Coldwater", "Driftwood", "Eastfield"]
SECOND = ["Logistics", "Health", "Foods", "Systems", "Analytics", "Retail", "Energy", "Labs", "Freight", "Partners",
          "Hospitality", "Materials", "Clinics", "Software", "Holdings", "Services"]
SUFFIX = ["LLC", "Inc.", "Ltd", "Corp."]
STATUS = ["open"] * 6 + ["closed_won"] * 2 + ["closed_lost"] * 2
SIZES = (0, 100, 200, 300, 500)            # target visible records per world (0 = the world as it is)
LOOKALIKE_RATE = 0.12
CAPS = (30, 40, 50, 60)


def tok(text: str) -> float:
    return len(text) / 4


def background(world: World, task_id: str, target: int, seed: int) -> list[dict]:
    """Seeded background records until the world has about ``target`` visible records."""
    rng = random.Random(seed)
    ents = {e["id"]: e["name"] for e in world.graph["entities"]}
    brands = sorted({ents[a].split()[0] for a in rule_anchors(world.keys[task_id]["rule_spec"])})
    out, used = [], set()

    def rid(app, kind):
        while True:
            token = hashlib.sha256(f"{seed}{len(out)}{rng.random()}".encode()).hexdigest()[:6]
            if token not in used:
                used.add(token)
                return f"{app}:{kind}_{token}"
    while len(world.records) + len(out) < target:
        first = rng.choice(brands) if rng.random() < LOOKALIKE_RATE else rng.choice(FIRST)
        name = f"{first} {rng.choice(SECOND)} {rng.choice(SUFFIX)}"
        account = rid("crm", "acct")
        out.append({"app": "crm", "record_id": account, "record_type": "account", "title": name, "text": "",
                    "fields": {"account_name": name, "owner": rng.choice(["Dana Ruiz", "Sam Okafor", "Lee Park"]),
                               "parent_account": None, "industry": rng.choice(SECOND)},
                    "created_at": "2025-03-01T09:00:00Z"})
        for _ in range(rng.randint(1, 3)):
            out.append({"app": "crm", "record_id": rid("crm", "opp"), "record_type": "opportunity",
                        "title": f"{name.split()[0]} - {rng.choice(['Platform', 'Analytics', 'Renewal', 'Expansion'])}",
                        "text": "", "created_at": "2026-02-01T09:00:00Z",
                        "fields": {"account": account, "acv_usd_cents": rng.randrange(1, 90) * 100000,
                                   "status": rng.choice(STATUS), "stage": "Discovery",
                                   "created_date": f"2026-0{rng.randint(1, 9)}-1{rng.randint(0, 9)}"}})
        if rng.random() < 0.7:
            le = rid("finance", "le")
            out.append({"app": "finance", "record_id": le, "record_type": "legal_entity", "title": name, "text": "",
                        "fields": {"legal_name": name, "crm_account": account}, "created_at": "2025-03-02T09:00:00Z"})
            if rng.random() < 0.55:
                out.append({"app": "finance", "record_id": rid("finance", "of"), "record_type": "order_form",
                            "title": f"MSA-{rng.randint(10, 99)} Order Form", "text": "Signed.",
                            "created_at": "2026-01-10T09:00:00Z",
                            "fields": {"customer": le, "annual_value_usd_cents": rng.randrange(1, 90) * 100000,
                                       "effective_from": "2026-01-01", "effective_to": "2027-01-01",
                                       "signed_date": "2025-12-15", "status": "signed"}})
        if rng.random() < 0.3:
            out.append({"app": "slack", "record_id": rid("slack", "msg"), "record_type": "message",
                        "title": "#accounts", "text": f"Call notes: {name} asked about renewal timing.",
                        "fields": {"author": "Sam Okafor", "channel": "#accounts", "references": [account]},
                        "created_at": "2026-05-01T09:00:00Z"})
    return out


def sweep(records: list[dict], objective: str, budget: int, pages: list | None = None) -> set[str]:
    """Key-blind 'grab everything': broad words first, then the most frequent unqueried token (each page = a call)."""
    env = ToolEnvironment(records, max_retrieval_calls=budget)
    seen, queried = set(), set()
    plan = sorted(t for t in tokens(objective) if t.isdigit() and len(t) == 4) + [t for t in ("open", "signed") if t in tokens(objective)]
    plan += ["crm", "finance", "slack"]
    by_id = {r["record_id"]: r for r in records}
    while not env.retrieval_exhausted:
        if plan:
            word = plan.pop(0)
        else:
            freq = {}
            for r in sorted(seen):
                for t in tokens(json.dumps(by_id[r])):
                    freq[t] = freq.get(t, 0) + 1
            options = sorted((t for t in freq if t not in queried and len(t) > 1), key=lambda t: (-freq[t], t))
            if not options:
                break
            word = options[0]
        if word in queried:
            continue
        queried.add(word)
        for app in ("crm", "slack", "finance"):
            cursor = None
            while not env.retrieval_exhausted:
                res = env.call(f"search_{app}", {"query": word, "cursor": cursor})
                seen |= {r["record_id"] for r in res.get("records") or []}
                if pages is not None:
                    pages.append(tok(json.dumps(res)))
                cursor = res.get("next_cursor")
                if not cursor:
                    break
    return seen


def a_context_tokens(records: list[dict], objective_prompt: str, route) -> float:
    """Cumulative input tokens if the route is issued one call per turn (no reasoning tokens)."""
    env = ToolEnvironment(records, max_retrieval_calls=1000)
    context, total = tok(objective_prompt) + tok(json.dumps(tool_specs())), 0.0
    for step in route:
        total += context
        if step.kind == "search":
            cursor = None
            while True:
                res = env.call(f"search_{step.app}", {"query": step.value, "cursor": cursor})
                context += tok(json.dumps(res)) + 40
                cursor = res.get("next_cursor")
                if not cursor:
                    break
                total += context
        else:
            context += tok(json.dumps(env.call("get_record", {"app": step.app, "record_id": step.value}))) + 40
    return total + context


def probe() -> dict:
    rows = []
    oracle_rate = {}
    for path in world_dirs(Path(".")):
        world = World.load(path)
        if world.environment_id.startswith("dev"):
            continue
        oracle = json.loads((path / "oracle" / "oracle_facts.json").read_text())
        items = sum(len(oracle[g]) for g in ("entities", "financial_records", "relationships", "identity_mappings"))
        oracle_rate[world.environment_id] = tok(json.dumps(oracle)) / items
        for task_id in sorted(world.tasks):
            objective = world.tasks[task_id]["objective"]
            relevant = world.relevant_evidence_sets(task_id)
            for size in SIZES:
                records = list(world.records.values()) + (background(world, task_id, size, seed=hash(task_id) % 10_000) if size else [])
                route = find_route(objective, records, relevant, targeted=True)
                calls, retrieved = execute(records, route) if route else (None, set())
                b_tokens = 600 + sum(tok(json.dumps(r)) for r in records)
                extra = len(records) - len(world.records)
                c_items = items + extra * 2.2     # background adds entities, records, edges and identity mappings
                row = {"task_id": task_id, "size": len(records), "size_requested": size, "targeted_relevant_calls": calls,
                       "b_prompt_tokens": b_tokens, "c_prompt_tokens": 600 + c_items * oracle_rate[world.environment_id],
                       "a_context_tokens_targeted": a_context_tokens(records, objective, route) if route else None,
                       "network_size": len(world.network(task_id)) + len(world.related_records(task_id))}
                pages: list = []
                sweep(records, objective, 30, pages)
                row["tokens_per_returned_page"] = st.mean(pages) if pages else 0
                for cap in CAPS:
                    got = sweep(records, objective, cap)
                    row[f"sweep_{cap}_world_fraction"] = len(got) / len(records)
                    row[f"sweep_{cap}_relevant_complete"] = any(s <= got for s in relevant)
                rows.append(row)
    return {"rows": rows}


def summarise(rows: list[dict]) -> dict:
    out = {}
    for size in SIZES:
        group = [r for r in rows if r["size_requested"] == size]
        if not group:
            continue
        calls = [r["targeted_relevant_calls"] for r in group if r["targeted_relevant_calls"] is not None]
        entry = {"tasks": len(group), "records_median": st.median(r["size"] for r in group),
                 "targeted_relevant_calls": [min(calls), st.median(calls), max(calls)],
                 "b_prompt_tokens_median": round(st.median(r["b_prompt_tokens"] for r in group)),
                 "c_prompt_tokens_median": round(st.median(r["c_prompt_tokens"] for r in group)),
                 "a_context_tokens_targeted_median": round(st.median(r["a_context_tokens_targeted"] for r in group if r["a_context_tokens_targeted"])),
                 "targeted_routes_over_15_calls": sum(1 for r in group if (r["targeted_relevant_calls"] or 99) > 15),
                 "tokens_per_returned_page_median": round(st.median(r["tokens_per_returned_page"] for r in group))}
        for cap in CAPS:
            entry[f"cap_{cap}"] = {"sweep_world_fraction_median": round(st.median(r[f"sweep_{cap}_world_fraction"] for r in group), 2),
                                   "sweep_relevant_complete": f"{sum(r[f'sweep_{cap}_relevant_complete'] for r in group)}/{len(group)}"}
        out[str(size or "original")] = entry
    base = [r for r in rows if r["size_requested"] == 0]
    xs, ys = [r["network_size"] for r in base], [r["targeted_relevant_calls"] for r in base]
    mx, my = st.mean(xs), st.mean(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    out["route_vs_network"] = {"slope_calls_per_network_item": round(slope, 2), "intercept": round(my - slope * mx, 2),
                               "network_size_range": [min(xs), max(xs)]}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", type=Path)
    args = ap.parse_args()
    result = probe()
    result["summary"] = summarise(result["rows"])
    if args.json:
        args.json.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n")
    print(json.dumps(result["summary"], indent=1, sort_keys=True))


if __name__ == "__main__":
    main()


def focused_route(world: World, task_id: str, records: list[dict], policy, max_steps: int = 120):
    """Gold-aware feasibility with an agent that recognises relevance: only steps returning at least one record
    connected to the task's network count, ranked by new connected records per call (each page is a call)."""
    from revenuescope.diagnostics.reachability import Step, derivability_errors, name_words, seed_phrases
    from revenuescope.diagnostics.worlds import LOCAL_ID
    from revenuescope.runner.search import SearchIndex, query_terms
    from revenuescope.runner.visible import group_visible_records
    classes = world.classify(task_id)
    relevant_ids = {r for r, c in classes.items() if c != "unrelated"}
    targets = world.relevant_evidence_sets(task_id)
    objective = world.tasks[task_id]["objective"]
    by_id = {r["record_id"]: r for r in records}
    index = SearchIndex(group_visible_records(records), policy)
    seen, route, calls = set(), [], 0
    for _ in range(max_steps):
        if any(t <= seen for t in targets):
            return calls, route
        texts = [json.dumps(by_id[r]) for r in sorted(seen)]
        ids = sorted({i for text in texts for i in LOCAL_ID.findall(text)})
        queries = set(seed_phrases(objective)) | set(name_words(objective)) | {by_id[r]["title"] for r in seen}
        queries |= {i.split(":", 1)[1] for i in ids}
        cands = [Step("get", i.split(":")[0], i) for i in ids if i in by_id and i not in seen]
        cands += [Step("search", a, q) for a in ("crm", "slack", "finance") for q in sorted(queries)]
        best = None
        for step in cands:
            if step.kind == "get":
                hits, cost = [step.value], 1
            else:
                terms = query_terms(step.value, policy)
                if terms is None:
                    continue
                hits = index.matches(step.app, terms)
                cost = max(1, math.ceil(len(hits) / policy.page_size))
            gain = len((set(hits) - seen) & relevant_ids)
            if gain and (best is None or (gain / cost, -cost) > best[0]):
                best = ((gain / cost, -cost), step, hits, cost)
        if best is None:
            return None, route
        route.append(best[1])
        seen |= set(best[2])
        calls += best[3]
    return None, route


def compare_policies(sizes=(0, 300, 500)) -> dict:
    import dataclasses
    from revenuescope.runner.search import STRICT_AND_V1
    nocap = dataclasses.replace(STRICT_AND_V1, policy_id="strict-and-v2-candidate", max_results=1_000_000)
    out = {}
    for name, policy in (("strict-and-v1 (50-result cap)", STRICT_AND_V1), ("no truncation", nocap)):
        for size in sizes:
            calls = []
            for path in world_dirs(Path(".")):
                world = World.load(path)
                if world.environment_id.startswith("dev"):
                    continue
                for task_id in sorted(world.tasks):
                    records = list(world.records.values()) + (background(world, task_id, size, seed=hash(task_id) % 10_000) if size else [])
                    calls.append(focused_route(world, task_id, records, policy)[0])
            ok = sorted(c for c in calls if c is not None)
            out[f"{name} @ {size or 'original'}"] = {"found": f"{len(ok)}/{len(calls)}", "median": st.median(ok),
                                                     "p90": ok[int(0.9 * len(ok)) - 1], "max": ok[-1]}
    return out


def policy_experiments(sizes=(0, 300, 500)) -> dict:
    """The comparisons behind proposal §7: precise-first greedy routes under strict-and-v1, and key-blind sweeps with and
    without the 50-result truncation."""
    import dataclasses

    from revenuescope.diagnostics import reachability
    from revenuescope.runner import tools as runner_tools
    from revenuescope.runner.search import STRICT_AND_V1
    nocap = dataclasses.replace(STRICT_AND_V1, policy_id="strict-and-v2-candidate", max_results=1_000_000)
    out = {}
    original_name_words = reachability.name_words
    reachability.name_words = lambda objective: []            # multi-word names and IDs only
    try:
        for size in sizes:
            found = 0
            for path in world_dirs(Path(".")):
                world = World.load(path)
                if world.environment_id.startswith("dev"):
                    continue
                for task_id in sorted(world.tasks):
                    records = list(world.records.values()) + (background(world, task_id, size, seed=hash(task_id) % 10_000) if size else [])
                    found += reachability.find_route(world.tasks[task_id]["objective"], records,
                                                     world.relevant_evidence_sets(task_id), targeted=True) is not None
            out[f"precise-first greedy routes found @ {size or 'original'}"] = f"{found}/33"
    finally:
        reachability.name_words = original_name_words
    global ToolEnvironment
    for name, policy in (("strict-and-v1", STRICT_AND_V1), ("no truncation", nocap)):
        ToolEnvironment = lambda recs, policy=policy, **kw: runner_tools.ToolEnvironment(recs, **{**kw, "policy": policy})
        for size in sizes:
            complete = {cap: 0 for cap in (30, 40, 50)}
            for path in world_dirs(Path(".")):
                world = World.load(path)
                if world.environment_id.startswith("dev"):
                    continue
                for task_id in sorted(world.tasks):
                    records = list(world.records.values()) + (background(world, task_id, size, seed=hash(task_id) % 10_000) if size else [])
                    for cap in complete:
                        got = sweep(records, world.tasks[task_id]["objective"], cap)
                        complete[cap] += any(s <= got for s in world.relevant_evidence_sets(task_id))
            out[f"{name} sweep completes evidence @ {size or 'original'}"] = {f"cap {c}": f"{n}/33" for c, n in complete.items()}
    ToolEnvironment = runner_tools.ToolEnvironment
    return out
