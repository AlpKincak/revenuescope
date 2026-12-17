"""Prepare a matched A/B/C batch for the frozen grader (ADR-0006, D14).

* A rows are already in the 18-field run contract (the submission is the canonical JSON of the accepted
  ``submit_answer`` arguments) and pass through unchanged.
* B/C rows follow the ADR-0005 envelope rule: the allowed Markdown fence is removed for the grader view, and the
  recorded extraction method must match the original response.
* Every attempt is audited with source and derived hashes. Only each cell's terminal attempt (the highest
  ``attempt_index``) is graded; an earlier attempt exists only if the terminal one is an infrastructure re-attempt.

The historical ``adr0005_grader_input`` adapter is unchanged and keeps serving the hackathon batches.
"""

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


def prepare_matched_grader_input(*, raw: Path, manifest: Path, output: Path) -> dict:
    manifest_bytes = manifest.read_bytes()
    expected = _object(manifest_bytes)
    if expected.get("mode") != "matched-v1" or expected.get("submission_policy") != "adr-0005":
        raise ValueError("Expected a matched-v1 manifest with the ADR-0005 submission policy")
    batch_id = expected["batch_id"]
    cells = {(c["task_id"], c["model_id"], c["condition"], c["repeat_index"]) for c in expected["planned_cells"]}
    rows = raw.read_bytes()
    if not rows:
        raise ValueError("No raw rows supplied")
    seen, terminal, audit = set(), {}, []
    for line in rows.splitlines():
        row = _object(line)
        RAW_VALIDATOR.validate(row)
        cell = (row["task_id"], row["model_id"], row["condition"], row["repeat_index"])
        if row["batch_id"] != batch_id or cell not in cells or row["run_id"] != logical_run_id(batch_id, *cell):
            raise ValueError("Raw row does not belong to this matched batch")
        identity = row["run_id"], row["attempt_index"]
        if identity in seen:
            raise ValueError("Duplicate raw attempt")
        seen.add(identity)
        grader_row = dict(row)
        if row["condition"] == "A":
            if "extraction" in row:
                raise ValueError("Condition A rows carry no envelope extraction")
            if row["status"] == "completed" and _encoded(strict_json_loads(row["submission_raw"])) != _encoded(row["submission_parsed"]):
                raise ValueError("Condition A submission_raw disagrees with submission_parsed")
            method = None
        else:
            if "extraction" not in row:
                raise ValueError("B/C rows must record their ADR-0005 extraction")
            method = grader_row.pop("extraction")
            if row["status"] == "completed":
                text, actual = submission_json_text(row["submission_raw"])
                if actual != method or _encoded(strict_json_loads(text)) != _encoded(row["submission_parsed"]):
                    raise ValueError("Extraction method or parsed object disagrees with the original response")
                grader_row["submission_raw"] = text
            elif row["submission_parsed"] is not None:
                raise ValueError("A failed attempt cannot contain an accepted submission")
        encoded = _encoded(grader_row)
        audit.append({"run_id": row["run_id"], "attempt_index": row["attempt_index"], "condition": row["condition"],
                      "extraction": method, "source_row_sha256": hashlib.sha256(line).hexdigest(),
                      "grader_row_sha256": hashlib.sha256(encoded).hexdigest()})
        if row["run_id"] not in terminal or row["attempt_index"] > terminal[row["run_id"]][0]:
            terminal[row["run_id"]] = (row["attempt_index"], encoded)
    for entry in audit:
        entry["graded"] = terminal[entry["run_id"]][0] == entry["attempt_index"]
    graded = [terminal[run_id][1] + b"\n" for run_id in sorted(terminal)]
    result = {
        "batch_id": batch_id, "mode": "matched-v1",
        "source_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "source_jsonl_sha256": hashlib.sha256(rows).hexdigest(),
        "excluded_from_results": expected["excluded_from_results"],
        "graded_rows": len(graded), "rows": audit,
    }
    write_immutable(output / "grader-input.jsonl", b"".join(graded))
    write_immutable(output / "input-audit.json", _encoded(result) + b"\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare_matched_grader_input(raw=args.raw, manifest=args.manifest, output=args.output)
    print(f"Prepared {result['graded_rows']} grader rows from {len(result['rows'])} attempts. Raw rows were left unchanged.")


if __name__ == "__main__":
    main()
