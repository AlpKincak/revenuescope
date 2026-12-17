"""Analysis for the Condition A design proposal. Not part of the benchmark, the runner or the tests.

Uses only model-visible files (visible/ records and public tasks) to run the search, and reads each task's
private key solely to *score* what was retrieved (sufficient_evidence_sets). Makes no model calls.

Probe 1  current search (revenuescope.runner.environment.SearchSession: any-token match, field names indexed,
         page 10, cap 50): paste the whole objective as the query, drain every page in each app.
Probe 2  candidate strict search (all query tokens must match; title, text and field VALUES indexed, not field
         names): repeat probe 1, then run an agent-free crawler that starts from capitalised name phrases in the
         objective and follows only record IDs that appear in returned records (get_record on each, plus a search
         for the ID in every app). The crawler is deliberately naive: its call counts are an upper bound on what a
         competent agent needs, and a miss means "not reachable by names and references alone", not "unreachable".

Run from the repository root:  uv run --locked python docs/design/condition-a/search_probe.py
"""

import glob
import json
import re
from collections import deque

from revenuescope.runner.environment import SearchSession

APPS = ("crm", "slack", "finance")
ID = re.compile(r"\b(?:crm|slack|finance):[A-Za-z0-9_]+")
STOP = {"Report", "Include", "Metric", "Reporting", "Attribute", "Ownership", "ACV", "USD", "NOT", "Use", "Only",
        "The", "A", "An", "Count", "Exclude", "For", "If", "Treat", "Open", "Direct", "Indirect", "Committed",
        "Drafts", "Cancelled", "Signed", "Renewal", "Renewals", "Amounts"}


def tokens(text):
    return set(re.findall(r"\w+", text.casefold()))


def values(x):
    if isinstance(x, dict):
        return " ".join(values(v) for v in x.values())
    if isinstance(x, list):
        return " ".join(values(v) for v in x)
    return "" if x is None else str(x)


class StrictSearch:
    def __init__(self, records):
        self.records = {r["record_id"]: r for r in records}
        self.index = {i: tokens(" ".join([r.get("title", ""), r.get("text", ""), values(r.get("fields", {}))]))
                      for i, r in self.records.items()}
        self.calls = 0

    def search(self, app, query):
        terms, out = tokens(query), []
        hits = sorted(i for i in self.records if i.startswith(app + ":") and terms and terms <= self.index[i])[:50]
        for start in range(0, max(len(hits), 1), 10):
            self.calls += 1
            out += hits[start:start + 10]
            if start + 10 >= len(hits):
                break
        return out

    def get(self, record_id):
        self.calls += 1
        return [record_id] if record_id in self.records else []


def seeds(objective):
    found = []
    for phrase in re.findall(r"[A-Z][\w&'.-]*(?:\s+(?:[A-Z][\w&'.-]*|of|&))*", objective):
        words = [w for w in phrase.split() if w not in STOP and not w.isupper()]
        while words and words[-1] in {"of", "&"}:
            words.pop()
        name = " ".join(words).strip(" .'")
        if len(name) > 3:
            found.append(name.removesuffix("'s"))
    return list(dict.fromkeys(found))


def crawl(records, objective, evidence_sets, budget=400):
    s, seen, queued, queue, first = StrictSearch(records), set(), set(), deque(), None
    for name in seeds(objective):
        queue.extend(("search", app, name) for app in APPS)
    while queue and s.calls < budget:
        op = queue.popleft()
        for rid in (s.search(op[1], op[2]) if op[0] == "search" else s.get(op[1])):
            if rid in seen:
                continue
            seen.add(rid)
            for ref in set(ID.findall(json.dumps(s.records[rid]))) - {rid}:
                if ref in queued:
                    continue
                queued.add(ref)
                if ref in s.records and ref not in seen:
                    queue.append(("get", ref))
                queue.extend(("search", app, ref.split(":", 1)[1]) for app in APPS)
        if first is None and any(set(e) <= seen for e in evidence_sets):
            first = s.calls
    return first, s.calls, len(seen)


def drain_current(records, query):
    session, got = SearchSession(records, max_tool_calls=10_000), set()
    for app in APPS:
        cursor = None
        while True:
            result = session.search(app, query, cursor)
            if result["error"]:
                break
            got |= {r["record_id"] for r in result["records"]}
            cursor = result["next_cursor"]
            if cursor is None:
                break
    return got, len(session.trace)


def main():
    rows = []
    for env in sorted(glob.glob("data/*/*/")):
        records = [json.loads(line) for app in APPS for line in open(f"{env}visible/{app}.jsonl") if line.strip()]
        for key_path in sorted(glob.glob(f"{env}private/keys/*.json")):
            key = json.load(open(key_path))
            task = json.load(open(key_path.replace("private/keys", "visible/tasks")))
            sets = [set(e) for e in key["sufficient_evidence_sets"]]
            cur, cur_calls = drain_current(records, task["objective"])
            strict = StrictSearch(records)
            strict_hits = {i for app in APPS for i in strict.search(app, task["objective"])}
            first, closure, seen = crawl(records, task["objective"], sets)
            rows.append(dict(task=key["task_id"], split=task["environment_id"].split("_")[0], world=len(records),
                             cur_recs=len(cur), cur_calls=cur_calls, cur_complete=any(e <= cur for e in sets),
                             strict_complete=any(e <= strict_hits for e in sets), strict_recs=len(strict_hits),
                             crawl_first=first, crawl_closure=closure, crawl_seen=seen,
                             min_set=min(len(e) for e in sets)))
    print("| task | records | min evidence set | current search: objective pasted | strict search: objective pasted"
          " | strict search: crawler reaches evidence after |")
    print("|---|---:|---:|---|---|---:|")
    for r in rows:
        print(f"| {r['task']} | {r['world']} | {r['min_set']} | {r['cur_recs']} records in {r['cur_calls']} calls, "
              f"evidence {'complete' if r['cur_complete'] else 'incomplete'} | {r['strict_recs']} records | "
              f"{r['crawl_first'] if r['crawl_first'] is not None else 'not reached'} |")
    for split in ("pilot", "heldout"):
        sub = [r for r in rows if r["split"] == split]
        reached = sorted(r["crawl_first"] for r in sub if r["crawl_first"] is not None)
        print(f"\n{split}: current search, objective pasted -> complete evidence on "
              f"{sum(r['cur_complete'] for r in sub)}/{len(sub)} tasks; strict search, objective pasted -> "
              f"{sum(r['strict_complete'] for r in sub)}/{len(sub)}; crawler reaches evidence on {len(reached)}/{len(sub)}"
              + (f" (calls: min {reached[0]}, median {reached[len(reached) // 2]}, max {reached[-1]})" if reached else ""))


if __name__ == "__main__":
    main()
