"""Renderings of model-visible data: ``json`` (v0.1.1) and ``tables-v1`` (v0.2; ADR-0007, amendment A1).

``json`` is the original rendering, kept byte for byte: every record (B, A) and every fact (C) is a full JSON object,
so each one repeats every field name.

``tables-v1`` is a lossless columnar rendering of the same values:

* Records are grouped into tables, one per application, record type and exact set of keys. A table is the JSON object
  ``{"app": ..., "record_type": ..., "columns": [...], "rows": [[...], ...]}``. The columns are the record's top-level
  keys in a fixed order (``record_id``, ``created_at``, ``title``, ``text``) followed by its field names in sorted
  order; a row holds one record's values in column order.
* Values are JSON values exactly as in the record: strings, integers, booleans, lists and objects unchanged, ``null``
  for a recorded empty value. A key that a record does not have is not a column of its table, so a missing field and a
  ``null`` field are never confused; a record with a different set of keys goes into a different table.
* Rows are in record-ID order. Tables are in application order (crm, slack, finance), then by record type, then by
  columns. Grouping uses only the record's own type and keys, which every record already shows; it adds no information
  (see ADR-0007, A1, for the parity condition that keeps it from singling out any records).
* Facts (Condition C) are grouped the same way, per fact group, keeping their order.

``decode_records`` and ``decode_facts`` invert the encoding; tests check that every v0.2 world round-trips exactly.
"""

import json
from collections.abc import Iterable, Mapping

from .visible import APPS, group_visible_records

RECORD_FORMATS = ("json", "tables-v1")
_TOP = ("record_id", "created_at", "title", "text")         # column order of the top-level keys
_RESERVED = frozenset({*_TOP, "app", "record_type", "fields"})
FACT_GROUPS = ("entities", "identity_mappings", "financial_records", "relationships")


def check_format(record_format: str) -> str:
    if record_format not in RECORD_FORMATS:
        raise ValueError(f"Unknown record format {record_format!r}; expected one of {RECORD_FORMATS}")
    return record_format


def _dumps(value: object) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


# ---- records --------------------------------------------------------------------------------------------------------
def _columns(record: Mapping) -> tuple[str, ...]:
    fields = record.get("fields")
    if not isinstance(fields, dict):
        raise ValueError(f"tables-v1 needs a fields object in every record: {record.get('record_id')}")
    clash = set(fields) & _RESERVED
    if clash:
        raise ValueError(f"Field names {sorted(clash)} clash with record keys in {record.get('record_id')}")
    return tuple(k for k in _TOP if k in record) + tuple(sorted(fields))


def record_tables(records: Iterable[Mapping[str, object]]) -> list[dict]:
    """Group records into tables (see the module docstring). Validates records like Conditions A and B do."""
    tables: dict[tuple, dict] = {}
    for app, by_id in group_visible_records(records).items():
        for record_id in sorted(by_id):
            record = by_id[record_id]
            if not isinstance(record.get("record_type"), str):
                raise ValueError(f"Record type must be a string: {record_id}")
            columns = _columns(record)
            key = (APPS.index(app), record["record_type"], columns)
            table = tables.setdefault(key, {"app": app, "record_type": record["record_type"],
                                            "columns": list(columns), "rows": []})
            fields = record["fields"]
            table["rows"].append([record[c] if c in _TOP else fields[c] for c in columns])
    return [tables[key] for key in sorted(tables)]


def decode_records(tables: Iterable[Mapping]) -> list[dict]:
    """Rebuild the records of ``record_tables`` output, in table order."""
    records = []
    for table in tables:
        if set(table) != {"app", "record_type", "columns", "rows"}:
            raise ValueError("A record table has exactly app, record_type, columns and rows")
        columns = table["columns"]
        for row in table["rows"]:
            if len(row) != len(columns):
                raise ValueError("A row must have one value per column")
            record = {"app": table["app"], "record_type": table["record_type"], "fields": {}}
            for column, value in zip(columns, row):
                if column in _TOP:
                    record[column] = value
                else:
                    record["fields"][column] = value
            records.append(record)
    return records


