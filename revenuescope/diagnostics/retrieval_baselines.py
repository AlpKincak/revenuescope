"""Answer-unaware retrieval baselines for Condition A (ADR-0006 D2; ADR-0007 P-7 selectivity margin).

These strategies never read an answer key. They measure what an agent with no sense of relevance can retrieve under
a search policy and a call budget, to set against the answer-aware reachability routes in ``reachability.py``.

* ``sweep``: broad words from the objective (four-digit years; "open" or "signed" when present), then app ID
  prefixes, then the most frequent unqueried word among returned records. Each query runs in every app and every page
  is a call.
* ``crawler``: names from the objective, then every ID found in returned records (``get_record`` and an ID search in
  every app).
"""

import json
from collections import deque

from revenuescope.runner.search import STRICT_AND_V1, SearchPolicy, tokens
from revenuescope.runner.tools import ToolEnvironment

from .worlds import APPS, LOCAL_ID


def sweep(records: list[dict], objective: str, budget: int, policy: SearchPolicy = STRICT_AND_V1, *,
          env: ToolEnvironment | None = None) -> set[str]:
    """``env`` (a json-format environment) lets a caller read the calls afterwards from ``env.trace``."""
    env = env or ToolEnvironment(records, policy=policy, max_retrieval_calls=budget)
    by_id = {r["record_id"]: r for r in records}
    seen, queried = set(), set()
    plan = sorted(t for t in tokens(objective) if t.isdigit() and len(t) == 4)
    plan += [t for t in ("open", "signed") if t in tokens(objective)] + list(APPS)
    while not env.retrieval_exhausted:
        if plan:
            word = plan.pop(0)
        else:
            freq: dict[str, int] = {}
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
        for app in APPS:
            cursor = None
            while not env.retrieval_exhausted:
                result = env.call(f"search_{app}", {"query": word, "cursor": cursor})
                seen |= {r["record_id"] for r in result.get("records") or []}
                cursor = result.get("next_cursor")
                if not cursor:
                    break
    return seen


def crawler(records: list[dict], objective: str, budget: int, policy: SearchPolicy = STRICT_AND_V1, *,
            env: ToolEnvironment | None = None) -> set[str]:
    from .reachability import seed_phrases

    env = env or ToolEnvironment(records, policy=policy, max_retrieval_calls=budget)
    by_id = {r["record_id"]: r for r in records}
    seen, queued, queue = set(), set(), deque()
    for name in seed_phrases(objective):
        queue.extend(("search", app, name) for app in APPS)
    while queue and not env.retrieval_exhausted:
        kind, app, value = queue.popleft()
        if kind == "get":
            result = env.call("get_record", {"app": app, "record_id": value})
            got = [value] if result.get("record") else []
        else:
            got, cursor = [], None
            while not env.retrieval_exhausted:
                result = env.call(f"search_{app}", {"query": value, "cursor": cursor})
                got += [r["record_id"] for r in result.get("records") or []]
                cursor = result.get("next_cursor")
                if not cursor:
                    break
        for record_id in got:
            if record_id in seen:
                continue
            seen.add(record_id)
            for ref in sorted(set(LOCAL_ID.findall(json.dumps(by_id[record_id]))) - {record_id}):
                if ref in queued:
                    continue
                queued.add(ref)
                if ref in by_id and ref not in seen:
                    queue.append(("get", ref.split(":", 1)[0], ref))
                queue.extend(("search", a, ref.split(":", 1)[1]) for a in APPS)
    return seen


def baselines(world, task_id: str, budget: int, policy: SearchPolicy) -> dict:
    """Both baselines on one task: share of the world retrieved, and whether the task-relevant evidence is complete."""
    records = list(world.records.values())
    objective = world.tasks[task_id]["objective"]
    relevant = world.relevant_evidence_sets(task_id)
    out = {}
    for name, strategy in (("sweep", sweep), ("crawler", crawler)):
        got = strategy(records, objective, budget, policy)
        out[name] = {"world_fraction": len(got) / len(records), "relevant_complete": any(s <= got for s in relevant)}
    return out
