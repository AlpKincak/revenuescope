"""Release projections and the confidentiality check for public artifacts (ADR-0007 A9, A10; H4).

Execution evidence is restricted: raw rows, transcripts, score rows, diagnostics, ledgers, receipts, reconciliation
cell lists and lineage sidecars name runs, tasks and records. None of them is a release artifact.

A public artifact is built only by a projection that is **strictly typed** (A10): numbers and booleans are copied only
when they have the right type; keys are copied only when they match a fixed pattern (model and condition keys,
family labels, difficulty levels, attribution categories, outcome names); strings are never copied from the input —
every string value in a projection is a constant owned by this module (labels, statuses, the provenance disclosure,
the review status) or a validated identifier pattern.

ADR-0007 A11 (invariant I5), fail closed:

* **Official publication is disabled** until the publication milestone. No projection carries the official label or a
  lineage, and ``check_release`` refuses any file that does. (At the milestone, the label will be granted only by a
  release path that re-verifies the source snapshot itself, never by caller-supplied lineage or receipts.)
* **Strict parsing.** Duplicate keys, ``NaN`` and ``Infinity`` are refused before anything is discarded (``strict_loads``).
* **The exact file.** A releasable file must be byte-identical to the canonical serialization of its own projection
  (``public_bytes``), so no escape, duplicate, whitespace or ordering variant of an allowed file passes. Every raw and
  every decoded key and string is still scanned for restricted markers and identifier patterns.

    python -m revenuescope.analysis.release --report report.json --output public.json [--markers markers.txt]
    python -m revenuescope.analysis.release --check public.json [--markers M]
"""

import argparse
import json
import math
import re
import sys
from pathlib import Path

PUBLIC_SCHEMA = "revenuescope-public-report-3"           # A11: no official label, no lineage
STAGE1_PUBLIC_SCHEMA = "revenuescope-stage1-public-3"     # A11: canonical bytes
OFFICIAL_LABEL = "v0.2 evaluation results"
NOT_OFFICIAL_LABEL = "not evaluation results"
REVIEW_STATUS = "AI-authored hand answers; human practitioner review pending (docs/v02/REVIEW.md)"
FREEZE = Path(__file__).resolve().parents[2] / "datasets" / "v0.2" / "freeze.json"
IDENTIFIER = re.compile(r"(?:dev|pilot|heldout)_[a-z0-9]+_[0-9]{3}(?:_t[0-9]{2})?|\b(?:crm|slack|finance):[A-Za-z0-9_]+")
MODEL = r"[A-Za-z0-9][A-Za-z0-9._/-]{0,79}"
CELL_KEY = re.compile(rf"{MODEL}\|[ABC]")
ROUTE_KEY = re.compile(rf"{MODEL}\|[ABC](?:\|[A-Za-z0-9][A-Za-z0-9._-]{{0,39}})?")
MODEL_KEY = re.compile(MODEL)
FAMILY = re.compile(r"F[1-5]|unknown")
DIFFICULTY = re.compile(r"[1-4]|unknown")
CATEGORIES = ("success", "infrastructure_missing", "protocol_or_formatting", "retrieval", "entity_relationship_reasoning",
              "task_dependent_scope", "arithmetic", "indeterminate_or_multiple")
OUTCOMES = ("model_outcome", "infrastructure_after_reattempt", "infrastructure_not_reattempted", "unrecorded")
RETRY_OUTCOMES = ("no re-attempt yet", "re-attempt infrastructure", "re-attempt model outcome, exact",
                  "re-attempt model outcome, not exact")
STATUSES = ("ok", "undefined: no units", "undefined: the denominator is zero",
            "undefined interval: every resample had a zero denominator")
BOOTSTRAP = ("run", "not run: the point estimate is undefined")
ICC_STATUSES = ("ok", "undefined: fewer than two worlds", "undefined: no world has more than one task",
                "undefined: degenerate variance (non-positive denominator, e.g. all task values equal)")
STAGE1_CHECKS = ("preflight", "all_cells_ran", "usage_on_every_request", "a_tool_calls_parsed_and_ended_honestly",
                 "no_malformed_tool_calls", "bc_parseable_envelope", "no_output_truncation", "pinned_provider_only",
                 "replay_identical", "graded_by_frozen_grader", "batch_complete", "billing_reconciled")
