"""Observable failure attribution and task-relevant retrieval metrics (ADR-0006, D11).

Inputs are a batch's grader-input rows, the frozen grader's score rows for them, and the private world files. Output is
one diagnostic row per run. Scores are never changed; these are reported beside them.

Categories are assigned from observable evidence only: run status, the grader's score fields, the tool trace and the
private ID map. They describe what was observed (for example "an answer record was never retrieved"), never what a
model intended. When several patterns apply, or the evidence cannot separate them, the category is
``indeterminate_or_multiple`` with the observed components listed.

==============================  ================================================================================
category                        assigned when
==============================  ================================================================================
success                         exact scope, correct total, strict success
infrastructure_missing          provider_error or harness_error (excluded from model results)
protocol_or_formatting          no accepted submission (invalid_output, budget_exhausted, timeout), a schema-invalid
                                submission, nonexistent IDs, or (subtype evidence_citation) correct scope and total
                                with citations that fail the strict evidence rule
retrieval                       A only: scope wrong, every missing answer record had no alias retrieved, no extra
                                records, and no false relationship or distractor inclusion
entity_relationship_reasoning   scope wrong, the relevant records were available, and the submission asserts a false
                                relationship or includes a look-alike distractor
task_dependent_scope            scope wrong, relevant records available, required relationships reported correctly
                                and no false relationship asserted
arithmetic                      exact scope, wrong total (subtype duplicate_alias when duplicate IDs are present)
indeterminate_or_multiple       several of the above patterns, or relationships not (fully) reported so that
                                reasoning and scope application cannot be told apart
==============================  ================================================================================

    python -m revenuescope.diagnostics.attribution --runs grader-input.jsonl --scores scores.jsonl --root . \\
        --output diagnostics.jsonl
"""

import argparse
import json
from collections import Counter
from pathlib import Path

from .worlds import LOCAL_ID, World

CATEGORIES = ("success", "infrastructure_missing", "protocol_or_formatting", "retrieval",
              "entity_relationship_reasoning", "task_dependent_scope", "arithmetic", "indeterminate_or_multiple")
INFRASTRUCTURE = ("provider_error", "harness_error")
_NOT_RETRIEVAL = ("submit_answer",)
_NOT_EXECUTED = ("tool_budget_exhausted", "already_submitted")
_INVALID = ("unknown_tool", "invalid_tool_arguments")   # charged against the budget, never executed (ADR-0006)


def environment_path(root: Path, environment_id: str) -> Path:
    if environment_id == "dev_atlas_001":
        return Path(root) / "fixtures" / "atlas"
    return Path(root) / "data" / environment_id.split("_", 1)[0] / environment_id


def retrieval_metrics(row: dict, world: World) -> dict:
    """Condition A retrieval behaviour from the trace. Whole-world retrieval is valid and simply measured.

    ``retrieval_calls`` counts the calls charged against the retrieval budget, exactly as the runtime does (ADR-0006):
    executed searches and lookups plus unknown-tool and malformed calls. ``invalid_calls`` is the part of it that
    was charged but not executed; ``over_budget_calls`` were neither charged nor executed (ADR-0007 A8)."""
    task_id = row["task_id"]
    classes = world.classify(task_id)
    answer = world.keys[task_id]["included_canonical_ids"]
    retrieved, known_ids, unreferenced, calls, invalid, first_complete = set(), set(), 0, 0, 0, None
    relevant = world.relevant_evidence_sets(task_id)
    for entry in row["tool_trace"]:
        if entry["tool_name"] in _NOT_RETRIEVAL or entry["error"] in _NOT_EXECUTED:
            continue
        calls += 1
        invalid += entry["error"] in _INVALID
        if entry["error"] is not None:
            continue
        if entry["tool_name"] == "get_record" and entry["result_record_ids"][0] not in known_ids:
            unreferenced += 1
        for record_id in entry["result_record_ids"]:
            retrieved.add(record_id)
            known_ids.add(record_id)
            known_ids |= set(LOCAL_ID.findall(json.dumps(world.records[record_id])))
        if first_complete is None and any(s <= retrieved for s in relevant):
            first_complete = entry["index"]
    unrelated = sorted(r for r in retrieved if classes[r] == "unrelated")
    return {
        "retrieval_calls": calls,
        "invalid_calls": invalid,
        "records_retrieved": len(retrieved),
        "world_fraction_retrieved": len(retrieved) / len(world.records),
        "in_scope_retrieval": (sum(bool(world.aliases(m) & retrieved) for m in answer) / len(answer)) if answer else 1.0,
        "task_relevant_coverage": max((len(s & retrieved) / len(s) if s else 1.0) for s in relevant),
        "task_relevant_complete_at_call": first_complete,
        "unrelated_retrieved": unrelated,
        "unrelated_share_of_retrieved": len(unrelated) / len(retrieved) if retrieved else 0.0,
        "unreferenced_fetches": unreferenced,
        "over_budget_calls": sum(1 for e in row["tool_trace"] if e["error"] == "tool_budget_exhausted"),
    }


