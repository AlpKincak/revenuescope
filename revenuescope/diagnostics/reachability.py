"""Deterministic evidence-reachability acceptance test (ADR-0006, D2 and the D5 budget rule).

For every task in the dataset, three routes are found and checked:

* **targeted, task-relevant**: entity-driven steps only (names or brand words from the objective, titles of returned
  records, record IDs seen in returned records), until the annotated evidence restricted to in-scope and connected
  records is retrieved;
* **targeted, complete**: the same steps, until a complete annotated sufficient evidence set is retrieved;
* **shortest**: any derivable step, including broad words from the objective or returned records.

A route is found greedily *using the answer key* (gold-aware feasibility) but accepted only if an independent checker
confirms every step was derivable from information an agent could see. Every route is executed through the production
``ToolEnvironment``, so each call is counted exactly as in Condition A.

Acceptance: every targeted-complete and shortest route fits in half the retrieval cap, and the D5 rule, max(3 ×
longest targeted-relevant route, 2 × longest targeted-complete route) rounded up to a multiple of 5, equals the
ADR-0006 cap. This is a property of the dataset and tools, not of any model, and it never runs a model.

    python -m revenuescope.diagnostics.reachability --root . [--output report.json]
"""

import argparse
import json
import math
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from revenuescope.runner.search import STRICT_AND_V1, SearchIndex, SearchPolicy, query_terms, tokens
from revenuescope.runner.tools import RETRIEVAL_BUDGET, ToolEnvironment
from revenuescope.runner.visible import group_visible_records

from .worlds import LOCAL_ID, World, world_dirs

_SEED_STOP = {"Report", "Include", "Metric", "Reporting", "Attribute", "Ownership", "ACV", "USD", "NOT", "Use", "Only",
              "The", "A", "An", "Count", "Exclude", "For", "If", "Treat", "Open", "Direct", "Indirect", "Committed",
              "Drafts", "Cancelled", "Signed", "Renewal", "Renewals", "Amounts"}
_GENERIC = {"Inc", "LLC", "Ltd", "Corp", "Company", "Group", "Holdings", "Division", "Partners", "Systems"}


@dataclass(frozen=True)
class Step:
    kind: str     # "search" or "get"
    app: str
    value: str    # the query, or the record ID


def seed_phrases(objective: str) -> list[str]:
    found = []
    for phrase in re.findall(r"[A-Z][\w&'.-]*(?:\s+(?:[A-Z][\w&'.-]*|of|&))*", objective):
        words = [w for w in phrase.split() if w not in _SEED_STOP and not w.isupper()]
        while words and words[-1] in {"of", "&"}:
            words.pop()
        name = " ".join(words).strip(" .'")
        if len(name) > 3:
            found.append(name.removesuffix("'s"))
    return list(dict.fromkeys(found))


def name_words(objective: str) -> list[str]:
    words = {w.strip(".,'()").removesuffix("'s") for w in objective.split() if w[:1].isupper() and not w.isupper()}
    return sorted(w for w in words if w not in _SEED_STOP and w not in _GENERIC and len(w) > 3)


def _visible_text(record: dict) -> str:
    return json.dumps(record, ensure_ascii=False)


def derivability_errors(objective: str, records: list[dict], route: list[Step], policy: SearchPolicy = STRICT_AND_V1) -> list[str]:
    """Check a route uses only the objective and earlier results. An empty list means fully derivable."""
    by_id = {r["record_id"]: r for r in records}
    env = ToolEnvironment(records, policy=policy, max_retrieval_calls=10_000)
    known_tokens, known_ids, errors = tokens(objective), set(), []
    for n, step in enumerate(route):
        if step.kind == "search":
            terms = query_terms(step.value, policy)
            if terms is None or not terms <= known_tokens:
                errors.append(f"step {n}: query {step.value!r} uses words not yet visible")
            returned = _drain(env, step.app, step.value)
        elif step.kind == "get":
            if step.value not in known_ids:
                errors.append(f"step {n}: {step.value} was not seen before it was fetched")
            result = env.call("get_record", {"app": step.app, "record_id": step.value})
            returned = [result["record"]["record_id"]] if result.get("record") else []
        else:
            errors.append(f"step {n}: unknown step kind {step.kind!r}")
            continue
        for record_id in returned:
            text = _visible_text(by_id[record_id])
            known_tokens |= tokens(text)
            known_ids |= set(LOCAL_ID.findall(text))
    return errors


