"""Official v0.2 evaluation results: verified lineage from an approved plan to frozen scores (ADR-0007 A9).

The only way to obtain a report labelled "v0.2 evaluation results". Nothing a batch supplies about itself is trusted:

1. **Authority.** ``runner.authority.authorize`` — the same check execution uses (A10) — validates the approved plan
   bytes for the ``evaluation`` stage, the runner identities, tool-call policy, grader identity, registered analysis
   settings, spending terms and frozen dataset; the ledger is the approval's own (A11), never a path the caller gives.
2. **Dataset and grid.** The dataset root's index must hash to the frozen commitment, and its dataset hash and the
   protocol hash must equal the freeze record. The plan must name ``"task_ids": "all"`` and the registered
   conditions and repetitions; the complete model x task x condition x repetition grid is generated from it.
3. **Schedule and contents.** The batch manifest is regenerated from the plan and the dataset (prompts, protocol
   body, profiles, schedule, runner identity) and must be identical to the supplied one.
4. **Attempts.** Every raw row and transcript pair passes the shared lineage checks (``runner/lineage.py``); Condition
   A traces replay against the dataset; the receipt's file hashes match; attempt numbering follows D10; a re-attempt
   without its original is refused (local batches never produce one, and managed execution is disabled).
5. **Trusted grading.** Grader input is derived from the verified attempts and the frozen grader is re-executed in
   process; if a scores file is supplied, it must be byte-identical to the re-executed scores.
6. **Diagnostics and ambiguity** are recomputed from the verified rows and transcripts, never read from a sidecar.
7. **Completeness and producer evidence (A10, A11).** Every artifact is parsed strictly (no duplicate keys). The
   receipt's checksums must match, and every count and state it claims must equal the counts the shared derivation
   (``matched.receipt_counts``) computes from the exported attempts and the regenerated schedule. The spending binding
   must name the approved plan, stage and ledger, and every attempt in the snapshot must match exactly one producer
   record (row and transcript hashes) written to the ledger when it was committed.
8. **Publication is disabled (A11, I5)** until the publication milestone. Verification writes only restricted outputs
   (report and lineage); no supported path writes a public file with the official label.

The result carries a lineage sidecar: per terminal cell, the hashes of its raw row, transcript, grader input and score,
its profile hash and the runner identity, plus batch-level hashes. It is restricted material (it names runs); the
public projection is ``release.public_report``, which never carries the official label while publication is disabled.

    python -m revenuescope.analysis.official --batch EXPORT --root CONFIDENTIAL_ROOT --plan PLAN --output DIR
"""

import argparse
import hashlib
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from revenuescope.diagnostics.attribution import attribute
from revenuescope.diagnostics.worlds import World
from revenuescope.grading.context import load_environment
from revenuescope.grading.io import grade_rows, write_jsonl
from revenuescope.runner.authority import (
    APPROVAL_FIELDS, APPROVALS, REGISTERED_ANALYSIS, NotAuthorized, authorize, existing_ledger, grader_identity,
)
from revenuescope.runner.inputs import load_visible_records
from revenuescope.runner.lineage import transcript_bytes, verify_attempt_pair
from revenuescope.runner.matched import matched_manifest, prepare_inputs, receipt_counts, schedule
from revenuescope.runner.matched_grader_input import build_grader_input
from revenuescope.runner.private import create_private, private_dir
from revenuescope.runner.protocols import protocol_from_config
from revenuescope.runner.records import RAW_VALIDATOR
from revenuescope.runner.replay import replay_trace
from revenuescope.runner.schedule import logical_run_id
from revenuescope.runner.tool_client import MALFORMED_TOOL_CALL

from . import inference as inf
from . import release
from .release import strict_loads

ROOT = Path(__file__).resolve().parents[2]
INFRASTRUCTURE = ("provider_error", "harness_error")
OFFICIAL_LABEL = "v0.2 evaluation results"


