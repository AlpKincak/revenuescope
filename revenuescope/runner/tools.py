"""Condition A tools and the ADR-0006 tool-call accounting policy.

One ``ToolEnvironment`` is one fresh, isolated session over one world's model-visible records. It exposes five tools:
``search_crm``, ``search_slack``, ``search_finance``, ``get_record`` and ``submit_answer``.

Accounting (ADR-0006, D5/D7/D8):

* every ``search_*`` or ``get_record`` call, every call to an unknown tool and every call whose arguments are not valid
  JSON or break the tool's schema counts against the retrieval budget (30), including repeated identical calls;
  calls in a parallel batch count one by one in the order given;
* a retrieval call after the budget is spent is not executed and not counted (the budget is already spent); it is
  recorded as ``over_budget`` and returns ``tool_budget_exhausted``;
* ``submit_answer`` has its own budget of 3 attempts and stays available after the retrieval budget is spent;
* every call after an accepted submission returns ``already_submitted`` and counts against nothing.

Every call, executed or not, is appended to the trace in order. Tool results contain only visible records and
schema-level errors: never correctness feedback, counts or anything derived from an answer key.
"""

import hashlib
import json
from copy import deepcopy
from importlib.resources import files

from jsonschema import Draft202012Validator

from .encoding import TOOL_RESULTS_NOTE, check_format, result_records
from .extraction import strict_json_loads
from .records import SUBMISSION_VALIDATOR, valid_submission
from .search import STRICT_AND_V1, SearchIndex, SearchPolicy, query_terms
from .visible import APPS, group_visible_records

ACCOUNTING_POLICY_ID = "adr-0006-v1"
RETRIEVAL_BUDGET = 30
SUBMISSION_ATTEMPTS = 3
SEARCH_TOOLS = {"search_crm": "crm", "search_slack": "slack", "search_finance": "finance"}
RETRIEVAL_TOOLS = (*SEARCH_TOOLS, "get_record")
SUBMIT_TOOL = "submit_answer"
TOOL_NAMES = (*RETRIEVAL_TOOLS, SUBMIT_TOOL)

_APP_CONTENTS = {
    "crm": "accounts, opportunities and renewal opportunities",
    "slack": "messages",
    "finance": "legal entities, ownership registers, corporate transactions, agreements, order forms, amendments, "
               "reseller agreements, and booking, quote, order-form and purchase-order drafts",
}
_BUDGET_MESSAGE = "The retrieval budget is spent. You can still call submit_answer."


def _inline(schema: object, defs: dict) -> object:
    """Resolve local $refs so providers that do not support $ref receive a self-contained schema."""
    if isinstance(schema, dict):
        if set(schema) == {"$ref"}:
            return _inline(defs[schema["$ref"].removeprefix("#/$defs/")], defs)
        return {key: _inline(value, defs) for key, value in schema.items()}
    if isinstance(schema, list):
        return [_inline(item, defs) for item in schema]
    return schema


_RAW_SCHEMA = json.loads(files(__package__).joinpath("raw-run.schema.json").read_text("utf-8"))
SUBMISSION_SCHEMA = _inline(_RAW_SCHEMA["$defs"]["submission"], _RAW_SCHEMA["$defs"])


def _search_parameters() -> dict:
    return {
        "type": "object", "additionalProperties": False, "required": ["query"],
        "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": STRICT_AND_V1.max_query_chars},
            "cursor": {"type": ["string", "null"]},
        },
    }


PARAMETERS = {
    **{name: _search_parameters() for name in SEARCH_TOOLS},
    "get_record": {
        "type": "object", "additionalProperties": False, "required": ["app", "record_id"],
        "properties": {"app": {"enum": list(APPS)}, "record_id": {"type": "string", "minLength": 1}},
    },
    SUBMIT_TOOL: {
        "type": "object", "additionalProperties": False, "required": ["answer"],
        "properties": {"answer": SUBMISSION_SCHEMA},
    },
}
_VALIDATORS = {name: Draft202012Validator(schema) for name, schema in PARAMETERS.items()}


def _paging(policy: SearchPolicy, *, card: bool) -> str:
    """How results are paged, in the wording of the policy (v1 text is unchanged since ADR-0006)."""
    if policy.max_results is not None:
        return (f"Results come {policy.page_size} per page in record-ID order, at most {policy.max_results} per query; "
                + ("pass next_cursor for the next page." if card else "pass next_cursor to get the next page."))
    return (f"Results come {policy.page_size} per page in record-ID order, with no limit on the number of results; "
            "pass next_cursor for the next page until no cursor is returned.")


def _format_note(record_format: str) -> str:
    return "" if check_format(record_format) == "json" else f" {TOOL_RESULTS_NOTE}"


