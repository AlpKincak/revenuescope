"""Strict JSON decoding and the ADR-0005 submission-envelope rule."""

import json
import re
from typing import Literal

Extraction = Literal["bare", "fenced"]
_FENCE = re.compile(
    r"\A[ \t\r\n]*(?P<open>`{3,}|~{3,})(?P<info>[^\r\n]*)\r?\n"
    r"(?P<body>[\s\S]*?)\r?\n[ ]{0,3}(?P<close>`{3,}|~{3,})[ \t]*[ \r\n\t]*\Z"
)


def _reject_constant(value: str) -> None:
    raise ValueError(f"Non-JSON constant: {value}")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def strict_json_loads(raw: str | bytes) -> object:
    return json.loads(raw, parse_constant=_reject_constant, object_pairs_hook=_unique_object)


def submission_json_text(raw: str) -> tuple[str, Extraction]:
    """Return the original JSON text from an allowed envelope."""
    if raw.lstrip().startswith("{"):
        return raw, "bare"
    match = _FENCE.fullmatch(raw)
    if match is None:
        raise ValueError("Expected a bare JSON object or exactly one fenced JSON object")
    opening, closing = match["open"], match["close"]
    if (
        closing[0] != opening[0] or len(closing) < len(opening)
        or (opening[0] == "`" and "`" in match["info"])
    ):
        raise ValueError("Expected matching Markdown fences")
    return match["body"], "fenced"


def extract_submission(raw: str) -> tuple[dict, Extraction]:
    """Return the original object value and envelope type, without repairing it."""
    payload, method = submission_json_text(raw)
    candidate = strict_json_loads(payload)
    if not isinstance(candidate, dict):
        raise ValueError("Submission must be a JSON object")
    return candidate, method
