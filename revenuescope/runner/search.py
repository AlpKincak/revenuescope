"""Deterministic search policies for Condition A (ADR-0006, D1: ``strict-and-v1``; ADR-0007, P-6: ``strict-and-v2``).

A record matches a query when it contains every query token. Tokens are case-folded ``\\w+`` words. Queries drop
one-character tokens and a fixed list of stop words. A record's searchable text is its title, its text and every
*value* in its fields (nested lists and objects included). Field names, ``record_type`` and ``record_id`` are not
searchable; exact ID lookup is ``get_record``. Results are ordered by ``record_id``.

``strict-and-v1`` returns at most 50 results per query. ``strict-and-v2`` (v0.2 worlds) is identical except that it has
no result limit: every match can be reached by paging. No v0.1.1 application has more than 20 records, so the two behave
identically there.

The policy reads only the records it is given, which are model-visible. It never sees answer keys, and nothing in it
depends on the correct answer.
"""

import hashlib
import json
import re
from dataclasses import dataclass

_TOKEN = re.compile(r"\w+")


@dataclass(frozen=True)
class SearchPolicy:
    policy_id: str
    stopwords: tuple[str, ...]
    min_query_token_length: int
    page_size: int
    max_results: int | None
    max_query_chars: int

    def config(self) -> dict:
        return {
            "policy_id": self.policy_id,
            "matching": "conjunctive: every query token must occur in the record",
            "tokens": "case-folded \\w+",
            "indexed": ["title", "text", "field values (recursive)"],
            "not_indexed": ["field names", "record_type", "record_id"],
            "query_stopwords": sorted(self.stopwords),
            "min_query_token_length": self.min_query_token_length,
            "order": "record_id ascending",
            "page_size": self.page_size,
            "max_results": self.max_results if self.max_results is not None else "unlimited",
            "max_query_chars": self.max_query_chars,
        }

    @property
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.config(), sort_keys=True).encode("utf-8")).hexdigest()


STRICT_AND_V1 = SearchPolicy(
    policy_id="strict-and-v1",
    stopwords=("a", "an", "and", "by", "for", "in", "of", "on", "or", "the", "to", "with"),
    min_query_token_length=2,
    page_size=10,
    max_results=50,
    max_query_chars=512,
)
STRICT_AND_V2 = SearchPolicy(
    policy_id="strict-and-v2",
    stopwords=STRICT_AND_V1.stopwords,
    min_query_token_length=2,
    page_size=10,
    max_results=None,
    max_query_chars=512,
)
POLICIES = {policy.policy_id: policy for policy in (STRICT_AND_V1, STRICT_AND_V2)}


def policy_by_sha256(digest: str) -> SearchPolicy:
    for policy in POLICIES.values():
        if policy.sha256 == digest:
            return policy
    raise ValueError("Unknown search policy hash")


def tokens(text: str) -> set[str]:
    return set(_TOKEN.findall(text.casefold()))


def field_values(value: object) -> list[str]:
    """Every scalar value inside a record's fields, as text; nulls are skipped."""
    if isinstance(value, dict):
        return [text for item in value.values() for text in field_values(item)]
    if isinstance(value, list):
        return [text for item in value for text in field_values(item)]
    if value is None:
        return []
    if isinstance(value, bool):
        return ["true" if value else "false"]
    return [str(value)]


def record_tokens(record: dict) -> frozenset[str]:
    parts = [str(record.get("title") or ""), str(record.get("text") or ""), *field_values(record.get("fields") or {})]
    return frozenset(tokens(" ".join(parts)))


def query_terms(query: object, policy: SearchPolicy) -> frozenset[str] | None:
    """The normalized conjunctive terms of a query, or None when nothing searchable remains."""
    if not isinstance(query, str) or not query.strip() or len(query) > policy.max_query_chars:
        return None
    terms = {
        term for term in tokens(query)
        if len(term) >= policy.min_query_token_length and term not in policy.stopwords
    }
    return frozenset(terms) or None


class SearchIndex:
    """Conjunctive search over one world's visible records, grouped by application."""

    def __init__(self, apps: dict[str, dict[str, dict]], policy: SearchPolicy):
        self.policy = policy
        self._ids = {app: sorted(records) for app, records in apps.items()}
        self._tokens = {
            record_id: record_tokens(record) for records in apps.values() for record_id, record in records.items()
        }

    def matches(self, app: str, terms: frozenset[str]) -> list[str]:
        """Matching record IDs in order, capped at the policy's maximum results."""
        hits = [record_id for record_id in self._ids[app] if terms <= self._tokens[record_id]]
        return hits if self.policy.max_results is None else hits[: self.policy.max_results]