def tool_specs(max_retrieval_calls: int = RETRIEVAL_BUDGET, policy: SearchPolicy = STRICT_AND_V1,
               app_contents: dict | None = None, record_format: str = "json") -> list[dict]:
    """OpenAI-compatible function definitions. Identical for every task and world of a dataset version
    (ADR-0006, D4/D13). The defaults give the v0.1.1 definitions exactly."""
    contents = app_contents or _APP_CONTENTS
    note = _format_note(record_format)
    descriptions = {
        f"search_{app}": (
            f"Search the {app} application ({contents[app]}). Returns the records that contain every word of "
            f"the query; field names are not searched. {_paging(policy, card=False)}{note}"
        ) for app in APPS
    }
    descriptions["get_record"] = ("Fetch one record by its exact ID (for example crm:acct_x) from the named application."
                                  + note)
    descriptions[SUBMIT_TOOL] = (
        "Submit your final answer. The first accepted submission is final. Only the answer's format is checked; "
        f"there is no feedback on correctness. At most {SUBMISSION_ATTEMPTS} attempts; available even after the "
        f"{max_retrieval_calls} search and get_record calls are spent."
    )
    return [
        {"type": "function", "function": {"name": name, "description": descriptions[name], "parameters": PARAMETERS[name]}}
        for name in TOOL_NAMES
    ]


def tool_specs_sha256(max_retrieval_calls: int = RETRIEVAL_BUDGET, policy: SearchPolicy = STRICT_AND_V1,
                      app_contents: dict | None = None, record_format: str = "json") -> str:
    specs = tool_specs(max_retrieval_calls, policy, app_contents, record_format)
    return hashlib.sha256(json.dumps(specs, sort_keys=True).encode("utf-8")).hexdigest()


def environment_card(max_retrieval_calls: int = RETRIEVAL_BUDGET, policy: SearchPolicy = STRICT_AND_V1,
                     app_contents: dict | None = None, record_format: str = "json") -> str:
    """The fixed description of the simulated applications shown in every Condition A prompt of a dataset version
    (ADR-0006, D4). The defaults give the v0.1.1 card exactly."""
    contents = app_contents or _APP_CONTENTS
    apps = "\n".join(f"- {app}: {contents[app]};" for app in APPS)
    return (
        "You can search three read-only business applications of one company:\n"
        f"{apps}\n"
        "Records refer to each other by IDs such as crm:acct_x or finance:le_x; get_record fetches a record by its ID. "
        "A search returns the records that contain every word of the query; field names are not searched. "
        f"{_paging(policy, card=True)}{_format_note(record_format)} "
        f"You have {max_retrieval_calls} search or get_record calls in total; submit_answer remains available after "
        "they are spent."
    )


def _digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")
    ).hexdigest()


def _schema_errors(validator: Draft202012Validator, value: object) -> list[str]:
    return sorted(
        f"{'/'.join(map(str, error.absolute_path)) or '$'}: {error.validator}"
        for error in validator.iter_errors(value)
    )


def trace_arguments(arguments: object) -> dict:
    """The trace form of a call's arguments: the parsed object, or the unparsed text under a reserved key."""
    if isinstance(arguments, str):
        try:
            parsed = strict_json_loads(arguments)
        except ValueError:
            return {"__invalid_json__": arguments}
        return parsed if isinstance(parsed, dict) else {"__invalid_json__": arguments}
    return deepcopy(arguments) if isinstance(arguments, dict) else {"__invalid_json__": repr(arguments)}


def replay_arguments(traced: dict) -> str:
    """Inverse of trace_arguments, for deterministic replay."""
    if set(traced) == {"__invalid_json__"}:
        return traced["__invalid_json__"]
    return json.dumps(traced, ensure_ascii=False, allow_nan=False)


