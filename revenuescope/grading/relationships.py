"""ADR-0003 relationship truth and key matching, independent of the solver."""

from collections import defaultdict
from datetime import date


def is_iso_date(value):
    if not isinstance(value, str):
        return False
    try:
        return date.fromisoformat(value).isoformat() == value
    except ValueError:
        return False


def matches_qualifiers(pattern, candidate):
    """Each stated endpoint in the pattern must equal the candidate endpoint."""
    return pattern[:3] == candidate[:3] and all(
        stated is None or stated == actual for stated, actual in zip(pattern[3:], candidate[3:])
    )


class RelationshipTruth:
    def __init__(self, facts, reporting_date):
        self.direct = defaultdict(set)
        self.active = set()
        self.ownership = defaultdict(set)
        for fact in facts:
            source, relation, target, start, end = fact
            self.direct[fact[:3]].add(fact)
            if (start is None or start <= reporting_date) and (end is None or reporting_date < end):
                self.active.add(fact[:3])
                if relation == "owns":
                    self.ownership[source].add(target)

    def is_true(self, assertion):
        identity = assertion[:3]
        if assertion[3:] != (None, None):
            return any(matches_qualifiers(assertion, fact) for fact in self.direct.get(identity, ()))
        if identity in self.active:
            return True
        source, relation, target = identity
        if relation != "owns" or source == target:
            return False
        seen = {source}
        pending = [source]
        while pending:
            for child in self.ownership.get(pending.pop(), ()):
                if child == target:
                    return True
                if child not in seen:
                    pending.append(child)
                    seen.add(child)
        return False