def attribute(row: dict, score: dict, world: World) -> dict:
    """One diagnostic row for one run (any condition)."""
    task_id = row["task_id"]
    out = {key: row[key] for key in ("run_id", "attempt_index", "batch_id", "condition", "task_id", "model_id", "status")}
    out["retrieval"] = retrieval_metrics(row, world) if row["condition"] == "A" else None
    retrieved = set(score.get("retrieved_source_ids") or []) if row["condition"] == "A" else None
    unrelated = world.unrelated_records(task_id)

    def available(canonical_id: str) -> bool:
        return retrieved is None or bool(world.aliases(canonical_id) & retrieved)

    missing = score.get("missing_ids") or []
    extra = score.get("extra_ids") or []
    out["missing"] = [{"id": m, "retrieved": available(m)} for m in missing]
    out["extra"] = [{"id": x, "retrieved": available(x), "unrelated_distractor": x in unrelated} for x in extra]
    reasons, components, subtype = [], [], None

    if row["status"] in INFRASTRUCTURE:
        category = "infrastructure_missing"
        reasons.append(f"run status {row['status']}")
    elif row["status"] != "completed":
        category, subtype = "protocol_or_formatting", row["status"]
        reasons.append(f"no accepted submission ({row['status']}): {row.get('error')}")
    elif not score.get("schema_valid") or score.get("invalid_ids"):
        category, subtype = "protocol_or_formatting", "invalid_ids" if score.get("invalid_ids") else "schema"
        reasons.append(f"invalid IDs {score.get('invalid_ids')}" if score.get("invalid_ids") else "schema-invalid submission")
    elif score.get("exact_scope"):
        if not score.get("numerical_correct"):
            category = "arithmetic"
            subtype = "duplicate_alias" if score.get("duplicate_ids") else "total"
            reasons.append("correct record set, wrong total")
        elif not score.get("strict_success"):
            category, subtype = "protocol_or_formatting", "evidence_citation"
            reasons.append("correct records and total; citations fail the strict evidence rule")
        else:
            category = "success"
    else:
        unretrieved = [m for m in missing if not available(m)]
        distractors = [x for x in extra if x in unrelated]
        false_rate = score.get("false_relationship_rate") or 0
        recall = score.get("required_relationship_recall")
        reported = (score.get("distinct_assertion_count") or 0) > 0
        retrieval_signal = bool(unretrieved)
        entity_signal = false_rate > 0 or bool(distractors)
        pure_retrieval = retrieval_signal and len(unretrieved) == len(missing) and not extra
        if unretrieved:
            reasons.append(f"answer records never retrieved: {unretrieved}")
        if distractors:
            reasons.append(f"look-alike distractors included: {distractors}")
        if false_rate > 0:
            reasons.append(f"false relationship rate {false_rate:.2f}")
        if pure_retrieval and not entity_signal:
            category = "retrieval"
        elif retrieval_signal:
            category = "indeterminate_or_multiple"
            components = ["retrieval"] + (["entity_relationship_reasoning"] if entity_signal else []) + (
                [] if pure_retrieval else ["selection_among_retrieved_records"])
        elif entity_signal:
            category = "entity_relationship_reasoning"
        elif not reported:
            category = "indeterminate_or_multiple"
            reasons.append("no relationships reported, so reasoning and scope application cannot be separated")
        elif recall == 1 and false_rate == 0:
            category = "task_dependent_scope"
            reasons.append("required relationships reported correctly, but the record set is wrong")
        else:
            category = "indeterminate_or_multiple"
            reasons.append("some required relationships unreported, none false; the cause cannot be separated")
        if score.get("numerical_correct"):
            reasons.append("correct total with the wrong records")
    out.update(category=category, subtype=subtype, components=components, observations=reasons)
    return out


def attribute_batch(runs: Path, scores: Path, root: Path) -> list[dict]:
    rows = {(r["run_id"], r["attempt_index"]): r for r in map(json.loads, runs.read_text(encoding="utf-8").splitlines())}
    worlds: dict[str, World] = {}
    out = []
    for score in map(json.loads, scores.read_text(encoding="utf-8").splitlines()):
        row = rows[score["run_id"], score["attempt_index"]]
        env = row["environment_id"]
        if env not in worlds:
            worlds[env] = World.load(environment_path(root, env))
        out.append(attribute(row, score, worlds[env]))
    return out


def summary(diagnostics: list[dict]) -> dict:
    by = Counter((d["condition"], d["category"]) for d in diagnostics)
    return {condition: {category: by[condition, category] for category in CATEGORIES if by[condition, category]}
            for condition in sorted({d["condition"] for d in diagnostics})}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", type=Path, required=True)
    parser.add_argument("--scores", type=Path, required=True)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    diagnostics = attribute_batch(args.runs, args.scores, args.root)
    args.output.write_text("".join(json.dumps(d, sort_keys=True) + "\n" for d in diagnostics), encoding="utf-8")
    print(json.dumps(summary(diagnostics), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
