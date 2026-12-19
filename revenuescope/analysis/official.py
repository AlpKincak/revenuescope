"""Official v0.2 evaluation results: verified lineage from an approved plan to frozen scores (ADR-0007 A9).

The only way to obtain a report labelled "v0.2 evaluation results". Nothing a batch supplies about itself is trusted:

1. **Authority.** The plan file's SHA-256 must appear in ``decisions/evaluation-approvals.json`` (a separately
   approved, committed record). The approval pins the runner identity, the tool-call policy, the frozen grader's
   source identity and the registered analysis settings (2,000 resamples, seed 0).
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
7. **Completeness.** Reconciliation must be final: no pending re-attempt, interruption or unrecorded cell.

The result carries a lineage sidecar: per terminal cell, the hashes of its raw row, transcript, grader input and score,
its profile hash and the runner identity, plus batch-level hashes. It is restricted material (it names runs); the
public projection is ``release.public_report``.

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
from revenuescope.runner.inputs import load_visible_records
from revenuescope.runner.lineage import transcript_bytes, verify_attempt_pair
from revenuescope.runner.matched import load_plan, matched_manifest, prepare_inputs
from revenuescope.runner.matched_grader_input import build_grader_input
from revenuescope.runner.protocols import load_protocol, protocol_from_config
from revenuescope.runner.records import RAW_VALIDATOR
from revenuescope.runner.replay import replay_trace
from revenuescope.runner.schedule import logical_run_id
from revenuescope.runner.tool_client import MALFORMED_TOOL_CALL, TOOL_CALL_POLICY

from . import inference as inf
from .reconcile import reconcile

ROOT = Path(__file__).resolve().parents[2]
APPROVALS = ROOT / "decisions" / "evaluation-approvals.json"
FREEZE = ROOT / "datasets" / "v0.2" / "freeze.json"
REGISTERED_ANALYSIS = {"resamples": 2000, "seed": 0}             # ANALYSIS.md section 2
REGISTERED_DESIGN = {"conditions": ["A", "B", "C"], "repetitions": 3}   # ANALYSIS.md section 1
APPROVAL_FIELDS = ("plan_sha256", "approved_by", "approved_on", "runner_source_sha256", "batch_runner_sha256",
                   "tool_call_policy", "grader_source_sha256", "analysis")
INFRASTRUCTURE = ("provider_error", "harness_error")


class NotOfficial(ValueError):
    """The batch cannot be reported as official evaluation results; every problem is listed."""


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def grader_identity() -> str:
    """SHA-256 over the frozen grader's source files (path and bytes)."""
    digest = hashlib.sha256()
    for path in sorted((ROOT / "revenuescope" / "grading").glob("*.py")):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def approval_for(plan_bytes: bytes, approvals_path: Path = APPROVALS) -> dict:
    registry = json.loads(approvals_path.read_text(encoding="utf-8"))
    if registry.get("schema") != "revenuescope-evaluation-approvals-1":
        raise NotOfficial("Unknown approvals registry")
    sha = _sha(plan_bytes)
    matches = [a for a in registry.get("approvals", []) if a.get("plan_sha256") == sha]
    if len(matches) != 1:
        raise NotOfficial(f"The plan {sha[:12]} has no (or more than one) approval in {approvals_path.name}")
    approval = matches[0]
    missing = [k for k in APPROVAL_FIELDS if not approval.get(k)]
    if missing:
        raise NotOfficial(f"The approval lacks {missing}")
    return approval