def render_tables(tables: list[dict]) -> str:
    """Compact JSON for a list of tables, one row per line. The text parses as JSON back to ``tables``."""
    parts = []
    for table in tables:
        head = {k: v for k, v in table.items() if k != "rows"}
        rows = ",\n".join(_dumps(row) for row in table["rows"])
        parts.append(_dumps(head)[:-1] + ',"rows":[\n' + rows + "\n]}")
    return "[\n" + ",\n".join(parts) + "\n]"


def render_records(records: Iterable[Mapping[str, object]], record_format: str) -> str:
    """The Condition B data block."""
    if check_format(record_format) == "json":
        ordered = [
            {"app": app, "records": [by_id[record_id] for record_id in sorted(by_id)]}
            for app, by_id in group_visible_records(records).items()
        ]
        return json.dumps(ordered, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return render_tables(record_tables(records))


# ---- facts (Condition C) --------------------------------------------------------------------------------------------
def fact_tables(facts: list[Mapping]) -> list[dict]:
    """Group one fact group's facts by their exact key set, keeping order within each table."""
    tables: dict[tuple, dict] = {}
    for fact in facts:
        columns = tuple(sorted(fact))
        table = tables.setdefault(columns, {"columns": list(columns), "rows": []})
        table["rows"].append([fact[c] for c in columns])
    return list(tables.values())


def decode_facts(document: Mapping) -> dict:
    out = {}
    for key, value in document.items():
        if key in FACT_GROUPS:
            out[key] = [dict(zip(t["columns"], row, strict=True)) for t in value for row in t["rows"]]
        else:
            out[key] = value
    return out


def render_facts(oracle_facts: Mapping[str, object], record_format: str) -> str:
    """The Condition C data block. Metadata first, then each fact group as tables."""
    if check_format(record_format) == "json":
        return json.dumps(oracle_facts, sort_keys=True, ensure_ascii=False, allow_nan=False)
    parts = [f"{_dumps(key)}:{_dumps(oracle_facts[key])}" for key in sorted(oracle_facts) if key not in FACT_GROUPS]
    for group in FACT_GROUPS:
        tables = fact_tables(oracle_facts[group])
        body = ",\n".join(
            _dumps({"columns": t["columns"]})[:-1] + ',"rows":[\n' + ",\n".join(_dumps(r) for r in t["rows"]) + "\n]}"
            for t in tables
        )
        parts.append(f'{_dumps(group)}:[\n{body}\n]')
    return "{\n" + ",\n".join(parts) + "\n}"


# ---- Condition A tool results ---------------------------------------------------------------------------------------
def result_records(records: list[dict], record_format: str, *, single: bool = False) -> dict:
    """The record part of a tool result: legacy ``records``/``record`` or ``tables``."""
    if check_format(record_format) == "json":
        if single:
            return {"record": records[0] if records else None}
        return {"records": records}
    return {"tables": record_tables(records)}


def render_tool_content(result: Mapping, record_format: str) -> str:
    """The text of a tool message. ``json`` is the legacy canonical JSON; ``tables-v1`` keeps rows on their own lines."""
    if check_format(record_format) == "json":
        return json.dumps(result, sort_keys=True, ensure_ascii=False, allow_nan=False)
    if "tables" not in result:
        return _dumps(dict(sorted(result.items())))
    rest = {k: v for k, v in sorted(result.items()) if k != "tables"}
    head = _dumps(rest)
    return head[:-1] + ("," if rest else "") + '"tables":' + render_tables(result["tables"]) + "}"


# ---- descriptions shown to the model --------------------------------------------------------------------------------
RECORDS_NOTE = (
    "Records are grouped into tables, one per application, record type and set of fields. Each table names its "
    "columns once, and each row is one record with its values in column order. null is a recorded empty value; a "
    "field that a record does not have is not one of its table's columns."
)
FACTS_NOTE = (
    "Each group of facts is given as tables: each table names its columns once, and each row is one fact with its "
    "values in column order."
)
TOOL_RESULTS_NOTE = (
    "Records come as tables: each table gives the application, record type and column names once, and each row is one "
    "record's values in column order (null is a recorded empty value; a field a record lacks is not a column)."
)
