"""Load Alp's on-disk private artifacts for offline grading only.

This module is never imported by model-facing code. It does not import the solver.
"""

import re
from pathlib import Path

from .io import read_jsonl
from .scorer import ArtifactError, stable_json, strict_loads


def load_environment(path):
    path = Path(path)

    def load(relative):
        return strict_loads((path / relative).read_text(encoding="utf-8"))

    graph = load("private/world.json")
    id_map = load("private/id_map.json")
    records = [row for app in ("crm", "slack", "finance")
               for row in read_jsonl(path / "visible" / f"{app}.jsonl")]
    source_ids = [row["record_id"] for row in records]
    if len(source_ids) != len(set(source_ids)):
        raise ArtifactError("Duplicate source IDs in environment")
    mentioned = set(re.findall(r"(?:crm|slack|finance):[a-zA-Z0-9_]+", stable_json(records)))
    visible_mappings = [row for row in id_map["mappings"] if row["local_id"] in mentioned]
    raw_visibility = {
        "source_ids": sorted(source_ids),
        "object_ids": sorted(row["local_id"] for row in visible_mappings),
        "financial_record_ids": sorted(row["local_id"] for row in visible_mappings if row["kind"] == "financial_record"),
    }
    oracle = load("oracle/oracle_facts.json")
    oracle_objects = oracle["entities"] + oracle["financial_records"]
    oracle_sources = [row["oracle_fact_id"] for row in oracle_objects + oracle["relationships"]]
    oracle_local_ids = {row["local_id"] for row in oracle["identity_mappings"]}
    oracle_visibility = {
        "source_ids": sorted(oracle_sources),
        "object_ids": sorted({row["id"] for row in oracle_objects} | oracle_local_ids),
        "financial_record_ids": sorted({row["id"] for row in oracle["financial_records"]} |
                                       {row["local_id"] for row in oracle["identity_mappings"] if row["kind"] == "financial_record"}),
    }
    reporting_dates = {}
    for task in sorted((path / "visible" / "tasks").glob("*.json")):
        public = load(task.relative_to(path))
        task_id = public["task_id"]
        if (public["environment_id"] != graph["environment_id"] or task.stem != task_id
                or task_id in reporting_dates):
            raise ArtifactError("Public task does not join to the grading environment")
        reporting_dates[task_id] = public["reporting_date"]
    return dict(schema_version="1.0.0", graph=graph, id_map=id_map,
                keys=[strict_loads(key.read_text(encoding="utf-8"))
                      for key in sorted((path / "private" / "keys").glob("*.json"))],
                reporting_dates=reporting_dates,
                visibility={"A": raw_visibility, "B": raw_visibility, "C": oracle_visibility})