class NotOfficial(ValueError):
    """The batch cannot be reported as official evaluation results; every problem is listed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _ambiguity(rows: list[dict], transcripts: dict, manifest: dict) -> dict:
    """Ambiguous malformed-tool-call attempts, from verified transcript failure records (never a supplied list)."""
    first, again, routes = [], [], {}
    for row in rows:
        failure = transcripts[row["run_id"], row["attempt_index"]].get("failure") or {}
        if failure.get("kind") == MALFORMED_TOOL_CALL and failure.get("classification") == "ambiguous_infrastructure":
            (first if row["attempt_index"] == 0 else again).append(row["run_id"])
            profile = manifest["profiles"][row["model_id"]]
            routes[row["run_id"]] = failure.get("served_by") or profile.get("gateway_route") or profile.get("provider")
    return {"ambiguous_first_attempts": sorted(first), "ambiguous_reattempts": sorted(again), "routes": routes}


def verify_official(batch: Path, root: Path, plan_path: Path, *, approvals_path: Path = APPROVALS,
                    freeze: dict | None = None, split: str | None = None, scores_path: Path | None = None) -> dict:
    """Verify a local matched batch export (``<batch>/raw/``) end to end and return its verified rows, scores,
    diagnostics, ambiguity and lineage. Raises ``NotOfficial`` listing every problem. ``freeze`` and ``split`` are
    test-only stand-ins for the frozen held-out split (``authority.authorize``)."""
    try:
        auth = authorize(plan_path, root, approvals_path=approvals_path, freeze=freeze, split=split)
        ledger = existing_ledger(auth)
    except NotAuthorized as exc:
        raise NotOfficial(str(exc)) from None
    if auth.stage != "evaluation":
        raise NotOfficial(f"the approval is for {auth.stage}; only an evaluation-stage plan yields official results")
    split, approval, plan = auth.split, auth.approval, auth.plan
    plan_bytes = Path(plan_path).read_bytes()
    problems = []
    raw = batch / "raw"
    manifest_bytes = (raw / "manifest.json").read_bytes()
    manifest = strict_loads(manifest_bytes)
    expected = matched_manifest(plan, prepare_inputs(plan, root), batch_id=manifest.get("batch_id"), root=root,
                                git_commit=manifest.get("git_commit"), created_at=manifest.get("created_at"))
    if manifest != expected:
        differing = sorted(k for k in set(manifest) | set(expected) if manifest.get(k) != expected.get(k))
        problems.append(f"the manifest differs from the one the approved plan generates: {differing[:8]}")
    receipt = strict_loads((raw / "receipt.json").read_bytes())
    problems += receipt_problems(receipt, raw, manifest, plan)
    binding = strict_loads((raw / "spend-binding.json").read_bytes()) if (raw / "spend-binding.json").is_file() else {}
    if (binding.get("ledger_id"), binding.get("authorization"), binding.get("stage"), binding.get("plan_sha256"),
            binding.get("model")) != (ledger.ledger_id, approval["spending_authorization"], "evaluation",
                                      auth.plan_sha256, None):
        problems.append("the batch's spending binding does not name this ledger, the approved plan and stage")
    if problems:
        raise NotOfficial("; ".join(problems))

    raw_bytes = (raw / "raw.jsonl").read_bytes()
    rows = [strict_loads(line) for line in raw_bytes.splitlines() if line.strip()]
    transcripts = {}
    for line in (raw / "transcripts.jsonl").read_bytes().splitlines():
        if line.strip():
            t = strict_loads(line)
            key = (t.get("run_id"), t.get("attempt_index"))
            if key in transcripts:
                problems.append(f"two transcripts for {key}")
            transcripts[key] = t
    planned = {logical_run_id(manifest["batch_id"], c["task_id"], c["model_id"], c["condition"], c["repeat_index"])
               for c in manifest["planned_cells"]}
    protocol = protocol_from_config(manifest["dataset_protocol"])
    worlds: dict[str, list] = {}
    attempts: dict[str, dict[int, str]] = defaultdict(dict)
    for row in rows:
        RAW_VALIDATOR.validate(row)
        if row["run_id"] not in planned:
            problems.append(f"an unplanned attempt {row['run_id']}")
            continue
        if row["attempt_index"] in attempts[row["run_id"]]:
            problems.append(f"a duplicate attempt {row['run_id']} {row['attempt_index']}")
        attempts[row["run_id"]][row["attempt_index"]] = row["status"]
        transcript = transcripts.get((row["run_id"], row["attempt_index"]))
        if transcript is None:
            problems.append(f"no transcript for {row['run_id']} attempt {row['attempt_index']}")
            continue
        problems += [f"{row['run_id']} attempt {row['attempt_index']}: {p}" for p in
                     verify_attempt_pair(row, transcript, manifest)]
        if row["condition"] == "A":
            env = row["environment_id"]
            if env not in worlds:
                worlds[env] = load_visible_records(root / "data" / split / env)
            mismatches = replay_trace(row, worlds[env], policy=protocol.policy,
                                      max_retrieval_calls=protocol.max_retrieval_calls,
                                      max_submissions=protocol.max_submissions, record_format=protocol.record_format)
            if mismatches:
                problems.append(f"{row['run_id']}: the tool trace does not replay")
    if set(transcripts) != {(r["run_id"], r["attempt_index"]) for r in rows}:
        problems.append("transcripts and raw rows do not correspond one to one")
    for run_id, by_index in attempts.items():
        if min(by_index) != 0:
            problems.append(f"{run_id}: a re-attempt without its original attempt has no verified loss record")
        if any(by_index[i] not in INFRASTRUCTURE for i in sorted(by_index)[:-1]):
            problems.append(f"{run_id}: a model outcome was re-attempted")
    produced = {(e["run_id"], e["attempt_index"], e["raw_sha256"], e["transcript_sha256"])
                for e in ledger.attempts(manifest.get("batch_id"))}
    snapshot = {(r["run_id"], r["attempt_index"], _sha(line), _sha(transcript_bytes(transcripts[r["run_id"], r["attempt_index"]])))
                for r, line in zip(rows, [x for x in raw_bytes.splitlines(keepends=True) if x.strip()])
                if (r["run_id"], r["attempt_index"]) in transcripts}
    if produced != snapshot:
        problems.append(f"the snapshot's attempts do not match the producer records in the ledger "
                        f"({len(snapshot - produced)} unrecorded or altered, {len(produced - snapshot)} missing)")
    if problems:
        raise NotOfficial("; ".join(problems[:20]) + (f"; and {len(problems) - 20} more" if len(problems) > 20 else ""))

    graded, audit = build_grader_input(raw_bytes, manifest_bytes)
    grader_rows = [json.loads(line) for line in graded]
    contexts = {}
    scores = []
    for row in grader_rows:
        env = row["environment_id"]
        if env not in contexts:
            contexts[env] = load_environment(root / "data" / split / env)
        scores.extend(grade_rows([row], contexts[env], score_relationships=True))
    with tempfile.TemporaryDirectory() as tmp:
        write_jsonl(Path(tmp) / "scores.jsonl", scores)
        score_bytes = (Path(tmp) / "scores.jsonl").read_bytes()
    if scores_path is not None and scores_path.read_bytes() != score_bytes:
        raise NotOfficial("the supplied scores differ from the frozen grader's re-execution (altered scores)")
    world_cache = {}
    diagnostics = []
    for row, score in zip(grader_rows, scores):
        env = row["environment_id"]
        if env not in world_cache:
            world_cache[env] = World.load(root / "data" / split / env)
        diagnostics.append(attribute(row, score, world_cache[env]))
    by_key = {(r["run_id"], r["attempt_index"]): r for r in rows}
    line_of = {(strict_loads(line)["run_id"], strict_loads(line)["attempt_index"]): line
               for line in raw_bytes.splitlines() if line.strip()}
    lineage = {
        "approval": {k: approval[k] for k in APPROVAL_FIELDS},
        "plan_sha256": _sha(plan_bytes), "manifest_sha256": _sha(manifest_bytes), "ledger_id": ledger.ledger_id,
        "raw_sha256": _sha(raw_bytes),
        "transcripts_sha256": _sha((raw / "transcripts.jsonl").read_bytes()), "scores_sha256": _sha(score_bytes),
        "grader_source_sha256": grader_identity(), "runner_source_sha256": manifest["runner_source_sha256"],
        "batch_runner_sha256": manifest["batch_runner_sha256"],
        "cells": [{"run_id": row["run_id"], "attempt_index": row["attempt_index"],
                   "raw_row_sha256": _sha(line_of[row["run_id"], row["attempt_index"]]),
                   "transcript_sha256": _sha(transcript_bytes(transcripts[row["run_id"], row["attempt_index"]])),
                   "grader_input_sha256": _sha(line), "score_sha256": score["score_hash"],
                   "profile_sha256": manifest["profiles"][row["model_id"]]["sha256"]}
                  for row, line, score in zip(grader_rows, graded, scores)],
    }
    return {"plan": plan, "split": split, "manifest": manifest, "scores": scores, "score_bytes": score_bytes,
            "diagnostics": diagnostics, "ambiguity": _ambiguity(rows, transcripts, manifest), "audit": audit,
            "receipt": receipt, "lineage": lineage}


RECEIPT_FILES = {"raw.jsonl", "transcripts.jsonl", "manifest.json", "spend-binding.json"}


def receipt_problems(receipt: dict, raw: Path, manifest: dict, plan) -> list[str]:
    """A complete, consistent export receipt (A10, A11 I4): every checksum present and matching, and every count and
    state equal to what the shared derivation computes from the exported attempts and the schedule regenerated from the
    approved plan. A complete batch is required."""
    problems = []
    digests = receipt.get("sha256")
    if not isinstance(digests, dict) or set(digests) != RECEIPT_FILES:
        problems.append("the receipt does not carry the checksum of every exported file")
    else:
        for name, digest in digests.items():
            if not (raw / name).is_file() or _sha((raw / name).read_bytes()) != digest:
                problems.append(f"{name} does not match its receipt hash")
    if receipt.get("batch_id") != manifest.get("batch_id"):
        problems.append("the receipt belongs to another batch")
    lines = [x for x in (raw / "raw.jsonl").read_bytes().splitlines() if x.strip()] if (raw / "raw.jsonl").is_file() else []
    attempts: dict[str, list[dict]] = defaultdict(list)
    for row in sorted((strict_loads(x) for x in lines), key=lambda r: (r.get("run_id"), r.get("attempt_index"))):
        attempts[row.get("run_id")].append(row)
    interruptions = receipt.get("interruptions") if isinstance(receipt.get("interruptions"), list) else []
    derived = receipt_counts([r.run_id for r in schedule(plan, manifest.get("batch_id"))], attempts, interruptions)
    differing = sorted(k for k, v in derived.items() if receipt.get(k) != v)
    if differing:
        problems.append(f"the receipt's {differing} differ from the counts derived from the exported attempts")
    if not derived["batch_complete"]:
        problems.append("the batch has pending or missing cells")
    return problems


def official_report(batch: Path, root: Path, plan_path: Path, **kw) -> tuple[dict, dict]:
    """(report, lineage). The report is labelled evaluation results only if every check passes and the batch is final."""
    verified = verify_official(batch, root, plan_path, **kw)
    plan_tasks = set(verified["plan"].task_ids)
    meta = {t: m for t, m in inf.task_meta(root).items() if t in plan_tasks}
    report = inf.report(verified["scores"], meta, verified["diagnostics"], manifest=verified["manifest"],
                        ambiguity=verified["ambiguity"], **REGISTERED_ANALYSIS)
    if not report["reconciliation"]["final"]:
        outcomes = report["reconciliation"]["outcomes"]
        raise NotOfficial(f"the batch is incomplete: {outcomes['infrastructure_not_reattempted']} infrastructure cells "
                          f"await their re-attempt and {outcomes['unrecorded']} cells are unrecorded")
    report["label"] = OFFICIAL_LABEL
    report["official"] = {k: verified["lineage"][k] for k in verified["lineage"] if k not in ("cells", "approval")}
    return report, verified["lineage"]


class PublicationDisabled(RuntimeError):
    """Official publication is disabled until the publication milestone (ADR-0007 A11, I5)."""


def publish(*args, **kwargs):
    """Disabled (A11, I5). A public file with the official label will be written only at the publication milestone,
    by a release path that re-verifies the source snapshot itself; until then no supported path can produce one."""
    raise PublicationDisabled("Official publication is disabled until the publication milestone (ADR-0007 A11); "
                              "use official_report for restricted verification")


def write_restricted(batch: Path, root: Path, plan_path: Path, output: Path, **kw) -> dict:
    """Verify, then write the restricted report and lineage (never a public file)."""
    report, lineage = official_report(batch, root, plan_path, **kw)
    if output.exists():
        raise FileExistsError(f"{output} exists; restricted outputs are never overwritten")
    private_dir(output)                          # A12: owner-only from the moment of creation, whatever the umask
    create_private(output / "report.json", (json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    create_private(output / "lineage.json", (json.dumps(lineage, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return {"report": "report.json", "lineage": "lineage.json"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--batch", type=Path, required=True, help="a local matched batch export (contains raw/)")
    parser.add_argument("--root", type=Path, required=True, help="the confidential v0.2 dataset root")
    parser.add_argument("--plan", type=Path, required=True, help="the approved evaluation plan")
    parser.add_argument("--scores", type=Path, help="optional scores to check against the re-executed grader")
    parser.add_argument("--output", type=Path, required=True, help="a new directory for the outputs")
    args = parser.parse_args(argv)
    try:
        write_restricted(args.batch, args.root, args.plan, args.output, scores_path=args.scores)
    except (NotOfficial, ValueError) as exc:
        parser.exit(2, f"Not evaluation results: {exc}\n")
    print(f"Verified. Restricted report and lineage in {args.output}. Official publication is disabled until the "
          "publication milestone (ADR-0007 A11).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
