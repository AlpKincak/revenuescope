"""Loaders and deterministic writers for RevenueScope environment directories.

Environment directory layout (docs/CONTRACT.md section 4)::

    <env_dir>/
      manifest.json              env manifest: file list + sha256 (no answers)
      visible/crm.jsonl          model-visible source records, one app per file
      visible/slack.jsonl
      visible/finance.jsonl
      visible/tasks/<task_id>.json   public task specs (no answer fields)
      oracle/oracle_facts.json   condition C factual view (no task selections)
      private/world.json         canonical world (entities, records, relationships)
      private/id_map.json        local observable ID -> canonical ID
      private/keys/<task_id>.json  private answer keys

Model-facing code (condition builders, tools) may use ONLY ``load_visible``,
``load_public_tasks`` and ``load_oracle_facts``. Everything under ``private/``
is for the solver, validator and grader.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = "1.0.0"
APPS = ("crm", "slack", "finance")
REPO_ROOT = Path(__file__).resolve().parents[2]


# ---------------------------------------------------------------- writing

def dumps(obj: Any) -> str:
    """Stable, sorted, UTF-8 JSON serialization used for every artifact."""
    return json.dumps(obj, sort_keys=True, indent=2, ensure_ascii=False) + "\n"


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(obj), encoding="utf-8")


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows]
    path.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- reading

def read_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    text = Path(path).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def load_visible(env_dir: Path) -> dict[str, list[dict[str, Any]]]:
    """Model-visible app records keyed by app name, in stable record_id order."""
    env_dir = Path(env_dir)
    out = {}
    for app in APPS:
        rows = read_jsonl(env_dir / "visible" / f"{app}.jsonl")
        out[app] = sorted(rows, key=lambda r: r["record_id"])
    return out


def load_public_tasks(env_dir: Path) -> list[dict[str, Any]]:
    task_dir = Path(env_dir) / "visible" / "tasks"
    return [read_json(p) for p in sorted(task_dir.glob("*.json"))]


def load_oracle_facts(env_dir: Path) -> dict[str, Any]:
    return read_json(Path(env_dir) / "oracle" / "oracle_facts.json")


def load_world(env_dir: Path) -> dict[str, Any]:
    return read_json(Path(env_dir) / "private" / "world.json")


def load_id_map(env_dir: Path) -> dict[str, Any]:
    return read_json(Path(env_dir) / "private" / "id_map.json")


def load_keys(env_dir: Path) -> dict[str, dict[str, Any]]:
    key_dir = Path(env_dir) / "private" / "keys"
    keys = [read_json(p) for p in sorted(key_dir.glob("*.json"))]
    return {k["task_id"]: k for k in keys}


def discover_env_dirs(root: Path | None = None) -> list[Path]:
    """All environment directories (fixtures + data splits) under the repo."""
    root = Path(root) if root else REPO_ROOT
    candidates = list((root / "fixtures").glob("*/manifest.json"))
    candidates += list((root / "data").glob("*/*/manifest.json"))
    return sorted(p.parent for p in candidates)
