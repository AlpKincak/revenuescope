"""Deterministic reference solver for RevenueScope tasks.

The solver evaluates a task's private, machine-readable ``rule_spec`` over the
canonical world facts (``world.json``). It never reads a key's stored
``included_canonical_ids``; the build step compares the solver output with the
independently hand-written answer and fails on disagreement.

Date convention (contract 7.1): dates are ``YYYY-MM-DD`` strings; validity is
the half-open interval ``[valid_from, valid_to)``; ``None`` endpoints are
unbounded. ISO dates compare correctly as strings.

rule_spec shape::

    {
      "record_types": ["opportunity"],          # record_type filter
      "status_in": ["open"],                    # status filter
      "predicate": <expr>                       # boolean expression, see below
    }

Expressions (each is a single-key dict)::

    {"all": [expr, ...]}            logical AND (empty -> True)
    {"any": [expr, ...]}            logical OR  (empty -> False)
    {"not": expr}
    {"in_scope": {"anchor": "E001", "role": "end_customer"|"contracting_party",
                  "as_of": "reporting_date"|"created_date"|"YYYY-MM-DD",
                  "traverse_ownership": true}}
        The record's role entity is the anchor or (if traverse_ownership,
        default true) a transitive subsidiary of the anchor via ``owns`` edges
        valid on the as_of date.
    {"channel": {"kind": "direct"|"indirect", "anchor": "E001",
                 "as_of": ..., "traverse_ownership": true}}
        direct: contracting party is inside the anchor's scope on as_of.
        indirect: contracting party is outside the scope AND a ``reseller_for``
        edge contracting_party -> end_customer is valid on as_of.
    {"active_on": "reporting_date"|"YYYY-MM-DD"}
        record valid_from <= d < valid_to (null endpoints unbounded).
    {"superseded_on": "reporting_date"|"YYYY-MM-DD"}
        some ``supersedes`` edge (x -> record) is valid on d.
    {"agreement_in": ["E010", ...]}
    {"created_on_or_before": "reporting_date"|"YYYY-MM-DD"}
    {"created_after": "reporting_date"|"YYYY-MM-DD"}
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable

DATE_KEYS = {"reporting_date", "created_date"}


def valid_on(valid_from: str | None, valid_to: str | None, day: str) -> bool:
    """Half-open [valid_from, valid_to) check with unbounded null endpoints."""
    if valid_from is not None and day < valid_from:
        return False
    if valid_to is not None and day >= valid_to:
        return False
    return True


@dataclass(frozen=True)
class SolverResult:
    included_canonical_ids: list[str]
    total_usd_cents: int


class World:
    """Indexed, read-only view of a canonical world.json document."""

    def __init__(self, world: dict[str, Any]):
        self.raw = world
        self.entities = {e["id"]: e for e in world["entities"]}
        self.records = {r["id"]: r for r in world["financial_records"]}
        self.relationships = list(world["relationships"])
        self._by_type: dict[str, list[dict[str, Any]]] = {}
        for rel in self.relationships:
            self._by_type.setdefault(rel["relation_type"], []).append(rel)

    def edges(self, relation_type: str) -> list[dict[str, Any]]:
        return self._by_type.get(relation_type, [])

    def scope(self, anchor: str, day: str, traverse: bool = True) -> set[str]:
        """Anchor plus transitive subsidiaries via owns edges valid on ``day``."""
        members = {anchor}
        if not traverse:
            return members
        frontier = [anchor]
        owns = [e for e in self.edges("owns") if valid_on(e["valid_from"], e["valid_to"], day)]
        while frontier:
            parent = frontier.pop()
            for edge in owns:
                if edge["source_id"] == parent and edge["target_id"] not in members:
                    members.add(edge["target_id"])
                    frontier.append(edge["target_id"])
        return members

    def is_owner_on(self, ancestor: str, descendant: str, day: str) -> bool:
        return ancestor != descendant and descendant in self.scope(ancestor, day)

    def reseller_for_on(self, reseller: str, customer: str, day: str) -> bool:
        return any(
            e["source_id"] == reseller
            and e["target_id"] == customer
            and valid_on(e["valid_from"], e["valid_to"], day)
            for e in self.edges("reseller_for")
        )

    def superseded_on(self, record_id: str, day: str) -> bool:
        return any(
            e["target_id"] == record_id and valid_on(e["valid_from"], e["valid_to"], day)
            for e in self.edges("supersedes")
        )


class RuleError(ValueError):
    pass


def _resolve_day(spec: str, record: dict[str, Any], reporting_date: str) -> str:
    if spec == "reporting_date":
        return reporting_date
    if spec == "created_date":
        return record["created_date"]
    if isinstance(spec, str) and len(spec) == 10 and spec[4] == "-" and spec[7] == "-":
        return spec
    raise RuleError(f"unknown date reference: {spec!r}")


def _role_entity(record: dict[str, Any], role: str) -> str:
    if role == "end_customer":
        return record["end_customer_id"]
    if role == "contracting_party":
        return record["contracting_party_id"]
    raise RuleError(f"unknown role: {role!r}")


def evaluate(expr: dict[str, Any], record: dict[str, Any], world: World, reporting_date: str) -> bool:
    if not isinstance(expr, dict) or len(expr) != 1:
        raise RuleError(f"expression must be a single-key dict: {expr!r}")
    (op, arg), = expr.items()
    if op == "all":
        return all(evaluate(e, record, world, reporting_date) for e in arg)
    if op == "any":
        return any(evaluate(e, record, world, reporting_date) for e in arg)
    if op == "not":
        return not evaluate(arg, record, world, reporting_date)
    if op == "in_scope":
        day = _resolve_day(arg["as_of"], record, reporting_date)
        entity = _role_entity(record, arg["role"])
        return entity in world.scope(arg["anchor"], day, arg.get("traverse_ownership", True))
    if op == "channel":
        day = _resolve_day(arg["as_of"], record, reporting_date)
        scope = world.scope(arg["anchor"], day, arg.get("traverse_ownership", True))
        cp = record["contracting_party_id"]
        if arg["kind"] == "direct":
            return cp in scope
        if arg["kind"] == "indirect":
            return cp not in scope and world.reseller_for_on(cp, record["end_customer_id"], day)
        raise RuleError(f"unknown channel kind: {arg['kind']!r}")
    if op == "active_on":
        day = _resolve_day(arg, record, reporting_date)
        return valid_on(record["valid_from"], record["valid_to"], day)
    if op == "superseded_on":
        day = _resolve_day(arg, record, reporting_date)
        return world.superseded_on(record["id"], day)
    if op == "agreement_in":
        return record["agreement_id"] in set(arg)
    if op == "created_on_or_before":
        return record["created_date"] <= _resolve_day(arg, record, reporting_date)
    if op == "created_after":
        return record["created_date"] > _resolve_day(arg, record, reporting_date)
    raise RuleError(f"unknown operator: {op!r}")


def solve(world_doc: dict[str, Any], reporting_date: str, rule_spec: dict[str, Any]) -> SolverResult:
    """Return the canonical record set and total implied by ``rule_spec``."""
    world = World(world_doc)
    record_types = set(rule_spec["record_types"])
    statuses = set(rule_spec["status_in"])
    selected: list[str] = []
    for rid in sorted(world.records):
        record = world.records[rid]
        if record["record_type"] not in record_types or record["status"] not in statuses:
            continue
        if evaluate(rule_spec["predicate"], record, world, reporting_date):
            selected.append(rid)
    total = sum(world.records[r]["value_usd_cents"] for r in selected)
    return SolverResult(selected, total)


def assertion_is_true(world: World, assertion: dict[str, Any], reporting_date: str | None = None) -> bool:
    """Whether a canonical typed assertion is a true fact of the world.

    Policy ADR-0003 (docs/CONTRACT.md 7.10), used when ``reporting_date`` is given:
      * Undated assertion (valid_from and valid_to both null) = the claim that the
        relationship holds ON THE TASK REPORTING DATE. ``owns`` may be transitive,
        but every edge on the path must be valid on that date (overlap required).
        Other types need a stored edge, same direction, valid on that date.
      * Dated assertion (at least one endpoint non-null) = a claim about one stored
        DIRECT edge: each non-null endpoint must equal the edge's endpoint exactly;
        a null endpoint is a wildcard. Dated transitive ownership is not accepted.
      * World/graph null endpoints mean unbounded; a submission can never claim
        "unbounded" explicitly (null in a submission is always a wildcard).
    Without ``reporting_date`` the legacy check (undated = true on some date) runs.
    """
    rtype = assertion["relation_type"]
    src, tgt = assertion["source_id"], assertion["target_id"]
    a_from, a_to = assertion.get("valid_from"), assertion.get("valid_to")
    if reporting_date is not None:
        if a_from is None and a_to is None:
            if rtype == "owns":
                return world.is_owner_on(src, tgt, reporting_date)
            return any(e["source_id"] == src and e["target_id"] == tgt
                       and valid_on(e["valid_from"], e["valid_to"], reporting_date)
                       for e in world.edges(rtype))
        return any(e["source_id"] == src and e["target_id"] == tgt
                   and (a_from is None or a_from == e["valid_from"])
                   and (a_to is None or a_to == e["valid_to"])
                   for e in world.edges(rtype))
    if rtype == "owns":
        direct = [e for e in world.edges("owns") if e["source_id"] == src and e["target_id"] == tgt]
        for e in direct:
            if (a_from is None or a_from == e["valid_from"]) and (a_to is None or a_to == e["valid_to"]):
                return True
        # transitive: unqualified only, true if owned on some day within any
        # path's common validity. We check a set of candidate days.
        if a_from is None and a_to is None:
            days = sorted({d for e in world.edges("owns") for d in (e["valid_from"], e["valid_to"]) if d})
            days = days or ["2000-01-01"]
            probe = set(days) | {"1900-01-01"}
            return any(world.is_owner_on(src, tgt, d) for d in probe)
        return False
    for e in world.edges(rtype):
        if e["source_id"] == src and e["target_id"] == tgt:
            if (a_from is None or a_from == e["valid_from"]) and (a_to is None or a_to == e["valid_to"]):
                return True
    return False


def membership_vector(ids: Iterable[str], universe: Iterable[str]) -> dict[str, bool]:
    chosen = set(ids)
    return {rid: rid in chosen for rid in sorted(universe)}


# --- ADR-0004: relevance of required relationships and oracle sufficiency (Codex REVIEW-01 F1/F2) ---

def rule_usage(rule_spec: dict[str, Any]) -> dict[str, set[str]]:
    """Which roles, channel kinds and other operators a rule_spec's predicate reads."""
    acc: dict[str, set[str]] = {"roles": set(), "channel": set(), "ops": set(), "anchors": set()}

    def walk(expr: dict[str, Any]) -> None:
        (op, arg), = expr.items()
        if op in ("all", "any"):
            for e in arg:
                walk(e)
        elif op == "not":
            walk(arg)
        elif op == "in_scope":
            acc["roles"].add(arg["role"])
            if arg.get("traverse_ownership", True):
                acc["anchors"].add(arg["anchor"])
        elif op == "channel":
            acc["channel"].add(arg["kind"])
            if arg.get("traverse_ownership", True):
                acc["anchors"].add(arg["anchor"])
        else:
            acc["ops"].add(op)

    if rule_spec.get("predicate"):
        walk(rule_spec["predicate"])
    return acc


