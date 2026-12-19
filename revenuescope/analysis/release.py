"""Release projections and the confidentiality check for public artifacts (ADR-0007 A9, H4).

Execution evidence is restricted: raw rows, transcripts (they hold prompts, responses and malformed tool-call
evidence), score rows, diagnostics, ledgers, receipts, reconciliation cell lists and lineage sidecars name runs, tasks
and records. None of them is a release artifact. A public artifact is built only by a projection that copies
allowlisted fields, and it is released only after ``check_release`` passes on the exact file:

* the file equals its own projection (nothing outside the allowlist survived);
* no restricted marker (task or world identifiers, record IDs, run IDs, synthetic test markers) occurs in its bytes;
* no string looks like a task, world or record identifier.

Repository-wide string scans remain a second layer, not the release gate.

    python -m revenuescope.analysis.release --report report.json --output public.json [--markers markers.txt]
    python -m revenuescope.analysis.release --check public.json [--markers markers.txt]
"""

import argparse
import json
import re
import sys
from pathlib import Path

PUBLIC_SCHEMA = "revenuescope-public-report-1"
STAGE1_PUBLIC_SCHEMA = "revenuescope-stage1-public-1"
IDENTIFIER = re.compile(r"\b(?:dev|pilot|heldout)_[a-z0-9]+_[0-9]{3}(?:_t[0-9]{2})?\b|\b(?:crm|slack|finance):[A-Za-z0-9_]+")
INTERVAL_KEYS = ("mean", "ci", "worlds", "tasks", "units", "undefined_resamples", "defined_resamples", "resamples",
                 "numerator_total", "denominator_total", "numerator_task_mean", "denominator_task_mean", "status",
                 "bootstrap", "interval_conditional", "interval_note", "estimand", "denominator", "clustering")
COMPARISON_KEYS = ("a", "b", "metric", "mean_difference", "ci", "p_sign_flip_worlds", "p_holm", "worlds", "tasks",
                   "a_better_tasks", "b_better_tasks", "family")
FREEZE = Path(__file__).resolve().parents[2] / "datasets" / "v0.2" / "freeze.json"
REVIEW_STATUS = "AI-authored hand answers; human practitioner review pending (docs/v02/REVIEW.md)"


def _interval(block: object) -> object:
    if not isinstance(block, dict):
        return block if isinstance(block, (int, float, bool)) or block is None else None
    return {k: block[k] for k in INTERVAL_KEYS if k in block}


def _numbers(block: dict, keys) -> dict:
    return {k: block[k] for k in keys if k in block and (block[k] is None or isinstance(block[k], (int, float)))}


