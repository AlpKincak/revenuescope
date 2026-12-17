"""Reachability, budget and evidence-necessity analysis for the Condition A proposal (revision 2).

Analysis only: not benchmark, runner or test code, and it makes no model calls.

* Every simulated search runs over model-visible records only (`visible/*.jsonl`) and the public objective.
* Private files are read only to *score* and *classify*:
  - `private/keys/*.json`: which evidence sets are sufficient;
  - `private/world.json` and `private/id_map.json`: whether an annotated record is connected to the task's entities.
* "Derivable" means a query or ID the agent could have formed from the objective or from records already returned.

Search variants compared:
  OR      current SearchSession: any query token matches; field names and values indexed; rank by shared tokens.
  AND     proposed strict-and-v1: every query token must match; title, text and field values indexed; ordered by ID.
  AND+T   AND, with record_type also searchable ("ownership register").
  FILTER  structured: name lookup (title contains phrase), exact field=value filters and record_type filters.
All variants: get_record(app, id) for exact ID lookup; pages of 10, at most 50 results per query (each page is a call).

Run from the repository root:  python3 docs/design/condition-a/reachability.py [--routes ROUTES.md]
"""

import argparse
import glob
import json
import math
import re
from collections import Counter, deque

APPS = ("crm", "slack", "finance")
ID = re.compile(r"\b(?:crm|slack|finance):[A-Za-z0-9_]+")
STOP = {"a", "an", "and", "by", "for", "in", "of", "on", "or", "the", "to", "with"}
SEED_STOP = {"Report", "Include", "Metric", "Reporting", "Attribute", "Ownership", "ACV", "USD", "NOT", "Use", "Only",
             "The", "A", "An", "Count", "Exclude", "For", "If", "Treat", "Open", "Direct", "Indirect", "Committed",
             "Drafts", "Cancelled", "Signed", "Renewal", "Renewals", "Amounts"}
PAGE, CAP = 10, 50


def toks(text):
    return set(re.findall(r"\w+", str(text).casefold()))


def values(x):
    if isinstance(x, dict):
        return [v for item in x.values() for v in values(item)]
    if isinstance(x, list):
        return [v for item in x for v in values(item)]
    return [] if x is None else [str(x)]


def pages(n):
    return max(1, math.ceil(min(n, CAP) / PAGE))


class World:
    def __init__(self, env):
        self.env = env
        self.records = {}
        for app in APPS:
            for line in open(f"{env}visible/{app}.jsonl"):
                if line.strip():
                    r = json.loads(line)
                    self.records[r["record_id"]] = r
        self.types_by_app = {}
        for r in self.records.values():
            self.types_by_app.setdefault(r["app"], set()).add(r["record_type"])
        self.world = json.load(open(f"{env}private/world.json"))
        self.id_map = {m["local_id"]: m["canonical_id"] for m in json.load(open(f"{env}private/id_map.json"))["mappings"]}


class Engine:
    """One search variant over one world. search() returns (record_ids, calls)."""

    def __init__(self, world, variant):
        self.w, self.v = world, variant
        self.index = {}
        for rid, r in world.records.items():
            base = [r.get("title", ""), r.get("text", "")]
            if variant == "OR":
                text = " ".join(base + [json.dumps(r.get("fields", {}), sort_keys=True)])
            else:
                text = " ".join(base + values(r.get("fields", {})))
                if variant == "AND+T":
                    text += " " + r["record_type"].replace("_", " ")
            self.index[rid] = toks(text)

    def query(self, app, q):
        terms = toks(q)
        if self.v != "OR":
            terms = {t for t in terms if t not in STOP and len(t) > 1}
        if not terms:
            return [], 1
        ids = [i for i in sorted(self.w.records) if i.startswith(app + ":")]
        if self.v == "OR":
            scored = sorted((-len(self.index[i] & terms), i) for i in ids)
            hits = [i for s, i in scored if s < 0]
        else:
            hits = [i for i in ids if terms <= self.index[i]]
        return hits[:CAP], pages(len(hits))

    def name(self, app, phrase):
        p = phrase.casefold()
        hits = [i for i in sorted(self.w.records) if i.startswith(app + ":") and p in self.w.records[i]["title"].casefold()]
        return hits[:CAP], pages(len(hits))

    def filter(self, app, field, value):
        hits = []
        for i in sorted(self.w.records):
            if not i.startswith(app + ":"):
                continue
            r = self.w.records[i]
            got = r["record_type"] if field == "record_type" else r.get("fields", {}).get(field)
            if got == value or (isinstance(got, list) and value in got):
                hits.append(i)
        return hits[:CAP], pages(len(hits))

    def get(self, rid):
        return ([rid] if rid in self.w.records else []), 1