CELL_STATES = ("model_outcome", "infrastructure_after_reattempt", "infrastructure_pending_reattempt",
               "interrupted_pending", "uncertain_claimed", "not_started")
DECIMAL = re.compile(r"-?[0-9]{1,9}(?:\.[0-9]{1,8})?")


def _num(x):
    return x if type(x) in (int, float) and math.isfinite(x) else None


def _int(x):
    return x if type(x) is int else None


def _bool(x):
    return x if type(x) is bool else None


def _enum(x, allowed):
    return x if isinstance(x, str) and x in allowed else None


def _keys(block, pattern=None, allowed=None) -> list:
    if not isinstance(block, dict):
        return []
    return [k for k in sorted(block) if isinstance(k, str) and
            ((pattern is not None and pattern.fullmatch(k)) or (allowed is not None and k in allowed))]


def _interval(block):
    if not isinstance(block, dict):
        return None
    ci = block.get("ci")
    out = {"mean": _num(block.get("mean")),
           "ci": [_num(ci[0]), _num(ci[1])] if isinstance(ci, list) and len(ci) == 2 and None not in
           (_num(ci[0]), _num(ci[1])) else None}
    for k in ("worlds", "tasks", "units", "undefined_resamples", "defined_resamples", "resamples"):
        if k in block:
            out[k] = _int(block[k])
    for k in ("numerator_total", "denominator_total", "numerator_task_mean", "denominator_task_mean"):
        if k in block:
            out[k] = _num(block[k])
    if "status" in block:
        out["status"] = _enum(block["status"], STATUSES)
    if "bootstrap" in block:
        out["bootstrap"] = _enum(block["bootstrap"], BOOTSTRAP)
    if "interval_conditional" in block:
        out["interval_conditional"] = _bool(block["interval_conditional"])
    return out


def _counts(block, allowed) -> dict:
    return {k: _int(block[k]) for k in _keys(block, allowed=allowed) if _int(block[k]) is not None}


def _comparison(c) -> dict | None:
    if not isinstance(c, dict):
        return None
    pair = []
    for side in ("a", "b"):
        v = c.get(side)
        if not (isinstance(v, list) and len(v) == 2 and isinstance(v[0], str) and MODEL_KEY.fullmatch(v[0])
                and v[1] in ("A", "B", "C")):
            return None
        pair.append(list(v))
    family = c.get("family")
    if not (isinstance(family, str) and (re.fullmatch(rf"conditions within {MODEL}", family)
                                         or re.fullmatch(r"models within [ABC]", family))):
        return None
    return {"a": pair[0], "b": pair[1], "metric": _enum(c.get("metric"), ("exact_scope",)), "family": family,
            "mean_difference": _num(c.get("mean_difference")), "ci": _interval({"ci": c.get("ci")})["ci"],
            "p_sign_flip_worlds": _num(c.get("p_sign_flip_worlds")), "p_holm": _num(c.get("p_holm")),
            "worlds": _int(c.get("worlds")), "tasks": _int(c.get("tasks")),
            "a_better_tasks": _int(c.get("a_better_tasks")), "b_better_tasks": _int(c.get("b_better_tasks"))}