def _drain(env: ToolEnvironment, app: str, query: str) -> list[str]:
    found, cursor = [], None
    while True:
        result = env.call(f"search_{app}", {"query": query, "cursor": cursor})
        if result["error"]:
            return found
        found += [r["record_id"] for r in result["records"]]
        cursor = result["next_cursor"]
        if cursor is None:
            return found


def execute(records: list[dict], route: list[Step], policy: SearchPolicy = STRICT_AND_V1) -> tuple[int, set[str]]:
    """Run a route through the production tools. Returns (retrieval calls counted, retrieved record IDs)."""
    env = ToolEnvironment(records, policy=policy, max_retrieval_calls=10_000)
    for step in route:
        if step.kind == "search":
            _drain(env, step.app, step.value)
        else:
            env.call("get_record", {"app": step.app, "record_id": step.value})
    retrieved = {rid for e in env.trace if e["error"] is None and e["tool_name"] != "submit_answer"
                 for rid in e["result_record_ids"]}
    return env.accounting()["retrieval_calls_counted"], retrieved


def find_route(objective: str, records: list[dict], targets: list[set[str]], *, targeted: bool,
               policy: SearchPolicy = STRICT_AND_V1, max_steps: int = 80) -> list[Step] | None:
    """Greedy gold-aware route: each step is the derivable step with the most new target records per call."""
    by_id = {r["record_id"]: r for r in records}
    index = SearchIndex(group_visible_records(records), policy)
    seen: set[str] = set()
    route: list[Step] = []
    for _ in range(max_steps):
        if any(t <= seen for t in targets):
            return route
        need = set().union(*[t - seen for t in targets])
        texts = [_visible_text(by_id[r]) for r in sorted(seen)]
        seen_ids = sorted({i for text in texts for i in LOCAL_ID.findall(text)})
        if targeted:
            queries = set(seed_phrases(objective)) | set(name_words(objective)) | {by_id[r]["title"] for r in seen}
            queries |= {i.split(":", 1)[1] for i in seen_ids}
        else:
            queries = tokens(objective).union(*[tokens(text) for text in texts]) if texts else tokens(objective)
        candidates = [Step("get", i.split(":", 1)[0], i) for i in seen_ids if i in by_id and i not in seen]
        candidates += [Step("search", app, q) for app in ("crm", "slack", "finance") for q in sorted(queries)]
        best = None
        for step in candidates:
            if step.kind == "get":
                hits, cost = [step.value], 1
            else:
                terms = query_terms(step.value, policy)
                if terms is None:
                    continue
                hits = index.matches(step.app, terms)
                cost = max(1, math.ceil(len(hits) / policy.page_size))
            new_any = len(set(hits) - seen)
            if not new_any:
                continue
            score = (len(set(hits) & need) / cost, new_any / cost, -cost)
            if best is None or score > best[0]:
                best = (score, step, hits)
        if best is None:
            return None
        route.append(best[1])
        seen |= set(best[2])
    return route if any(t <= seen for t in targets) else None