def rule_reads_edges(rule_spec: dict[str, Any]) -> set[str]:
    """Relationship types the reference solver reads for this rule (record fields aside)."""
    u = rule_usage(rule_spec)
    types = set()
    if u["roles"] or u["channel"]:
        types.add("owns")
    if "indirect" in u["channel"]:
        types.add("reseller_for")
    if "superseded_on" in u["ops"]:
        types.add("supersedes")
    return types


def assertion_is_relevant(world: World, rule_spec: dict[str, Any], eligible: list[str], assertion: dict[str, Any]) -> bool:
    """ADR-0004: may this assertion be REQUIRED for a task with this rule?

    end_customer_of: the rule tests the end-customer role (or indirect channel, which reads it).
    contracting_party_of: the rule tests the contracting-party role or any channel.
    reseller_for: indirect channel. supersedes: superseded_on. covered_by: agreement_in.
    owns (s -> t): the rule tests group membership, s is the anchor or inside the anchor's ownership
    tree (on any date; v0.1.1, Codex Cobalt t03 R4), and t is (an owner of) an entity that holds a
    tested role on some eligible record. Anything else may only be optional.
    """
    u = rule_usage(rule_spec)
    rtype = assertion["relation_type"]
    if rtype == "end_customer_of":
        return "end_customer" in u["roles"] or "indirect" in u["channel"]
    if rtype == "contracting_party_of":
        return "contracting_party" in u["roles"] or bool(u["channel"])
    if rtype == "reseller_for":
        return "indirect" in u["channel"]
    if rtype == "supersedes":
        return "superseded_on" in u["ops"]
    if rtype == "covered_by":
        return "agreement_in" in u["ops"]
    if rtype != "owns" or not u["anchors"]:
        return False
    tree, frontier = set(u["anchors"]), list(u["anchors"])
    while frontier:  # anchors plus everything they ever own
        parent = frontier.pop()
        for e in world.edges("owns"):
            if e["source_id"] == parent and e["target_id"] not in tree:
                tree.add(e["target_id"])
                frontier.append(e["target_id"])
    if assertion["source_id"] not in tree:
        return False
    role_entities = set()
    for rid in eligible:
        rec = world.records[rid]
        if "end_customer" in u["roles"]:
            role_entities.add(rec["end_customer_id"])
        if "contracting_party" in u["roles"] or u["channel"]:
            role_entities.add(rec["contracting_party_id"])
    covered, frontier = {assertion["target_id"]}, [assertion["target_id"]]
    while frontier:  # target plus everything it ever owns
        parent = frontier.pop()
        for e in world.edges("owns"):
            if e["source_id"] == parent and e["target_id"] not in covered:
                covered.add(e["target_id"])
                frontier.append(e["target_id"])
    return bool(covered & role_entities)
