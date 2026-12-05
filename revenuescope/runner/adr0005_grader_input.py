"""Prepare an auditable ADR-0005 input view for the frozen strict-JSON grader."""

import argparse
import hashlib
import json
from pathlib import Path

from .attempt_store import write_immutable
from .extraction import strict_json_loads, submission_json_text
from .records import RAW_VALIDATOR
from .schedule import logical_run_id


def _object(raw: bytes) -> dict:
    value = strict_json_loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def _encoded(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def _hash(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def prepare_grader_input(*, raw: Path, manifest: Path, output: Path) -> dict:
    manifest_bytes = manifest.read_bytes()
    expected = _object(manifest_bytes)
    if expected.get("submission_policy") != "adr-0005" or expected.get("mode") not in (
        "valkyrie-adr0005-calibration", "valkyrie-adr0005-pilot", "valkyrie-adr0005-heldout",
    ):
        raise ValueError("The adapter only accepts ADR-0005 manifests, never the original strict smoke")
    batch_id = expected["batch_id"]
    cells = {
        (cell["task_id"], cell["model_id"], cell["condition"], cell["repeat_index"])
        for cell in expected["planned_cells"]
    }
    rows = raw.read_bytes()
    if not rows:
        raise ValueError("No raw rows supplied")
    adapted = []
    audit = []
    seen = set()
    for line in rows.splitlines():
        row = _object(line)
        RAW_VALIDATOR.validate(row)
        cell = (row["task_id"], row["model_id"], row["condition"], row["repeat_index"])
        if (
            row["batch_id"] != batch_id or cell not in cells
            or row["run_id"] != logical_run_id(batch_id, *cell)
            or "extraction" not in row
        ):
            raise ValueError("Raw row does not belong to the ADR-0005 batch")
        identity = row["run_id"], row["attempt_index"]
        if identity in seen:
            raise ValueError("Duplicate raw attempt")
        seen.add(identity)

        grader_row = row.copy()
        method = grader_row.pop("extraction")
        if row["status"] == "completed":
            text, actual_method = submission_json_text(row["submission_raw"])
            candidate = strict_json_loads(text)
            if (
                not isinstance(candidate, dict) or actual_method != method
                or _encoded(candidate) != _encoded(row["submission_parsed"])
            ):
                raise ValueError("Extraction method or parsed object disagrees with the original response")
            grader_row["submission_raw"] = text
        elif row["submission_parsed"] is not None:
            raise ValueError("A failed attempt cannot contain an accepted submission")
        encoded = _encoded(grader_row)
        adapted.append(encoded + b"\n")
        audit.append({
            "run_id": row["run_id"],
            "attempt_index": row["attempt_index"],
            "extraction": method,
            "source_row_sha256": _hash(line),
            "grader_row_sha256": _hash(encoded),
        })
    result = {
        "batch_id": batch_id,
        "source_manifest_sha256": _hash(manifest_bytes),
        "source_jsonl_sha256": _hash(rows),
        "excluded_from_results": expected["excluded_from_results"],
        "rows": audit,
    }
    write_immutable(output / "grader-input.jsonl", b"".join(adapted))
    write_immutable(output / "extraction-audit.json", _encoded(result) + b"\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare_grader_input(raw=args.raw, manifest=args.manifest, output=args.output)
    print(f"Prepared {len(result['rows'])} derived grader rows. Original responses were left unchanged.")


if __name__ == "__main__":
    main()