def resolve_plan(plan_data: dict, root: Path, freeze: dict, split: str) -> dict:
    """Check the dataset against the freeze record and expand ``"task_ids": "all"`` to the split's complete task set."""
    problems = []
    index_bytes = (root / "index.json").read_bytes()
    index = json.loads(index_bytes)
    if _sha(index_bytes) != freeze["index_sha256"]:
        problems.append("the dataset index does not hash to the frozen commitment")
    if index.get("dataset_hash") != freeze["dataset_hash"]:
        problems.append("the dataset hash differs from the freeze record")
    if load_protocol(plan_data.get("dataset", "")).sha256 != freeze["protocol_sha256"]:
        problems.append("the protocol differs from the freeze record")
    if plan_data.get("purpose") != "evaluation" or plan_data.get("split") != split:
        problems.append(f"the plan is not an evaluation plan on the {split} split")
    if plan_data.get("task_ids") != "all":
        problems.append('the plan must name "task_ids": "all"; an abridged grid is never official')
    for key, value in REGISTERED_DESIGN.items():
        if plan_data.get(key) != value:
            problems.append(f"the plan's {key} {plan_data.get(key)!r} is not the registered {value!r}")
    if problems:
        raise NotOfficial("; ".join(problems))
    environments = [e for e in index["environments"] if e.get("split") == split]
    for env in environments:          # every world's manifest and every file it lists match the committed hashes
        world = root / "data" / split / env["environment_id"]
        manifest_path = world / "manifest.json"
        if not manifest_path.is_file() or _sha(manifest_path.read_bytes()) != env["manifest_sha256"]:
            problems.append(f"world {env['environment_id']} does not match its committed manifest hash")
            continue
        world_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for rel, digest in world_manifest.get("files", {}).items():
            path = world / rel
            if not path.is_file() or _sha(path.read_bytes()) != digest:
                problems.append(f"world {env['environment_id']}: {rel} does not match its manifest")
                break
    if problems:
        raise NotOfficial("; ".join(problems[:10]))
    tasks = sorted(t for e in environments for t in e["difficulties"])
    if not tasks:
        raise NotOfficial(f"The dataset has no {split} tasks")
    return {**plan_data, "task_ids": tasks}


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
                    freeze: dict | None = None, split: str = "heldout", scores_path: Path | None = None) -> dict:
    """Verify a local matched batch export (``<batch>/raw/``) end to end and return its verified rows, scores,
    diagnostics, ambiguity and lineage. Raises ``NotOfficial`` listing every problem."""
    if freeze is None:
        freeze = _freeze()
    plan_bytes = plan_path.read_bytes()
    approval = approval_for(plan_bytes, approvals_path)
    problems = []
    if approval["analysis"] != REGISTERED_ANALYSIS:
        problems.append(f"the approval's analysis settings {approval['analysis']} are not the registered ones")
    if approval["tool_call_policy"] != TOOL_CALL_POLICY:
        problems.append("the approval names another tool-call policy")
    if approval["grader_source_sha256"] != grader_identity():
        problems.append("the grader source differs from the approved frozen grader")
    plan_data = resolve_plan(json.loads(plan_bytes), root, freeze, split)
    plan = load_plan(plan_data)
    raw = batch / "raw"
    manifest_bytes = (raw / "manifest.json").read_bytes()
    manifest = json.loads(manifest_bytes)
    expected = matched_manifest(plan, prepare_inputs(plan, root), batch_id=manifest.get("batch_id"), root=root,
                                git_commit=manifest.get("git_commit"), created_at=manifest.get("created_at"))
    if manifest != expected:
        differing = sorted(k for k in set(manifest) | set(expected) if manifest.get(k) != expected.get(k))
        problems.append(f"the manifest differs from the one the approved plan generates: {differing[:8]}")
    if manifest.get("runner_source_sha256") != approval["runner_source_sha256"] or \
            manifest.get("batch_runner_sha256") != approval["batch_runner_sha256"]:
        problems.append("the batch ran with a runner other than the approved one")
    receipt = json.loads((raw / "receipt.json").read_text(encoding="utf-8"))
    for name, digest in (receipt.get("sha256") or {}).items():
        if _sha((raw / name).read_bytes()) != digest:
            problems.append(f"{name} does not match its receipt hash")
    if problems:
        raise NotOfficial("; ".join(problems))

    raw_bytes = (raw / "raw.jsonl").read_bytes()
    rows = [json.loads(line) for line in raw_bytes.splitlines() if line.strip()]
    transcripts = {}
    for line in (raw / "transcripts.jsonl").read_bytes().splitlines():
        if line.strip():
            t = json.loads(line)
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
    line_of = {(json.loads(line)["run_id"], json.loads(line)["attempt_index"]): line
               for line in raw_bytes.splitlines() if line.strip()}
    lineage = {
        "approval": {k: approval[k] for k in APPROVAL_FIELDS},
        "plan_sha256": _sha(plan_bytes), "manifest_sha256": _sha(manifest_bytes),
        "index_sha256": freeze["index_sha256"], "raw_sha256": _sha(raw_bytes),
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
    return {"plan": plan, "manifest": manifest, "scores": scores, "score_bytes": score_bytes,
            "diagnostics": diagnostics, "ambiguity": _ambiguity(rows, transcripts, manifest), "audit": audit,
            "receipt": receipt, "lineage": lineage}


def execute_official(plan_path: Path, root: Path, *, batch_id: str, store_root: Path, git_commit: str,
                     approvals_path: Path = APPROVALS, freeze: dict | None = None, split: str = "heldout",
                     **runner) -> dict:
    """Run (or resume) an approved evaluation plan. The plan file must be approved, the dataset must match the freeze,
    and the runner must be the approved one, before the schedule is persisted or anything is sent."""
    plan_bytes = plan_path.read_bytes()
    approval = approval_for(plan_bytes, approvals_path)
    freeze = freeze or _freeze()
    plan = load_plan(resolve_plan(json.loads(plan_bytes), root, freeze, split))
    from revenuescope.runner.matched import run_matched_batch
    return run_matched_batch(plan, root, batch_id=batch_id, store_root=store_root, git_commit=git_commit,
                             approval=approval, approvals_path=approvals_path, **runner)


def _freeze() -> dict:
    record = json.loads(FREEZE.read_text(encoding="utf-8"))
    return {"index_sha256": record["confidential_index_sha256"], "dataset_hash": record["confidential_dataset_hash"],
            "protocol_sha256": record["protocol_sha256"]}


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
                          f"await their re-attempt and {outcomes['unrecorded']} cells are unrecorded "
                          f"(receipt cell states: {verified['receipt'].get('cell_states')})")
    report["label"] = "v0.2 evaluation results"
    report["official"] = {k: verified["lineage"][k] for k in verified["lineage"] if k != "cells"}
    return report, verified["lineage"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--batch", type=Path, required=True, help="a local matched batch export (contains raw/)")
    parser.add_argument("--root", type=Path, required=True, help="the confidential v0.2 dataset root")
    parser.add_argument("--plan", type=Path, required=True, help="the approved evaluation plan")
    parser.add_argument("--scores", type=Path, help="optional scores to check against the re-executed grader")
    parser.add_argument("--output", type=Path, required=True, help="a new directory for the restricted outputs")
    args = parser.parse_args(argv)
    try:
        report, lineage = official_report(args.batch, args.root, args.plan, scores_path=args.scores)
    except (NotOfficial, ValueError) as exc:
        parser.exit(2, f"Not evaluation results: {exc}\n")
    args.output.mkdir(parents=False, exist_ok=False)
    (args.output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (args.output / "lineage.json").write_text(json.dumps(lineage, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"Official evaluation report and lineage written to {args.output} (restricted; publish only the projection)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