def public_report(report: dict) -> dict:
    """The strictly typed public projection of a report. Its label is always "not evaluation results": official
    publication is disabled until the publication milestone (A11, I5)."""
    cells = {}
    for key in _keys(report.get("cells"), CELL_KEY):
        cell = report["cells"][key]
        if not isinstance(cell, dict):
            continue
        out = {m: _interval(cell.get(m)) for m in ("exact_scope", "numerical_correct", "strict_success")}
        out["eligible_runs"] = _int(cell.get("eligible_runs"))
        out["excluded_infrastructure_runs"] = _int(cell.get("excluded_infrastructure_runs"))
        out["by_family"] = {k: _interval(cell["by_family"][k]) for k in _keys(cell.get("by_family"), FAMILY)}
        out["by_difficulty"] = {k: _interval(cell["by_difficulty"][k]) for k in _keys(cell.get("by_difficulty"), DIFFICULTY)}
        evt = cell.get("exact_versus_total") if isinstance(cell.get("exact_versus_total"), dict) else {}
        out["exact_versus_total"] = {"runs": _int(evt.get("runs")),
                                     **{k: _interval(evt.get(k)) for k in ("exact_scope", "total_correct",
                                                                           "right_total_wrong_scope")}}
        cc = cell.get("contrast_consistency") if isinstance(cell.get("contrast_consistency"), dict) else {}
        out["contrast_consistency"] = {"world_repeats": _int(cc.get("world_repeats")),
                                       "contrast_pairs": _int(cc.get("contrast_pairs")),
                                       "all_three_exact": _interval(cc.get("all_three_exact")),
                                       "insensitive_pairs": _interval(cc.get("insensitive_pairs"))}
        rv = cell.get("repetitions") if isinstance(cell.get("repetitions"), dict) else {}
        icc = rv.get("world_icc_detail") if isinstance(rv.get("world_icc_detail"), dict) else {}
        out["repetitions"] = {"tasks_with_repeats": _int(rv.get("tasks_with_repeats")),
                              "tasks_with_disagreeing_repeats": _int(rv.get("tasks_with_disagreeing_repeats")),
                              "mean_within_task_variance": _num(rv.get("mean_within_task_variance")),
                              "world_icc": _num(rv.get("world_icc")),
                              "world_icc_status": _enum(icc.get("status") or rv.get("world_icc_status"), ICC_STATUSES),
                              "disagreeing_repeats_share": _interval(rv.get("disagreeing_repeats_share")),
                              "within_task_variance": _interval(rv.get("within_task_variance"))}
        out["failure_attribution"] = _counts(cell.get("failure_attribution"), CATEGORIES)
        shares = cell.get("failure_attribution_shares") if isinstance(cell.get("failure_attribution_shares"), dict) else {}
        out["failure_attribution_shares"] = {
            "runs": _int(shares.get("runs")), "excluded_infrastructure_runs": _int(shares.get("excluded_infrastructure_runs")),
            "shares": {k: _interval(shares["shares"][k]) for k in _keys(shares.get("shares"), allowed=CATEGORIES)}}
        cells[key] = out
    retrieval = {}
    blocks = report.get("retrieval_efficiency")
    for model in _keys(blocks, MODEL_KEY):
        block = blocks[model]
        if not isinstance(block, dict) or "runs" not in block:
            continue
        entry = {"runs": _int(block.get("runs")), "excluded_infrastructure_runs": _int(block.get("excluded_infrastructure_runs"))}
        for k in ("mean_retrieval_calls", "mean_invalid_calls", "mean_over_budget_calls", "mean_in_scope_retrieval",
                  "mean_world_fraction", "calls_per_exact_success", "calls_per_strict_success"):
            entry[k] = _interval(block.get(k))
        for k, counts in (("evidence_completeness", ("eligible_runs", "assessable_runs", "not_assessable_runs",
                                                     "complete_runs")),
                          ("task_relevant_completeness", ("eligible_runs", "complete_runs"))):
            b = block.get(k) if isinstance(block.get(k), dict) else {}
            entry[k] = {**{c: _int(b.get(c)) for c in counts},
                        **{x: _interval(b.get(x)) for x in ("rate", "conservative_rate") if x in b}}
        retrieval[model] = entry
    rec = report.get("reconciliation") if isinstance(report.get("reconciliation"), dict) else {}
    reconciliation = {"planned_cells": _int(rec.get("planned_cells")), "final": _bool(rec.get("final")),
                      "outcomes": _counts(rec.get("outcomes"), OUTCOMES),
                      "by_model_condition": {k: _counts(rec["by_model_condition"][k], OUTCOMES + ("planned",))
                                             for k in _keys(rec.get("by_model_condition"), CELL_KEY)}}
    amb = report.get("ambiguous_tool_calls") if isinstance(report.get("ambiguous_tool_calls"), dict) else {}
    ambiguity = {"ambiguous_first_attempts": _int(amb.get("ambiguous_first_attempts")),
                 "ambiguous_reattempts": _int(amb.get("ambiguous_reattempts")),
                 "by_model_condition": {k: _counts(amb["by_model_condition"][k], RETRY_OUTCOMES)
                                        for k in _keys(amb.get("by_model_condition"), ROUTE_KEY)}}
    sens = amb.get("sensitivity") if isinstance(amb.get("sensitivity"), dict) else None
    if sens is not None:
        changed = sens.get("conclusions_changed")
        ambiguity["sensitivity"] = {
            "cells": {k: {m: _interval(sens["cells"][k].get(m)) for m in ("exact_scope", "numerical_correct",
                                                                          "strict_success")}
                      for k in _keys(sens.get("cells"), CELL_KEY) if isinstance(sens["cells"][k], dict)},
            "paired_comparisons": [c for c in map(_comparison, sens.get("paired_comparisons") or []) if c],
            "conclusions_changed": len(changed) if isinstance(changed, list) else _int(changed)}
    freeze = json.loads(FREEZE.read_text(encoding="utf-8"))
    return {
        "schema": PUBLIC_SCHEMA,
        "label": NOT_OFFICIAL_LABEL,
        "resamples": _int(report.get("resamples")), "seed": _int(report.get("seed")),
        "provenance": freeze["provenance"], "review_status": REVIEW_STATUS,
        "cells": cells, "paired_comparisons": [c for c in map(_comparison, report.get("paired_comparisons") or []) if c],
        "retrieval_efficiency": retrieval, "reconciliation": reconciliation, "ambiguous_tool_calls": ambiguity,
    }


