"""Verify an authored search route against evidence-only ID sets."""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
import json

from .environment import SearchSession
from .visible import APPS


@dataclass(frozen=True)
class SearchStep:
    app: str
    query: str
    pages: int = 1


@dataclass(frozen=True)
class RetrievalAudit:
    tool_calls: int
    observed_ids: tuple[str, ...]
    missing_by_alternative: tuple[tuple[str, ...], ...]
    tool_error: str | None

    @property
    def complete(self) -> bool:
        return any(not missing for missing in self.missing_by_alternative)


def audit_route(
    visible_records: Iterable[Mapping[str, object]],
    route: Iterable[SearchStep],
    sufficient_evidence_sets: Iterable[Iterable[str]],
    *,
    max_tool_calls: int,
    page_size: int = 10,
    max_results: int = 50,
) -> RetrievalAudit:
    """Check one route with the same tools and limits an A session uses."""
    alternatives = tuple(frozenset(ids) for ids in sufficient_evidence_sets)
    if not alternatives or any(not ids for ids in alternatives):
        raise ValueError("Expected at least one nonempty evidence alternative")
    session = SearchSession(
        visible_records, max_tool_calls=max_tool_calls, page_size=page_size,
        max_results=max_results,
    )
    observed = set()
    error = None
    for step in route:
        if type(step.pages) is not int or step.pages < 1:
            raise ValueError("Search pages must be positive integers")
        cursor = None
        for _ in range(step.pages):
            result = session.search(step.app, step.query, cursor)
            error = result["error"]
            if error is not None:
                break
            observed.update(record["record_id"] for record in result["records"])
            cursor = result["next_cursor"]
            if cursor is None or any(ids <= observed for ids in alternatives):
                break
        if error is not None or any(ids <= observed for ids in alternatives):
            break
    return RetrievalAudit(
        tool_calls=len(session.trace),
        observed_ids=tuple(sorted(observed)),
        missing_by_alternative=tuple(tuple(sorted(ids - observed)) for ids in alternatives),
        tool_error=error,
    )


def probe_public_coverage(
    visible_records: Iterable[Mapping[str, object]],
    objective: str,
    *,
    max_search_calls: int,
) -> RetrievalAudit:
    """Witness retrieval from the objective and records returned by the search API."""
    records = list(visible_records)
    population = {record["record_id"] for record in records}
    session = SearchSession(records, max_tool_calls=max_search_calls)
    observed = {}
    error = None
    # The first query comes from the public objective. The second may only
    # expand it with data the search API actually returned.
    for round_index in range(2):
        query = objective
        if round_index:
            query += " " + json.dumps(list(observed.values()), sort_keys=True, ensure_ascii=False)
        for app in APPS:
            cursor = None
            while True:
                result = session.search(app, query, cursor)
                error = result["error"]
                if error is not None:
                    break
                observed.update((record["record_id"], record) for record in result["records"])
                cursor = result["next_cursor"]
                if cursor is None:
                    break
            if error is not None:
                break
        if error is not None or population <= observed.keys():
            break
    return RetrievalAudit(
        tool_calls=len(session.trace),
        observed_ids=tuple(sorted(observed)),
        missing_by_alternative=(tuple(sorted(population - observed.keys())),),
        tool_error=error,
    )