def public_report(report: dict) -> dict:
    """The public projection of an inference or official report: aggregates only, with the provenance disclosure and
    the review status that must accompany any headline result (ANALYSIS.md section 5)."""
    cells = {}
    for key, cell in report.get("cells", {}).items():
        out = {m: _interval(cell.get(m)) for m in ("exact_scope", "numerical_correct", "strict_success") if m in cell}
        out.update(_numbers(cell, ("eligible_runs", "excluded_infrastructure_runs")))
        for name in ("by_family", "by_difficulty"):
            if isinstance(cell.get(name), dict):
                out[name] = {str(k): _interval(v) for k, v in cell[name].items()}
        evt = cell.get("exact_versus_total") or {}
        out["exact_versus_total"] = {**_numbers(evt, ("runs",)),
                                     **{k: _interval(evt[k]) for k in ("exact_scope", "total_correct",
                                                                       "right_total_wrong_scope") if k in evt}}
        cc = cell.get("contrast_consistency") or {}
        out["contrast_consistency"] = {**_numbers(cc, ("world_repeats", "contrast_pairs")),
                                       **{k: _interval(cc[k]) for k in ("all_three_exact", "insensitive_pairs") if k in cc}}
        rv = cell.get("repetitions") or {}
        out["repetitions"] = {**_numbers(rv, ("tasks_with_repeats", "tasks_with_disagreeing_repeats",
                                              "mean_within_task_variance", "world_icc")),
                              **{k: _interval(rv[k]) for k in ("disagreeing_repeats_share", "within_task_variance") if k in rv}}
        if isinstance(rv.get("world_icc_detail"), dict):
            out["repetitions"]["world_icc_detail"] = {k: rv["world_icc_detail"][k] for k in
                                                      ("value", "estimator", "worlds", "tasks", "status")}
        if isinstance(cell.get("failure_attribution"), dict):
            out["failure_attribution"] = {str(k): v for k, v in cell["failure_attribution"].items() if isinstance(v, int)}
        shares = cell.get("failure_attribution_shares") or {}
        if shares:
            out["failure_attribution_shares"] = {**_numbers(shares, ("runs", "excluded_infrastructure_runs")),
                                                 "shares": {str(k): _interval(v) for k, v in shares.get("shares", {}).items()}}
        cells[key] = out
    retrieval = {}
    for model, block in (report.get("retrieval_efficiency") or {}).items():
        if not isinstance(block, dict):
            continue
        entry = _numbers(block, ("runs", "excluded_infrastructure_runs"))
        for k in ("mean_retrieval_calls", "mean_invalid_calls", "mean_over_budget_calls", "mean_in_scope_retrieval",
                  "mean_world_fraction", "calls_per_exact_success", "calls_per_strict_success"):
            if k in block:
                entry[k] = _interval(block[k])
        for k in ("evidence_completeness", "task_relevant_completeness"):
            if isinstance(block.get(k), dict):
                b = block[k]
                entry[k] = {**_numbers(b, ("eligible_runs", "assessable_runs", "not_assessable_runs", "complete_runs")),
                            **{x: _interval(b[x]) for x in ("rate", "conservative_rate") if x in b},
                            **{x: b[x] for x in ("definition", "eligibility", "conservative_rule") if isinstance(b.get(x), str)}}
        retrieval[model] = entry
    rec = report.get("reconciliation") or {}
    reconciliation = {**_numbers(rec, ("planned_cells",)), "final": rec.get("final"),
                      "outcomes": {k: v for k, v in (rec.get("outcomes") or {}).items() if isinstance(v, int)},
                      "by_model_condition": {k: {o: n for o, n in v.items() if isinstance(n, int)}
                                             for k, v in (rec.get("by_model_condition") or {}).items()}} if rec else {}
    amb = report.get("ambiguous_tool_calls") or {}
    ambiguity = {**_numbers(amb, ("ambiguous_first_attempts", "ambiguous_reattempts")),
                 "by_model_condition": {k: {o: n for o, n in v.items() if isinstance(n, int)}
                                        for k, v in (amb.get("by_model_condition") or {}).items()}}
    if isinstance(amb.get("sensitivity"), dict):
        sens = amb["sensitivity"]
        ambiguity["sensitivity"] = {
            "cells": {k: {m: _interval(v) for m, v in c.items()} for k, c in sens.get("cells", {}).items()},
            "paired_comparisons": [{k: c[k] for k in COMPARISON_KEYS if k in c} for c in sens.get("paired_comparisons", [])],
            "conclusions_changed": (lambda c: len(c) if isinstance(c, list) else int(c or 0))(
                sens.get("conclusions_changed", []))}
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    official = report.get("official") or report.get("lineage") or {}      # idempotent on its own output
    return {
        "schema": PUBLIC_SCHEMA, "label": report.get("label"), "protocol": report.get("protocol"),
        "resamples": report.get("resamples"), "seed": report.get("seed"),
        "provenance": freeze["provenance"], "review_status": REVIEW_STATUS,
        "lineage": {k: official[k] for k in ("plan_sha256", "manifest_sha256", "scores_sha256", "grader_source_sha256",
                                             "runner_source_sha256") if isinstance(official.get(k), str)},
        "cells": cells,
        "paired_comparisons": [{k: c[k] for k in COMPARISON_KEYS if k in c} for c in report.get("paired_comparisons", [])],
        "retrieval_efficiency": retrieval, "reconciliation": reconciliation, "ambiguous_tool_calls": ambiguity,
    }