def seed_phrases(objective):
    found = []
    for phrase in re.findall(r"[A-Z][\w&'.-]*(?:\s+(?:[A-Z][\w&'.-]*|of|&))*", objective):
        words = [w for w in phrase.split() if w not in SEED_STOP and not w.isupper()]
        while words and words[-1] in {"of", "&"}:
            words.pop()
        name = " ".join(words).strip(" .'")
        if len(name) > 3:
            found.append(name.removesuffix("'s"))
    return list(dict.fromkeys(found))


def name_words(objective):
    """Single capitalised words of the objective (brand names such as "Cobalt"), excluding instruction words."""
    generic = {"Inc", "LLC", "Ltd", "Corp", "Company", "Group", "Holdings", "Division", "Partners", "Systems"}
    words = {w.strip(".,'()").removesuffix("'s") for w in objective.split() if w[:1].isupper() and not w.isupper()}
    return sorted(w for w in words if w not in SEED_STOP and w not in generic and len(w) > 3)


def derivable_actions(engine, objective, seen, card_types, targeted=False):
    """Every action the agent could form from the objective, the environment card and returned records.

    targeted=True keeps only entity-driven actions: name phrases and brand words from the objective, titles of
    returned records, record IDs seen in returned records (search by ID and get_record). No generic words."""
    w, v = engine.w, engine.v
    acts = []
    vocab = set(toks(objective))
    seen_ids, field_values = set(), set()
    for rid in seen:
        r = w.records[rid]
        vocab |= toks(json.dumps(r))
        seen_ids |= set(ID.findall(json.dumps(r)))
        for field, val in r.get("fields", {}).items():
            for x in (val if isinstance(val, list) else [val]):
                if isinstance(x, str):
                    field_values.add((r["app"], field, x))
    for rid in sorted(seen_ids - seen):
        if rid in w.records:
            acts.append(("get_record", rid))
    if targeted:
        names = set(seed_phrases(objective)) | set(name_words(objective)) | {w.records[r]["title"] for r in seen}
        names |= {i.split(":", 1)[1] for i in seen_ids}
        for app in APPS:
            for n in sorted(names):
                acts.append(("search", app, n))
        return acts
    if v in ("OR", "AND", "AND+T"):
        for app in APPS:
            for t in sorted(vocab):
                acts.append(("search", app, t))
            if v == "AND+T":
                for t in sorted(card_types.get(app, ())):
                    acts.append(("search", app, t.replace("_", " ")))
    else:
        phrases = set(seed_phrases(objective)) | {w.records[r]["title"] for r in seen}
        for app in APPS:
            for p in sorted(phrases):
                acts.append(("name", app, p))
            for t in sorted(card_types.get(app, ())):
                acts.append(("filter", app, "record_type", t))
        # field filters: any field name seen in an app, with any ID or value seen anywhere
        fields_by_app = {}
        for (app, field, _x) in field_values:
            fields_by_app.setdefault(app, set()).add(field)
        candidate_values = {x for (_a, _f, x) in field_values} | seen_ids
        for app, fields in sorted(fields_by_app.items()):
            for field in sorted(fields):
                for x in sorted(candidate_values):
                    acts.append(("filter", app, field, x))
    return acts


