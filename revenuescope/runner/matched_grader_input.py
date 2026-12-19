"""Prepare a matched A/B/C batch for the frozen grader (ADR-0006, D14).

* A rows are already in the 18-field run contract (the submission is the canonical JSON of the accepted
  ``submit_answer`` arguments) and pass through unchanged.
* B/C rows follow the ADR-0005 envelope rule: the allowed Markdown fence is removed for the grader view, and the
  recorded extraction method must match the original response.
* Every attempt is audited with source and derived hashes. Only each cell's terminal attempt (the highest
  ``attempt_index``) is graded; an earlier attempt exists only if the terminal one is an infrastructure re-attempt.
  Since ADR-0007 A8 this is enforced, not assumed: attempt indexes are 0 or 1 (one re-attempt at most, D10), and
  every earlier attempt must be an infrastructure failure. A cell with only attempt 1 is a re-attempt after an
  original that left no artifact; such cells are listed. The audit records each attempt's
  status and lists every planned cell that has no attempt at all, so no scheduled cell disappears silently.

The historical ``adr0005_grader_input`` adapter is unchanged and keeps serving the hackathon batches.
"""

import argparse
import hashlib
import json
from pathlib import Path

from .attempt_store import write_immutable
from .extraction import strict_json_loads, submission_json_text
from .matched_retry import INFRASTRUCTURE, MAX_ATTEMPTS
from .tool_client import MALFORMED_TOOL_CALL
from .records import RAW_VALIDATOR
from .schedule import logical_run_id


def _object(raw: bytes) -> dict:
    value = strict_json_loads(raw)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def _encoded(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def provenance(row: dict) -> str | None:
    """ADR-0007 A8.7: an infrastructure attempt ended by a malformed tool call is ``ambiguous_malformed_tool_call``;
    any other infrastructure attempt is ``infrastructure``; model outcomes have none. Read from the fixed error code,
    never from content or outcomes."""
    if row["status"] not in INFRASTRUCTURE:
        return None
    return "ambiguous_malformed_tool_call" if str(row.get("error") or "").startswith(MALFORMED_TOOL_CALL) \
        else "infrastructure"


def build_grader_input(rows: bytes, manifest_bytes: bytes) -> tuple[list[bytes], dict]:
    """The terminal grader rows and the input audit, derived from raw attempt bytes and the manifest bytes. Pure: the
    official verifier (ADR-0007 A9) recomputes it from verified attempts instead of trusting a supplied audit."""
    expected = _object(manifest_bytes)
    if expected.get("mode") != "matched-v1" or expected.get("submission_policy") != "adr-0005":
        raise ValueError("Expected a matched-v1 manifest with the ADR-0005 submission policy")
    batch_id = expected["batch_id"]
    cells = {(c["task_id"], c["model_id"], c["condition"], c["repeat_index"]) for c in expected["planned_cells"]}
    statuses: dict[str, dict[int, str]] = {}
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
        statuses.setdefault(row["run_id"], {})[row["attempt_index"]] = row["status"]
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
                      "status": row["status"], "infrastructure_provenance": provenance(row),
                      "extraction": method, "source_row_sha256": hashlib.sha256(line).hexdigest(),
                      "grader_row_sha256": hashlib.sha256(encoded).hexdigest()})
        if row["run_id"] not in terminal or row["attempt_index"] > terminal[row["run_id"]][0]:
            terminal[row["run_id"]] = (row["attempt_index"], encoded)
    no_original_artifact = []
    for run_id, attempts in sorted(statuses.items()):
        if not set(attempts) <= set(range(MAX_ATTEMPTS)):
            raise ValueError(f"{run_id}: attempts {sorted(attempts)}; expected 0 and at most one re-attempt (D10)")
        if min(attempts) > 0:
            no_original_artifact.append(run_id)      # the original produced no artifact; its re-attempt is terminal
        earlier = [attempts[i] for i in sorted(attempts)[:-1]]
        if any(status not in INFRASTRUCTURE for status in earlier):
            raise ValueError(f"{run_id}: a model outcome was re-attempted ({earlier}); only infrastructure failures "
                             "may be (D10)")
    for entry in audit:
        entry["graded"] = terminal[entry["run_id"]][0] == entry["attempt_index"]
    missing = sorted(logical_run_id(batch_id, *cell) for cell in cells)
    missing = [run_id for run_id in missing if run_id not in terminal]
    graded = [terminal[run_id][1] + b"\n" for run_id in sorted(terminal)]
    result = {
        "batch_id": batch_id, "mode": "matched-v1",
        "source_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "source_jsonl_sha256": hashlib.sha256(rows).hexdigest(),
        "excluded_from_results": expected["excluded_from_results"],
        "planned_cells": len(cells), "missing_planned_cells": missing,
        "reattempted_without_original_artifact": no_original_artifact,
        "ambiguous_first_attempts": sorted(e["run_id"] for e in audit if e["attempt_index"] == 0
                                           and e["infrastructure_provenance"] == "ambiguous_malformed_tool_call"),
        "ambiguous_reattempts": sorted(e["run_id"] for e in audit if e["attempt_index"] > 0
                                       and e["infrastructure_provenance"] == "ambiguous_malformed_tool_call"),
        "graded_rows": len(graded), "rows": audit,
    }
    return graded, result


def prepare_matched_grader_input(*, raw: Path, manifest: Path, output: Path) -> dict:
    graded, result = build_grader_input(raw.read_bytes(), manifest.read_bytes())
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
    print(f"Prepared {result['graded_rows']} grader rows from {len(result['rows'])} attempts; "
          f"{len(result['missing_planned_cells'])} of {result['planned_cells']} planned cells have no attempt. "
          "Raw rows were left unchanged.")


if __name__ == "__main__":
    main()
