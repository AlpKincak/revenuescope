"""Adapt the shared data loaders to the runner's model-visible inputs."""

import re
from pathlib import Path

from .conditions import PublicTask
from .visible import APPS


def _input_path(root: Path, area: str, relative_path: Path) -> Path:
    base = root.resolve() / area
    resolved = (base / relative_path).resolve()
    if base != base.resolve() or not resolved.is_relative_to(base):
        raise ValueError(f"Runner input escapes {area}/")
    return resolved


def load_public_task(root: Path, task_id: str) -> PublicTask:
    if not re.fullmatch(r"[a-z0-9_]+", task_id):
        raise ValueError("Invalid public task ID")
    task_dir = _input_path(root, "visible", Path("tasks"))
    for path in task_dir.glob("*.json"):
        _input_path(root, "visible", Path("tasks") / path.name)
    from revenuescope.data.io import load_public_tasks

    matches = [task for task in load_public_tasks(root) if task.get("task_id") == task_id]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one public task for {task_id}")
    data = matches[0]
    required = ("environment_id", "task_id", "pair_group_id", "objective")
    if (
        data.get("schema_version") != "1.0.0"
        or any(not isinstance(data.get(field), str) or not data[field] for field in required)
    ):
        raise ValueError("Invalid public task fields or schema version")
    return PublicTask(**{field: data[field] for field in required})


def load_visible_records(root: Path) -> list[dict]:
    for app in APPS:
        _input_path(root, "visible", Path(f"{app}.jsonl"))
    from revenuescope.data.io import load_visible

    records = []
    for app, rows in load_visible(root).items():
        for record in rows:
            if not isinstance(record, dict) or record.get("app") != app:
                raise ValueError(f"Record application disagrees with {app}.jsonl")
            records.append(record)
    return records


def load_oracle_facts(root: Path) -> dict:
    _input_path(root, "oracle", Path("oracle_facts.json"))
    from revenuescope.data.io import load_oracle_facts as load_oracle_view

    return load_oracle_view(root)