def task_report(world: World, task_id: str, policy: SearchPolicy, cap: int) -> dict:
    objective = world.tasks[task_id]["objective"]
    records = list(world.records.values())
    complete = [set(s) for s in world.keys[task_id]["sufficient_evidence_sets"]]
    relevant = world.relevant_evidence_sets(task_id)
    report = {"task_id": task_id, "records": len(records), "smallest_annotated_set": min(len(s) for s in complete)}
    failures = []
    for name, targets, targeted in (("targeted_relevant", relevant, True), ("targeted_complete", complete, True),
                                    ("shortest_complete", complete, False)):
        route = find_route(objective, records, targets, targeted=targeted, policy=policy)
        if route is None:
            report[name] = None
            failures.append(f"{task_id}: no derivable {name} route")
            continue
        errors = derivability_errors(objective, records, route, policy)
        calls, retrieved = execute(records, route, policy)
        reached = any(t <= retrieved for t in targets)
        report[name] = {"calls": calls, "steps": [asdict(s) for s in route]}
        failures += [f"{task_id} {name}: {e}" for e in errors]
        if not reached:
            failures.append(f"{task_id} {name}: route does not retrieve its target when executed")
        if name != "targeted_relevant" and calls > cap // 2:
            failures.append(f"{task_id} {name}: {calls} calls exceed half the cap ({cap // 2})")
    report["failures"] = failures
    return report


def acceptance(root: Path, *, cap: int = RETRIEVAL_BUDGET, policy: SearchPolicy = STRICT_AND_V1) -> dict:
    tasks = []
    for path in world_dirs(root):
        world = World.load(path)
        tasks += [task_report(world, task_id, policy, cap) for task_id in sorted(world.tasks)]
    longest = {name: max((t[name]["calls"] for t in tasks if t[name]), default=0)
               for name in ("targeted_relevant", "targeted_complete", "shortest_complete")}
    rule_value = 5 * math.ceil(max(3 * longest["targeted_relevant"], 2 * longest["targeted_complete"]) / 5)
    failures = [f for t in tasks for f in t["failures"]]
    if rule_value != cap:
        failures.append(f"The D5 budget rule gives {rule_value}, but ADR-0006 fixes the cap at {cap}")
    return {
        "check": "Condition A evidence reachability (ADR-0006 D2, D5); deterministic, no model",
        "search_policy": policy.policy_id, "search_policy_sha256": policy.sha256, "cap": cap,
        "tasks_checked": len(tasks), "longest_routes": longest, "rule_value": rule_value,
        "passed": not failures, "failures": failures, "tasks": tasks,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path)
    parser.add_argument("--dataset", choices=("v0.1.1", "v0.2"), default="v0.1.1")
    parser.add_argument("--cap-splits", default="pilot,heldout", help="v0.2: splits whose routes set the cap")
    args = parser.parse_args()
    if args.dataset == "v0.2":
        report = acceptance_v2(args.root, cap_splits=tuple(args.cap_splits.split(",")))
        if args.output:
            args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"{len(report['tasks'])} tasks; longest focused route {report['longest_focused_route']} calls "
              f"(splits {','.join(report['cap_splits'])}); budget rule gives {report['rule_value']}; "
              f"selectivity margin {report['selectivity_margin']}; "
              + ("all routes derivable and within limits" if report["passed"] else f"{len(report['failures'])} failure(s)"))
        for failure in report["failures"]:
            print("FAIL", failure)
        return 0 if report["passed"] else 1
    report = acceptance(args.root)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    longest = report["longest_routes"]
    verdict = "all routes derivable and within half the cap" if report["passed"] else f"{len(report['failures'])} failure(s)"
    print(f"{report['tasks_checked']} tasks; longest routes: targeted relevant {longest['targeted_relevant']}, "
          f"targeted complete {longest['targeted_complete']}, shortest {longest['shortest_complete']} calls; "
          f"budget rule gives {report['rule_value']} (cap {report['cap']}); {verdict}")
    for failure in report["failures"]:
        print("FAIL", failure)
    return 0 if report["passed"] else 1



# ---- v0.2 (ADR-0007, P-7) ----------------------------------------------------------------------------------------