def _decimal(x):
    if type(x) in (int, float) and math.isfinite(x):
        return x
    return x if isinstance(x, str) and DECIMAL.fullmatch(x) else None


def public_stage1(report: dict) -> dict:
    """The strictly typed public projection of a Stage 1 qualification report."""
    models = []
    for m in report.get("models") or []:
        if not isinstance(m, dict) or not (isinstance(m.get("model_id"), str) and MODEL_KEY.fullmatch(m["model_id"])):
            continue
        criteria = m.get("criteria") if isinstance(m.get("criteria"), dict) else {}
        checks = criteria.get("checks") if isinstance(criteria.get("checks"), dict) else m.get("checks") or {}
        cells = m.get("cells") if isinstance(m.get("cells"), list) else []
        totals = m.get("totals") if isinstance(m.get("totals"), dict) else {
            k: sum(_int(c.get(k)) or 0 for c in cells if isinstance(c, dict))
            for k in ("input_tokens", "output_tokens", "cached_input_tokens", "reasoning_tokens")}
        cost = m.get("gateway_cost_usd") if "gateway_cost_usd" in m else round(
            sum(_num(c.get("gateway_cost_usd")) or 0 for c in cells if isinstance(c, dict)), 6)
        route = m.get("route")
        models.append({
            "model_id": m["model_id"],
            "route": route if isinstance(route, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,39}", route) else None,
            "qualified": _bool(criteria.get("qualified") if criteria else m.get("qualified")),
            "checks": {k: checks[k] for k in _keys(checks, allowed=STAGE1_CHECKS) if type(checks[k]) is bool},
            "cell_states": _counts(m.get("cell_states"), CELL_STATES),
            "halted": bool(m.get("halted")),
            "totals": {k: _int(totals.get(k)) for k in ("input_tokens", "output_tokens", "cached_input_tokens",
                                                       "reasoning_tokens")},
            "gateway_cost_usd": _num(cost),
        })
    ledger = report.get("ledger") if isinstance(report.get("ledger"), dict) else {}
    credit = {side: {k: _decimal((report.get(side) or {}).get(k)) for k in ("balance", "total_used")
                     if isinstance(report.get(side), dict) and _decimal(report[side].get(k)) is not None}
              for side in ("credits_before", "credits_after")}
    return {"schema": STAGE1_PUBLIC_SCHEMA, "dataset": _enum(report.get("dataset"), ("v0.2",)),
            "split": _enum(report.get("split"), ("dev",)), "limit_usd": _num(report.get("limit_usd")),
            "committed_usd": _num(report.get("committed_usd", ledger.get("committed_usd"))), **credit, "models": models}