def run(engine, act):
    kind = act[0]
    if kind == "get_record":
        return engine.get(act[1])
    if kind == "search":
        return engine.query(act[1], act[2])
    if kind == "name":
        return engine.name(act[1], act[2])
    return engine.filter(act[1], act[2], act[3])


def closure(engine, objective, card_types, limit=400):
    """Records reachable at all from public information (unbounded calls): the accessibility test."""
    seen, done = set(), set()
    for _ in range(limit):
        new = False
        for act in derivable_actions(engine, objective, seen, card_types):
            if act in done:
                continue
            done.add(act)
            got, _c = run(engine, act)
            if set(got) - seen:
                seen |= set(got)
                new = True
        if not new:
            break
    return seen


def greedy_route(engine, objective, target_sets, card_types, max_steps=80, targeted=False):
    """Gold-aware feasibility: shortest-ish derivable route covering one target set (greedy on new targets per call)."""
    seen, calls, route = set(), 0, []
    targets = [set(t) for t in target_sets]
    for _ in range(max_steps):
        if any(t <= seen for t in targets):
            return calls, route
        need = set().union(*[t - seen for t in targets])
        best = None
        for act in derivable_actions(engine, objective, seen, card_types, targeted):
            got, c = run(engine, act)
            new_need, new_any = len(set(got) & need), len(set(got) - seen)
            score = (new_need / c, new_any / c, -c)
            if new_any and (best is None or score > best[0]):
                best = (score, act, got, c)
        if best is None:
            return None, route
        seen |= set(best[2])
        calls += best[3]
        route.append((best[1], best[3], sorted(set(best[2]) & need)))
    return (calls if any(t <= seen for t in targets) else None), route


def crawler(engine, objective, target_sets):
    """Key-blind baseline 1: names from the objective, then follow every referenced ID (AND/OR variants)."""
    seen, queued, q, calls, first = set(), set(), deque(), 0, None
    for name in seed_phrases(objective):
        q.extend(("search", app, name) for app in APPS)
    while q and calls < 400:
        act = q.popleft()
        got, c = run(engine, act)
        calls += c
        for rid in got:
            if rid in seen:
                continue
            seen.add(rid)
            for ref in sorted(set(ID.findall(json.dumps(engine.w.records[rid]))) - {rid}):
                if ref in queued:
                    continue
                queued.add(ref)
                if ref in engine.w.records and ref not in seen:
                    q.append(("get_record", ref))
                q.extend(("search", app, ref.split(":", 1)[1]) for app in APPS)
        if first is None and any(set(t) <= seen for t in target_sets):
            first = calls
    return first, calls, seen


def enumerate_all(engine, objective, card_types, target_sets):
    """Key-blind baseline 2: retrieve indiscriminately. Returns calls to a sufficient set and to every record."""
    w, v, seen, calls, first = engine.w, engine.v, set(), 0, None
    total = len(w.records)

    def take(act):
        nonlocal calls, first
        got, c = run(engine, act)
        calls += c
        seen.update(got)
        if first is None and any(set(t) <= seen for t in target_sets):
            first = calls

    if v == "OR":
        for app in APPS:
            take(("search", app, objective))
    elif v in ("AND+T", "FILTER"):
        for app in APPS:
            for t in sorted(card_types.get(app, ())):
                take(("search", app, t.replace("_", " ")) if v == "AND+T" else ("filter", app, "record_type", t))
    queried = set()
    for _ in range(300):   # then: most frequent unqueried token among seen records, in every app
        if len(seen) == total:
            break
        if v == "FILTER":
            refs = sorted({r for s in seen for r in ID.findall(json.dumps(w.records[s]))} - seen)
            if not refs:
                break
            take(("get_record", refs[0]))
            continue
        freq = Counter(t for s in sorted(seen) for t in toks(" ".join([w.records[s]["title"], w.records[s]["text"]]
                                                                + values(w.records[s].get("fields", {})))))
        if not seen:
            freq = Counter({t: 1 for t in toks(seed_phrases(objective)[0] if seed_phrases(objective) else objective)})
        options = [t for t, _n in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
                   if t not in queried and t not in STOP and len(t) > 1]
        if not options:
            break
        token = options[0]
        queried.add(token)
        for app in APPS:
            take(("search", app, token))
    return first, calls, len(seen)