class ToolEnvironment:
    """One isolated Condition A session with deterministic results and ADR-0006 accounting."""

    def __init__(
        self,
        visible_records,
        *,
        policy: SearchPolicy = STRICT_AND_V1,
        max_retrieval_calls: int = RETRIEVAL_BUDGET,
        max_submissions: int = SUBMISSION_ATTEMPTS,
        record_format: str = "json",
    ):
        if any(type(limit) is not int or limit < 1 for limit in (max_retrieval_calls, max_submissions)):
            raise ValueError("Tool budgets must be positive integers")
        self.record_format = check_format(record_format)
        self.policy = policy
        self.max_retrieval_calls = max_retrieval_calls
        self.max_submissions = max_submissions
        self._apps = deepcopy(group_visible_records(visible_records))
        self._index = SearchIndex(self._apps, policy)
        self._cursors: dict[str, tuple[str, frozenset[str], int]] = {}
        self._trace: list[dict] = []
        self._log: list[dict] = []
        self._retrieval_used = 0
        self._over_budget = 0
        self._submissions_used = 0
        self._after_submission = 0
        self._submission: dict | None = None

    # ---- state -------------------------------------------------------------------------------------------------
    @property
    def trace(self) -> list[dict]:
        return deepcopy(self._trace)

    @property
    def submission(self) -> dict | None:
        return deepcopy(self._submission)

    @property
    def accepted(self) -> bool:
        return self._submission is not None

    @property
    def retrieval_exhausted(self) -> bool:
        return self._retrieval_used >= self.max_retrieval_calls

    @property
    def submissions_exhausted(self) -> bool:
        return self._submission is None and self._submissions_used >= self.max_submissions

    def accounting(self) -> dict:
        return {
            "policy": ACCOUNTING_POLICY_ID,
            "retrieval_budget": self.max_retrieval_calls,
            "retrieval_calls_counted": self._retrieval_used,
            "over_budget_calls": self._over_budget,
            "submission_budget": self.max_submissions,
            "submission_attempts": self._submissions_used,
            "calls_after_acceptance": self._after_submission,
            "total_calls": len(self._trace),
            "calls": deepcopy(self._log),
        }

    # ---- dispatch ----------------------------------------------------------------------------------------------
    def call(self, name: object, arguments: object) -> dict:
        """Execute one tool call (arguments as the model's JSON text or a dict) and return its result."""
        tool = name if isinstance(name, str) and 0 < len(name) <= 64 else "invalid_tool_name"
        traced = trace_arguments(arguments)
        parsed = None if set(traced) == {"__invalid_json__"} else traced

        if self._submission is not None:
            self._after_submission += 1
            return self._record(tool, traced, {"error": "already_submitted"}, (), None, False)

        if tool == SUBMIT_TOOL:
            if self._submissions_used >= self.max_submissions:
                result = {"accepted": False, "error": "submission_attempts_exhausted", "schema_errors": []}
                return self._record(tool, traced, result, (), None, False)
            self._submissions_used += 1
            errors = ["$: invalid_json"] if parsed is None else _schema_errors(_VALIDATORS[SUBMIT_TOOL], parsed)
            if not errors and not valid_submission(parsed["answer"]):
                errors = [f"answer/{line}" for line in _schema_errors(SUBMISSION_VALIDATOR, parsed["answer"])]
                if type(parsed["answer"]["total_usd_cents"]) is not int:
                    errors.append("answer/total_usd_cents: integer")
                errors = sorted(set(errors)) or ["answer: invalid"]
            if errors:
                result = {"accepted": False, "error": "invalid_submission_schema", "schema_errors": errors}
            else:
                self._submission = deepcopy(parsed["answer"])
                result = {"accepted": True, "error": None, "schema_errors": []}
            return self._record(tool, traced, result, (), "submission", True)

        if self._retrieval_used >= self.max_retrieval_calls:
            self._over_budget += 1
            result = {"error": "tool_budget_exhausted", "message": _BUDGET_MESSAGE}
            return self._record(tool, traced, result, (), None, False, over_budget=True)
        self._retrieval_used += 1

        if tool not in RETRIEVAL_TOOLS:
            return self._record(tool, traced, {"error": "unknown_tool"}, (), "retrieval", False)
        errors = ["$: invalid_json"] if parsed is None else _schema_errors(_VALIDATORS[tool], parsed)
        if errors:
            result = {"error": "invalid_tool_arguments", "schema_errors": errors}
            return self._record(tool, traced, result, (), "retrieval", False)
        if tool == "get_record":
            record = self._apps[parsed["app"]].get(parsed["record_id"])
            found = [] if record is None else [deepcopy(record)]
            result = {**result_records(found, self.record_format, single=True),
                      "error": None if found else "record_not_found"}
            return self._record(tool, traced, result, (parsed["record_id"],) if found else (), "retrieval", True)
        return self._search(tool, traced, SEARCH_TOOLS[tool], parsed["query"], parsed.get("cursor"))

    def _search(self, tool: str, traced: dict, app: str, query: str, cursor: object) -> dict:
        empty = {**result_records([], self.record_format), "next_cursor": None}
        terms = query_terms(query, self.policy)
        if terms is None:
            return self._record(tool, traced, {**empty, "error": "invalid_query"}, (), "retrieval", True)
        offset = 0
        if cursor is not None:
            saved = self._cursors.get(cursor)
            if saved is None or saved[:2] != (app, terms):
                return self._record(tool, traced, {**empty, "error": "invalid_cursor"}, (), "retrieval", True)
            offset = saved[2]
        hits = self._index.matches(app, terms)
        end = offset + self.policy.page_size
        page = hits[offset:end]
        next_cursor = None
        if end < len(hits):
            position = (app, terms, end)
            next_cursor = _digest([app, sorted(terms), end])
            self._cursors[next_cursor] = position
        records = [deepcopy(self._apps[app][rid]) for rid in page]
        result = {**result_records(records, self.record_format), "next_cursor": next_cursor, "error": None}
        return self._record(tool, traced, result, page, "retrieval", True)

    def _record(self, tool, traced, result, record_ids, counted, executed, *, over_budget=False) -> dict:
        index = len(self._trace)
        self._trace.append({
            "index": index, "tool_name": tool, "arguments": deepcopy(traced),
            "result_record_ids": list(record_ids), "result_digest": _digest(result), "error": result.get("error"),
        })
        self._log.append({
            "index": index, "tool_name": tool, "counted_against": counted, "executed": executed,
            "over_budget": over_budget, "error": result.get("error"),
        })
        return deepcopy(result)
