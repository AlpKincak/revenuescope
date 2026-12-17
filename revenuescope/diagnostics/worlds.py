"""One world's private view for diagnostics: tasks, keys, anchors, aliases and the look-alike classification.

Classification rule (ADR-0006, D11; proposal revision 2, section 7.1), derived from existing files only:

* the task's *anchors* are the companies its rule tests (``in_scope``/``channel`` anchors);
* the anchors' *network* is every company connected to them by an ``owns`` or ``reseller_for`` relationship, in
  either direction and at any date;
* a financial record is *related* when its end customer or contracting party is in the network;
* a visible record is ``in-scope`` when it is an alias of an answer record, ``connected`` when it denotes or mentions a
  network company or related record, and ``unrelated`` otherwise. Every task rule requires positive network
  membership, so an unrelated record can never be in scope. In v0.1.1 all such annotated records are look-alike
  distractors.
"""

import json
import re
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from revenuescope.data.io import load_id_map, load_keys, load_public_tasks, load_visible, load_world

APPS = ("crm", "slack", "finance")
LOCAL_ID = re.compile(r"\b(?:crm|slack|finance):[A-Za-z0-9_]+")


def rule_anchors(rule_spec: dict) -> set[str]:
    anchors = set()

    def walk(expr: dict) -> None:
        (op, arg), = expr.items()
        if op in ("all", "any"):
            for item in arg:
                walk(item)
        elif op == "not":
            walk(arg)
        elif op in ("in_scope", "channel"):
            anchors.add(arg["anchor"])

    walk(rule_spec["predicate"])
    return anchors


def requires_positive_membership(expr: dict) -> bool:
    """True when every satisfying record must pass an in_scope/channel test outside any negation."""
    (op, arg), = expr.items()
    if op in ("in_scope", "channel"):
        return True
    if op == "all":
        return any(requires_positive_membership(x) for x in arg)
    if op == "any":
        return all(requires_positive_membership(x) for x in arg)
    return False


@dataclass
class World:
    path: Path
    environment_id: str
    records: dict[str, dict]
    tasks: dict[str, dict]
    keys: dict[str, dict]
    graph: dict
    id_map: dict[str, str]

    @classmethod
    def load(cls, path: Path) -> "World":
        path = Path(path)
        visible = load_visible(path)
        records = {r["record_id"]: r for app in APPS for r in visible[app]}
        tasks = {t["task_id"]: t for t in load_public_tasks(path)}
        graph = load_world(path)
        id_map = {m["local_id"]: m["canonical_id"] for m in load_id_map(path)["mappings"]}
        return cls(path, graph["environment_id"], records, tasks, load_keys(path), graph, id_map)

    def aliases(self, canonical_id: str) -> set[str]:
        return {local for local, canon in self.id_map.items() if canon == canonical_id and local in self.records}

    def network(self, task_id: str) -> set[str]:
        anchors = rule_anchors(self.keys[task_id]["rule_spec"])
        adjacent: dict[str, set[str]] = {}
        for edge in self.graph["relationships"]:
            if edge["relation_type"] in ("owns", "reseller_for"):
                adjacent.setdefault(edge["source_id"], set()).add(edge["target_id"])
                adjacent.setdefault(edge["target_id"], set()).add(edge["source_id"])
        seen, queue = set(anchors), deque(anchors)
        while queue:
            for neighbour in adjacent.get(queue.popleft(), ()):
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append(neighbour)
        return seen

    def related_records(self, task_id: str) -> set[str]:
        network = self.network(task_id)
        return {f["id"] for f in self.graph["financial_records"]
                if f["end_customer_id"] in network or f["contracting_party_id"] in network}

    def unrelated_records(self, task_id: str) -> set[str]:
        """Canonical financial records outside the task's network (never in scope; look-alike distractors)."""
        return {f["id"] for f in self.graph["financial_records"]} - self.related_records(task_id)

    def classify(self, task_id: str) -> dict[str, str]:
        answer = set(self.keys[task_id]["included_canonical_ids"])
        important = self.network(task_id) | self.related_records(task_id)
        classes = {}
        for record_id, record in self.records.items():
            mentioned = set(LOCAL_ID.findall(json.dumps(record))) | {record_id}
            canonical = {self.id_map[x] for x in mentioned if x in self.id_map}
            if self.id_map.get(record_id) in answer:
                classes[record_id] = "in-scope"
            elif canonical & important:
                classes[record_id] = "connected"
            else:
                classes[record_id] = "unrelated"
        return classes

    def relevant_evidence_sets(self, task_id: str) -> list[set[str]]:
        """Each annotated sufficient evidence set restricted to its in-scope and connected records."""
        classes = self.classify(task_id)
        return [{r for r in s if classes[r] != "unrelated"} for s in self.keys[task_id]["sufficient_evidence_sets"]]


def world_dirs(root: Path) -> list[Path]:
    """Every world under a dataset root: the Atlas fixture (if present), then data/dev, data/pilot and data/heldout.
    For the v0.1.1 repository this is Atlas, the pilot worlds and the held-out worlds, as before."""
    root = Path(root)
    dirs = [root / "fixtures" / "atlas"] if (root / "fixtures" / "atlas").is_dir() else []
    for split in ("dev", "pilot", "heldout"):
        base = root / "data" / split
        if base.is_dir():
            dirs += sorted(p for p in base.iterdir() if p.is_dir())
    return dirs
