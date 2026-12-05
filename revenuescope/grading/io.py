"""Strict JSONL ingestion, explicit attempt selection and private context joins."""

from collections import defaultdict
from pathlib import Path

from .scorer import ArtifactError, grade, stable_json, strict_loads


def read_jsonl(path):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            raise ArtifactError(f"{path}:{number}: blank JSONL row")
        try:
            row = strict_loads(line)
        except ValueError as exc:
            raise ArtifactError(f"{path}:{number}: {exc}") from exc
        if not isinstance(row, dict):
            raise ArtifactError(f"{path}:{number}: expected an object")
        rows.append(row)
    if not rows:
        raise ArtifactError(f"{path}: empty artifact")
    return rows


def select_attempts(rows, selection=None):
    grouped = defaultdict(list)
    identities = set()
    for row in rows:
        identity = (row["run_id"], row["attempt_index"])
        if identity in identities:
            raise ArtifactError(f"Duplicate immutable attempt: {identity}")
        identities.add(identity)
        grouped[row["run_id"]].append(row)
    if selection is not None and set(selection) != set(grouped):
        raise ArtifactError("Attempt selection must explicitly cover exactly the input logical run IDs")
    selected = []
    for run_id, attempts in sorted(grouped.items()):
        if selection is None:
            if len(attempts) != 1:
                raise ArtifactError(f"Multiple attempts for {run_id}; supply a predeclared --selection file")
            selected.append(attempts[0])
        else:
            if type(selection[run_id]) is not int or selection[run_id] < 0:
                raise ArtifactError("Selected attempt indexes must be nonnegative integers")
            matches = [row for row in attempts if row["attempt_index"] == selection[run_id]]
            if len(matches) != 1:
                raise ArtifactError(f"Selected attempt not present: {run_id}")
            selected.append(matches[0])
    return selected


def grade_rows(rows, bundle, selection=None, *, score_relationships=True):
    if bundle.get("schema_version") != "1.0.0":
        raise ArtifactError("Unsupported grader-context version")
    keys = {}
    for key in bundle["keys"]:
        identity = (key["environment_id"], key["task_id"])
        if identity in keys:
            raise ArtifactError(f"Duplicate private key: {identity}")
        keys[identity] = key
    scores = []
    for row in select_attempts(rows, selection):
        identity = (row["environment_id"], row["task_id"])
        if identity not in keys or row["condition"] not in bundle["visibility"]:
            raise ArtifactError(f"Missing key/condition-specific visibility for {identity}/{row['condition']}")
        scores.append(grade(row, keys[identity], bundle["id_map"], bundle["graph"],
                            bundle["visibility"][row["condition"]],
                            reporting_date=bundle.get("reporting_dates", {}).get(row["task_id"]),
                            score_relationships=score_relationships))
    return scores


def write_jsonl(path, rows):
    # Never truncate raw runs or silently replace an earlier derived artifact.
    content = "".join(stable_json(row) + "\n" for row in rows)
    with Path(path).open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(content)