def public_stage1(report: dict) -> dict:
    """The public projection of a Stage 1 qualification report: per model, the operability checks and aggregate
    token, cost and status counts only (no error text, credits fields beyond the allowlist, or identifiers)."""
    if report.get("schema") == STAGE1_PUBLIC_SCHEMA:            # idempotent on its own output
        keys = ("model_id", "route", "qualified", "checks", "cell_states", "halted", "totals", "gateway_cost_usd")
        return {**{k: report.get(k) for k in ("schema", "dataset", "split", "limit_usd", "committed_usd")},
                "credits_before": {k: v for k, v in (report.get("credits_before") or {}).items() if k in ("balance", "total_used")},
                "credits_after": {k: v for k, v in (report.get("credits_after") or {}).items() if k in ("balance", "total_used")},
                "models": [{k: m.get(k) for k in keys} for m in report.get("models", [])]}
    models = []
    for m in report.get("models", []):
        cells = m.get("cells") or []
        models.append({
            "model_id": m.get("model_id"), "route": m.get("route"),
            "qualified": (m.get("criteria") or {}).get("qualified"),
            "checks": {k: v for k, v in ((m.get("criteria") or {}).get("checks") or {}).items() if isinstance(v, bool)},
            "cell_states": {k: v for k, v in (m.get("cell_states") or {}).items() if isinstance(v, int)},
            "halted": bool(m.get("halted")),
            "totals": {k: sum(c.get(k) or 0 for c in cells) for k in
                       ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_tokens")},
            "gateway_cost_usd": round(sum(c.get("gateway_cost_usd") or 0 for c in cells), 6),
        })
    return {"schema": STAGE1_PUBLIC_SCHEMA, "dataset": report.get("dataset"), "split": report.get("split"),
            "limit_usd": report.get("limit_usd"),
            "credits_before": {k: v for k, v in (report.get("credits_before") or {}).items() if k in ("balance", "total_used")},
            "credits_after": {k: v for k, v in (report.get("credits_after") or {}).items() if k in ("balance", "total_used")},
            "committed_usd": (report.get("ledger") or {}).get("committed_usd"), "models": models}


def check_release(path: Path, *, markers: tuple[str, ...] = (), kind: str = "report") -> dict:
    """Refuse a release artifact unless it equals its projection and leaks no marker or identifier."""
    data = path.read_bytes()
    artifact = json.loads(data)
    project = public_report if kind == "report" else public_stage1
    problems = []
    expected_schema = PUBLIC_SCHEMA if kind == "report" else STAGE1_PUBLIC_SCHEMA
    if artifact.get("schema") != expected_schema:
        problems.append("not a public projection")
    elif project(artifact) != artifact:
        problems.append("the artifact carries fields outside the public allowlist")
    text = data.decode("utf-8")
    leaked = [m for m in markers if m and m in text]
    if leaked:
        problems.append(f"{len(leaked)} restricted markers occur in the artifact")
    if IDENTIFIER.search(text):
        problems.append("a task, world or record identifier occurs in the artifact")
    if problems:
        raise ValueError("Release refused: " + "; ".join(problems))
    return {"bytes": len(data), "markers_checked": len(markers)}


def restricted_markers(root: Path) -> tuple[str, ...]:
    """Identifiers that must never appear in a public artifact: world and task IDs and visible record IDs of every
    world under a dataset root (read locally; only their count is ever printed)."""
    markers = set()
    for world in sorted((root / "data").glob("*/*")):
        if not (world / "manifest.json").is_file():
            continue
        manifest = json.loads((world / "manifest.json").read_text(encoding="utf-8"))
        markers.add(manifest["environment_id"])
        markers.update(manifest.get("task_ids", []))
        for path in sorted((world / "visible").glob("*.jsonl")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    markers.add(json.loads(line)["record_id"])
    return tuple(sorted(markers))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--stage1", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--check", type=Path)
    parser.add_argument("--markers", type=Path, help="restricted markers, one per line")
    parser.add_argument("--root", type=Path, help="a dataset root whose identifiers are restricted markers")
    args = parser.parse_args(argv)
    markers = tuple(args.markers.read_text(encoding="utf-8").splitlines()) if args.markers else ()
    if args.root:
        markers += restricted_markers(args.root)
    try:
        if args.check:
            kind = "stage1" if json.loads(args.check.read_text())["schema"] == STAGE1_PUBLIC_SCHEMA else "report"
            print(json.dumps(check_release(args.check, markers=markers, kind=kind)))
            return 0
        source = args.report or args.stage1
        projected = public_report(json.loads(source.read_text())) if args.report else public_stage1(json.loads(source.read_text()))
        if args.output.exists():
            raise ValueError("The output exists; projections are never overwritten")
        args.output.write_text(json.dumps(projected, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        check_release(args.output, markers=markers, kind="report" if args.report else "stage1")
    except (ValueError, KeyError) as exc:
        if args.output and args.output.exists() and not args.check:
            args.output.unlink()
        parser.exit(2, f"{exc}\n")
    print(f"Public projection written and checked: {args.output} ({len(markers)} restricted markers checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