def focused_route(world: World, task_id: str, policy: SearchPolicy, max_steps: int = 120) -> tuple[int | None, list[Step]]:
    """Gold-aware feasibility with relevance awareness: each step is a derivable entity-driven step (names from the
    objective, titles of returned records, IDs seen in returned records) that returns at least one record connected to
    the task's network; steps are ranked by new connected records per call (each page is one call)."""
    classes = world.classify(task_id)
    relevant_ids = {r for r, c in classes.items() if c != "unrelated"}
    targets = world.relevant_evidence_sets(task_id)
    objective = world.tasks[task_id]["objective"]
    records = list(world.records.values())
    by_id = world.records
    index = SearchIndex(group_visible_records(records), policy)
    seen: set[str] = set()
    route: list[Step] = []
    calls = 0
    for _ in range(max_steps):
        if any(t <= seen for t in targets):
            return calls, route
        texts = [_visible_text(by_id[r]) for r in sorted(seen)]
        ids = sorted({i for text in texts for i in LOCAL_ID.findall(text)})
        queries = set(seed_phrases(objective)) | set(name_words(objective)) | {by_id[r]["title"] for r in seen}
        queries |= {i.split(":", 1)[1] for i in ids}
        candidates = [Step("get", i.split(":", 1)[0], i) for i in ids if i in by_id and i not in seen]
        candidates += [Step("search", app, q) for app in ("crm", "slack", "finance") for q in sorted(queries)]
        best = None
        for step in candidates:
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


ROUTE_LIMIT_V02 = 25


def acceptance_v2(root: Path, *, cap_splits: tuple[str, ...] = ("pilot", "heldout")) -> dict:
    """ADR-0007 P-7: cap = smallest multiple of 5 >= 2 x longest focused route over the calibration (pilot) and
    evaluation (heldout) worlds; every focused route <= 25 calls and derivable. Development worlds are reported too."""
    from revenuescope.runner.search import STRICT_AND_V2
    from .retrieval_baselines import sweep

    policy = STRICT_AND_V2
    tasks, failures = [], []
    for path in world_dirs(root):
        world = World.load(path)
        split = world.environment_id.split("_", 1)[0]
        for task_id in sorted(world.tasks):
            calls, route = focused_route(world, task_id, policy)
            row = {"task_id": task_id, "split": split, "records": len(world.records), "focused_calls": calls,
                   "steps": [asdict(s) for s in route]}
            if calls is None:
                failures.append(f"{task_id}: no focused route reaches the task-relevant evidence")
            else:
                errors = derivability_errors(world.tasks[task_id]["objective"], list(world.records.values()), route, policy)
                executed, retrieved = execute(list(world.records.values()), route, policy)
                if errors:
                    failures += [f"{task_id}: {e}" for e in errors]
                if executed != calls or not any(t <= retrieved for t in world.relevant_evidence_sets(task_id)):
                    failures.append(f"{task_id}: focused route does not reproduce when executed")
                if calls > ROUTE_LIMIT_V02:
                    failures.append(f"{task_id}: focused route of {calls} calls exceeds {ROUTE_LIMIT_V02} (world needs revision)")
            tasks.append(row)
    capped = [t["focused_calls"] for t in tasks if t["split"] in cap_splits and t["focused_calls"] is not None]
    cap = 5 * math.ceil(2 * max(capped) / 5) if capped else None
    margin = {}
    if cap is not None:
        complete = total = 0
        for path in world_dirs(root):
            world = World.load(path)
            if world.environment_id.split("_", 1)[0] not in cap_splits:
                continue
            for task_id in sorted(world.tasks):
                got = sweep(list(world.records.values()), world.tasks[task_id]["objective"], cap, policy)
                complete += any(s <= got for s in world.relevant_evidence_sets(task_id))
                total += 1
        margin = {"key_blind_sweep_completes_relevant_evidence": f"{complete}/{total}", "cap": cap}
    return {"check": "v0.2 Condition A reachability and budget rule (ADR-0007 P-7); deterministic, no model",
            "search_policy": policy.policy_id, "cap_splits": list(cap_splits), "longest_focused_route": max(capped) if capped else None,
            "rule_value": cap, "route_limit": ROUTE_LIMIT_V02, "selectivity_margin": margin,
            "passed": not failures and cap is not None, "failures": failures, "tasks": tasks}


if __name__ == "__main__":
    raise SystemExit(main())