def _decoded_strings(value, out: list) -> list:
    if isinstance(value, dict):
        for k, v in value.items():
            out.append(k)
            _decoded_strings(v, out)
    elif isinstance(value, list):
        for v in value:
            _decoded_strings(v, out)
    elif isinstance(value, str):
        out.append(value)
    return out


def _no_duplicates(pairs: list) -> dict:
    keys = [k for k, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"duplicate JSON key {sorted(k for k in set(keys) if keys.count(k) > 1)[:3]!r}")
    return dict(pairs)


def _no_constant(name: str):
    raise ValueError(f"non-standard JSON constant {name}")


def strict_loads(data: bytes | str):
    """Parse JSON refusing duplicate keys (which a parser would otherwise silently discard), ``NaN`` and ``Infinity``
    (A11, I5). Used for every release artifact and every artifact official verification reads."""
    return json.loads(data, object_pairs_hook=_no_duplicates, parse_constant=_no_constant)


def public_bytes(projection: dict) -> bytes:
    """The one canonical serialization of a public artifact (A11, I5)."""
    return (json.dumps(projection, indent=2, sort_keys=True, ensure_ascii=True, allow_nan=False) + "\n").encode("ascii")


def check_release(path: Path, *, markers: tuple[str, ...] = (), kind: str = "report") -> dict:
    """Refuse a release artifact unless it parses strictly, is byte-identical to the canonical serialization of its own
    projection, carries no official label or lineage (publication is disabled), and contains no restricted marker or
    identifier in its raw text or in any decoded key or string (A11, I5)."""
    data = Path(path).read_bytes()
    try:
        artifact = strict_loads(data)
    except ValueError as exc:
        raise ValueError(f"Release refused: the file is not strict JSON ({exc})") from None
    problems = []
    if not isinstance(artifact, dict):
        raise ValueError("Release refused: not a public projection")
    expected_schema, project = (PUBLIC_SCHEMA, public_report) if kind == "report" else (STAGE1_PUBLIC_SCHEMA, public_stage1)
    if artifact.get("schema") != expected_schema:
        problems.append("not a public projection")
    else:
        projected = project(artifact)
        if projected != artifact:
            problems.append("the artifact carries fields or values outside the strict public projection")
        elif public_bytes(projected) != data:
            problems.append("the file is not the canonical serialization of its projection")
    if artifact.get("label") == OFFICIAL_LABEL or "lineage" in artifact:
        problems.append("official publication is disabled until the publication milestone (ADR-0007 A11)")
    strings = _decoded_strings(artifact, [])
    text = data.decode("utf-8", errors="replace")
    if any(m and (m in text or any(m in s for s in strings)) for m in markers):
        problems.append("restricted markers occur in the artifact")
    if IDENTIFIER.search(text) or any(IDENTIFIER.search(s) for s in strings):
        problems.append("a task, world or record identifier occurs in the artifact")
    if problems:
        raise ValueError("Release refused: " + "; ".join(problems))
    return {"bytes": len(data), "markers_checked": len(markers), "strings_checked": len(strings)}


def restricted_markers(root: Path) -> tuple[str, ...]:
    """World and task IDs and visible record IDs of every world under a dataset root (only their count is printed)."""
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
            kind = "stage1" if b'"' + STAGE1_PUBLIC_SCHEMA.encode() + b'"' in args.check.read_bytes() else "report"
            print(json.dumps(check_release(args.check, markers=markers, kind=kind)))
            return 0
        source = strict_loads((args.report or args.stage1).read_bytes())
        projected = public_report(source) if args.report else public_stage1(source)
        if args.output.exists():
            raise ValueError("The output exists; projections are never overwritten")
        args.output.write_bytes(public_bytes(projected))
        check_release(args.output, markers=markers, kind="report" if args.report else "stage1")
    except (ValueError, KeyError) as exc:
        if args.output and args.output.exists() and not args.check:
            args.output.unlink()
        parser.exit(2, f"{exc}\n")
    print(f"Public projection written and checked: {args.output} ({len(markers)} restricted markers checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