def generic_sweep(engine, objective, budget):
    """Key-blind baseline 3, "grab everything": broad words first (four-digit years and the statuses "open"/"signed" when
    they occur in the objective, then the app ID prefixes crm/finance/slack seen in any result), then the most frequent
    unqueried token among returned records. Each query runs in every app; every page is a call."""
    w, seen, calls, queried = engine.w, set(), 0, set()
    obj = toks(objective)
    plan = sorted(t for t in obj if t.isdigit() and len(t) == 4) + [t for t in ("open", "signed") if t in obj] + list(APPS)
    while calls < budget:
        if plan:
            token = plan.pop(0)
        else:
            freq = Counter(t for r in sorted(seen) for t in toks(" ".join([w.records[r]["title"], w.records[r]["text"]]
                                                                + values(w.records[r].get("fields", {})))))
            options = [t for t, _n in sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
                       if t not in queried and t not in STOP and len(t) > 1]
            if not options:
                break
            token = options[0]
        if token in queried:
            continue
        queried.add(token)
        for app in APPS:
            hits, c = engine.query(app, token)
            for page in range(c):
                if calls >= budget:
                    break
                calls += 1
                seen.update(hits[page * PAGE:(page + 1) * PAGE])
    return seen


def classify(world, key):
    """Evidence necessity classes for every visible record (uses private world/id_map; analysis only)."""
    anchors = set()

    def walk(expr):
        (op, arg), = expr.items()
        if op in ("all", "any"):
            for x in arg:
                walk(x)
        elif op == "not":
            walk(arg)
        elif op in ("in_scope", "channel"):
            anchors.add(arg["anchor"])

    walk(key["rule_spec"]["predicate"])
    adj = {}
    for e in world.world["relationships"]:
        if e["relation_type"] in ("owns", "reseller_for"):
            adj.setdefault(e["source_id"], set()).add(e["target_id"])
            adj.setdefault(e["target_id"], set()).add(e["source_id"])
    comp, q = set(anchors), deque(anchors)
    while q:
        for n in adj.get(q.popleft(), ()):
            if n not in comp:
                comp.add(n)
                q.append(n)
    fin = {f["id"]: f for f in world.world["financial_records"]}
    related_fin = {i for i, f in fin.items() if f["end_customer_id"] in comp or f["contracting_party_id"] in comp}
    G = set(key["included_canonical_ids"])
    out = {}
    for rid, r in world.records.items():
        mapped = {world.id_map[x] for x in set(ID.findall(json.dumps(r))) | {rid} if x in world.id_map}
        if world.id_map.get(rid) in G:
            out[rid] = "in-scope record"
        elif mapped & (comp | related_fin):
            out[rid] = "connected"
        elif not mapped:
            out[rid] = "unmapped"
        else:
            out[rid] = "unrelated"
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--routes", help="write every held-out task's AND route to this Markdown file")
    args = ap.parse_args()
    variants = ("OR", "AND", "AND+T", "FILTER")
    card = {}
    for env in sorted(glob.glob("data/*/*/")) + ["fixtures/atlas/"]:
        for app, ts in World(env).types_by_app.items():
            card.setdefault(app, set()).update(ts)
    rows, routes = [], []
    for env in sorted(glob.glob("data/heldout/*/")) + sorted(glob.glob("data/pilot/*/")):
        w = World(env)
        engines = {v: Engine(w, v) for v in variants}
        for kp in sorted(glob.glob(f"{env}private/keys/*.json")):
            key = json.load(open(kp))
            obj = json.load(open(kp.replace("private/keys", "visible/tasks")))["objective"]
            sets = [set(s) for s in key["sufficient_evidence_sets"]]
            cls = classify(w, key)
            minimal = min(sets, key=lambda x: (len(x), sorted(x)))
            relevant_sets = [{r for r in s if cls[r] in ("in-scope record", "connected")} for s in sets]
            row = {"task": key["task_id"], "split": env.split("/")[1], "world": len(w.records), "min_set": len(minimal),
                   "classes": Counter(cls[r] for r in sorted(minimal)),
                   "unrelated": sorted(r for r in minimal if cls[r] not in ("in-scope record", "connected"))}
            for v in variants:
                e = engines[v]
                reach = closure(e, obj, card)
                g_calls, g_route = greedy_route(e, obj, sets, card)
                r_calls, _r = greedy_route(e, obj, relevant_sets, card)
                k_first, k_all, k_seen = enumerate_all(e, obj, card, sets)
                row[v] = dict(accessible=any(s <= reach for s in sets),
                              unreachable=sorted(set().union(*sets) - reach), gold=g_calls, gold_relevant=r_calls,
                              enum_first=k_first, enum_all=k_all if k_seen == len(w.records) else None)
                if v == "AND":
                    row[v]["targeted"], t_route = greedy_route(e, obj, sets, card, targeted=True)
                    row[v]["targeted_relevant"], tr_route = greedy_route(e, obj, relevant_sets, card, targeted=True)
                if v in ("OR", "AND"):
                    c_first, _c, c_seen = crawler(e, obj, sets)
                    row[v]["crawler"] = c_first
                    if v == "AND":
                        row["crawler_missed"] = sorted(min((s - c_seen for s in sets), key=len))
                if v == "AND":
                    routes.append((key["task_id"], row[v]["targeted_relevant"], tr_route, g_calls, g_route,
                                   row["unrelated"]))
            rows.append(row)
    coverage = {}
    for env in sorted(glob.glob("data/heldout/*/")) + sorted(glob.glob("data/pilot/*/")):
        w = World(env)
        e = Engine(w, "AND")
        for kp in sorted(glob.glob(f"{env}private/keys/*.json")):
            key = json.load(open(kp))
            obj = json.load(open(kp.replace("private/keys", "visible/tasks")))["objective"]
            sets = [set(x) for x in key["sufficient_evidence_sets"]]
            coverage[key["task_id"]] = {str(b): {"fraction": len(got) / len(w.records), "sufficient": any(x <= got for x in sets)}
                                        for b in (10, 15, 20, 25, 30, 40) for got in [generic_sweep(e, obj, b)]}
            coverage[key["task_id"]]["first_sufficient"] = next(
                (b for b in range(1, 61) if any(x <= generic_sweep(e, obj, b) for x in sets)), None)
    print(json.dumps({"tasks": rows, "budget_coverage": coverage}, sort_keys=True,
                     default=lambda o: dict(o) if isinstance(o, Counter) else str(o)))
    if args.routes:
        with open(args.routes, "w") as fh:
            fh.write("# Evidence routes for every pilot and held-out task (strict conjunctive search)\n\n"
                     "Generated by `reachability.py`. Two routes per task, both using only information visible to an "
                     "agent. The *targeted* route is entity-driven: names or brand words from the objective, titles "
                     "of returned records, and record IDs seen in returned records. The *shortest* route may also use "
                     "broad words that appear in the objective or in returned records (for example a year or a status). "
                     "The key is used only to choose the next derivable step; an agent never sees it.\n")
            def write(route):
                for i, (act, c, newly) in enumerate(route, 1):
                    desc = (f"`get_record({act[1]})`" if act[0] == "get_record"
                            else f"`search_{act[1]}(\"{act[2]}\")`")
                    fh.write(f"{i}. {desc}: {c} call(s); new evidence: {', '.join(newly) or 'none (expands what is known)'}\n")
            for task, t_calls, t_route, g_calls, g_route, unrelated in routes:
                fh.write(f"\n## {task}\n\n**Targeted route to the task-relevant evidence: {t_calls} calls.**\n\n")
                write(t_route)
                fh.write(f"\n**Shortest derivable route to a complete annotated evidence set: {g_calls} calls.** "
                         f"Annotated records not connected to the task's entities: {', '.join(unrelated) or 'none'}.\n\n")
                write(g_route)


if __name__ == "__main__":
    main()
