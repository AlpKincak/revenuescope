"""In-memory, read-only search over the public records in one condition A session."""

import hashlib
import json
import re
from collections.abc import Iterable, Mapping
from copy import deepcopy

from .records import valid_submission
from .visible import group_visible_records


def _tokens(value: str) -> tuple[str, ...]:
    return tuple(sorted(set(re.findall(r"\w+", value.casefold()))))


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
    ).hexdigest()


class SearchSession:
    """Run one isolated session with fixed ranking, paging and tool limits."""

    def __init__(
        self,
        visible_records: Iterable[Mapping[str, object]],
        *,
        max_tool_calls: int,
        page_size: int = 10,
        max_results: int = 50,
    ):
        if any(type(limit) is not int or limit < 1 for limit in (
            max_tool_calls, page_size, max_results
        )):
            raise ValueError("Search limits must be positive integers")
        self._apps = deepcopy(group_visible_records(visible_records))
        self._index = {
            record_id: set(_tokens(" ".join([
                str(record.get("title", "")), str(record.get("text", "")),
                json.dumps(record.get("fields", {}), sort_keys=True, ensure_ascii=False),
            ])))
            for records in self._apps.values()
            for record_id, record in records.items()
        }
        self._trace: list[dict] = []
        self._submission: dict | None = None
        self._cursors: dict[str, tuple[str, tuple[str, ...], int]] = {}
        self._max_tool_calls = max_tool_calls
        self._page_size = page_size
        self._max_results = max_results

    @property
    def trace(self) -> list[dict]:
        return deepcopy(self._trace)

    @property
    def submission(self) -> dict | None:
        return deepcopy(self._submission)

    @property
    def budget_exhausted(self) -> bool:
        return len(self._trace) >= self._max_tool_calls and self._submission is None

    def _unavailable(self) -> str | None:
        if self._submission is not None:
            return "already_submitted"
        if self.budget_exhausted:
            return "tool_budget_exhausted"
        return None

    def _log(
        self, tool: str, arguments: dict, result: dict, record_ids: Iterable[str] = ()
    ) -> dict:
        self._trace.append({
            "index": len(self._trace),
            "tool_name": tool,
            "arguments": deepcopy(arguments),
            "result_record_ids": list(record_ids),
            "result_digest": _digest(result),
            "error": result["error"],
        })
        return result

    def search(self, app: object, query: object, cursor: object = None) -> dict:
        error = self._unavailable()
        result = {"records": [], "next_cursor": None, "error": error}
        if error:
            return result
        arguments = {"app": app, "query": query, "cursor": cursor}
        known_app = isinstance(app, str) and app in self._apps
        tool = f"search_{app}" if known_app else "search"
        terms = _tokens(query) if isinstance(query, str) else ()
        offset = 0
        if not known_app:
            result["error"] = "unknown_app"
        elif not terms:
            result["error"] = "invalid_query"
        elif cursor is not None:
            saved = self._cursors.get(cursor) if isinstance(cursor, str) else None
            if saved is None or saved[:2] != (app, terms):
                result["error"] = "invalid_cursor"
            else:
                offset = saved[2]
        if result["error"]:
            return self._log(tool, arguments, result)

        candidates = [
            (-len(self._index[record_id].intersection(terms)), record_id)
            for record_id in self._apps[app]
        ]
        ranked = [record_id for score, record_id in sorted(candidates) if score < 0]
        ranked = ranked[:self._max_results]
        end = offset + self._page_size
        page = ranked[offset:end]
        result["records"] = [deepcopy(self._apps[app][record_id]) for record_id in page]
        if end < len(ranked):
            position = (app, terms, end)
            token = _digest(position)
            self._cursors[token] = position
            result["next_cursor"] = token
        return self._log(tool, arguments, result, page)

    def get_record(self, app: object, record_id: object) -> dict:
        result = {"record": None, "error": self._unavailable()}
        if result["error"]:
            return result
        record = None
        if isinstance(app, str) and isinstance(record_id, str):
            record = self._apps.get(app, {}).get(record_id)
        if record is None:
            result["error"] = "record_not_found"
        else:
            result["record"] = deepcopy(record)
        return self._log(
            "get_record", {"app": app, "record_id": record_id}, result,
            () if record is None else (record_id,),
        )

    def submit_answer(self, answer: object) -> dict:
        result = {"accepted": False, "error": self._unavailable()}
        if result["error"]:
            return result
        if valid_submission(answer):
            result["accepted"] = True
            self._submission = deepcopy(answer)
        else:
            result["error"] = "invalid_submission_schema"
        return self._log("submit_answer", {"answer": answer}, result)
