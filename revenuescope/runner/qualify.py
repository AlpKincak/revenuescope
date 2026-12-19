"""Phase 4, Stage 1: live public-data qualification of pinned models through the Vercel AI Gateway (ADR-0007 A7).

Runs only on the **public** development split of the repository's own ``datasets/v0.2`` and refuses any other root or
split, so no confidential world can reach a provider through this command. For each profile in the plan, cheapest
first:

1. a one-line preflight request (no benchmark content) checks the key, the pinned provider, the gateway options
   (zero data retention, no prompt training), usage reporting and the generation ID;
2. the model's cells (one task, conditions A, B and C) run locally through the matched executor in a seeded order;
   every request passes the shared spending ledger (``spend.py``), which refuses any request whose worst-case cost
   would exceed the approved limit or the model's share. A refusal halts that model's batch; nothing is retried;
3. the batch is exported, every Condition A trace is replayed, and the frozen grader scores the rows (scores are kept
   for the pipeline check only: qualification never depends on accuracy);
4. billing is reconciled from the gateway: the credit balance before and after, and each generation's cost and
   serving provider.

The API key is read from a file only its owner can read (default ``~/.config/revenuescope/ai-gateway-key``) and is
never printed or written. Without ``--execute`` the command validates the plan, the profiles and the budget offline.
"""

import argparse
import json
import re
import os
import stat
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .inference import VERCEL_GATEWAY_URL, InferenceProfile
from .inputs import load_visible_records
from .attempt_store import write_immutable
from .authority import APPROVALS, NotAuthorized, authorize
from .execute import execute, prepare
from .matched import export_batch, load_plan, snapshot_destination
from .matched_grader_input import prepare_matched_grader_input
from .replay import replay_trace
from .spend import GuardedTransport, LedgerHalted, Prices, SpendLedger, SpendLimitReached, worst_case_usd
from .tool_client import MALFORMED_TOOL_CALL, ChatCompletionsClient, http_transport

ROOT = Path(__file__).resolve().parents[2]
PUBLIC_ROOT = ROOT / "datasets" / "v0.2"
DEFAULT_KEY = Path.home() / ".config" / "revenuescope" / "ai-gateway-key"
REPORT_SCHEMA = "revenuescope-stage1-report-1"
PREFLIGHT_PROMPT = "Reply with the single word OK."
INFRASTRUCTURE = ("provider_error", "harness_error")


def read_key(path: Path) -> str:
    info = path.stat()
    if stat.S_IMODE(info.st_mode) & 0o077 or info.st_uid != os.getuid():
        raise PermissionError(f"{path} must belong to you and be readable by you only (chmod 600)")
    key = path.read_text(encoding="utf-8").strip()
    if not key or any(c.isspace() for c in key):
        raise ValueError(f"{path} must hold exactly one API key")
    return key


def gateway_get(key: str, path: str, *, timeout: int = 30) -> dict:
    request = Request(VERCEL_GATEWAY_URL + path, headers={"Authorization": "Bearer " + key})
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.loads(response.read(1_000_000))
    except HTTPError as exc:
        exc.close()
        return {"error": f"HTTP {exc.code}"}
    except (URLError, TimeoutError, ValueError) as exc:
        return {"error": type(exc).__name__}


def require_public(plan_data: dict, root: Path) -> None:
    if Path(root).resolve() != PUBLIC_ROOT.resolve():
        raise ValueError(f"Stage 1 runs only on the public dataset at {PUBLIC_ROOT.relative_to(ROOT)}")
    if plan_data.get("dataset") != "v0.2" or plan_data.get("split") != "dev":
        raise ValueError("Stage 1 runs only on the public v0.2 development split")
    for profile in plan_data["profiles"]:
        p = InferenceProfile.from_dict(profile)
        if p.provider != "vercel-gateway" or p.pricing is None:
            raise ValueError(f"{p.profile_id}: Stage 1 needs a pinned Vercel AI Gateway route and its prices")


def model_plans(plan_data: dict) -> list[dict]:
    """One single-model plan per profile, cheapest output price first (a smaller loss if a guard trips)."""
    profiles = sorted(plan_data["profiles"], key=lambda p: (p["pricing"]["output"], p["pricing"]["input"]))
    return [{**plan_data, "profiles": [p]} for p in profiles]


def worst_cases(plan_data: dict) -> dict:
    """Largest single reservations for each model: the preflight and a request at the context window."""
    out = {}
    for profile in plan_data["profiles"]:
        p = InferenceProfile.from_dict(profile)
        prices = Prices.from_profile(p)
        preflight = worst_case_usd({"messages": [{"role": "user", "content": PREFLIGHT_PROMPT}],
                                    "max_completion_tokens": p.max_output_tokens}, prices)
        out[p.model_id] = {"preflight_usd": round(preflight, 4),
                           "output_limit_usd": round(p.max_output_tokens * prices.output / 1e6, 4)}
    return out


def preflight(profile: InferenceProfile, transport) -> dict:
    client = ChatCompletionsClient(profile, transport=transport)
    try:
        turn = client.complete([{"role": "user", "content": PREFLIGHT_PROMPT}], None)
    except SpendLimitReached as exc:
        return {"ok": False, "error": str(exc), "spend_limit": True}
    except Exception as exc:  # the error text never contains the key
        return {"ok": False, "error": f"{type(exc).__name__}: {exc}"[:300]}
    usage = turn.input_tokens is not None and turn.output_tokens is not None
    route_ok = turn.served_by in (None, profile.gateway_route)
    return {"ok": usage and route_ok and turn.finish_reason in ("stop", "length"), "served_by": turn.served_by,
            "route_matches": turn.served_by == profile.gateway_route if turn.served_by else None,
            "usage_reported": usage, "finish_reason": turn.finish_reason, "input_tokens": turn.input_tokens,
            "output_tokens": turn.output_tokens, "reasoning_tokens": turn.reasoning_tokens,
            "response_id": turn.response_id}


def lookup_generations(key: str, ids: list[str], *, get=gateway_get, attempts: int = 8, wait: float = 3.0) -> dict:
    found = {}
    pending = [i for i in ids if i]
    for attempt in range(attempts):
        for gid in list(pending):
            data = get(key, f"/generation?id={gid}").get("data")
            if isinstance(data, dict):
                found[gid] = {k: data.get(k) for k in (
                    "total_cost", "market_cost", "surcharge_cost", "provider_name", "model", "is_byok",
                    "tokens_prompt", "tokens_completion", "native_tokens_cached", "native_tokens_cache_creation",
                    "native_tokens_reasoning", "finish_reason")}
                pending.remove(gid)
        if not pending or attempt == attempts - 1:
            break
        time.sleep(wait)
    return {"found": found, "missing": pending}


def _sum(values):
    values = [v for v in values if v is not None]
    return sum(values) if values else None


def summarize_cell(row: dict, transcript: dict, generations: dict) -> dict:
    turns = transcript.get("turns", [])
    gens = [generations.get(t.get("response_id")) for t in turns]
    return {
        "condition": row["condition"], "attempt_index": row["attempt_index"], "status": row["status"],
        "error": row.get("error"), "turns": len(turns),
        "tool_calls": len(row.get("tool_trace") or []),
        "retrieval_calls": (transcript.get("accounting") or {}).get("retrieval_calls_counted"),
        "finish_reasons": dict(Counter(str(t.get("finish_reason")) for t in turns)),
        "usage_reported_every_turn": bool(turns) and all(
            t.get("input_tokens") is not None and t.get("output_tokens") is not None for t in turns),
        "input_tokens": _sum(t.get("input_tokens") for t in turns),
        "largest_request_input_tokens": max((t["input_tokens"] for t in turns if t.get("input_tokens")), default=None),
        "output_tokens": _sum(t.get("output_tokens") for t in turns),
        "cached_input_tokens": _sum(t.get("cached_input_tokens") for t in turns),
        "reasoning_tokens": _sum(t.get("reasoning_tokens") for t in turns),
        "served_by": sorted({str(t.get("served_by")) for t in turns}),
        "gateway_providers": sorted({str(g.get("provider_name")) for g in gens if g}),
        "gateway_cost_usd": _sum(g.get("total_cost") for g in gens if g),
        "gateway_cache_write_tokens": _sum(g.get("native_tokens_cache_creation") for g in gens if g),
        "generations_found": sum(1 for g in gens if g), "elapsed_ms": (row.get("usage") or {}).get("elapsed_ms"),
    }


def criteria(profile: InferenceProfile, pre: dict, cells: list[dict], replay_problems: list[str], graded: bool,
             all_attempts: list[dict] | None = None) -> dict:
    """Operability checks on the terminal cells. ``all_attempts`` (default: the terminal cells) also covers attempts
    that a re-attempt replaced, so a malformed tool call is never hidden by a later success."""
    all_attempts = cells if all_attempts is None else all_attempts
    by = {c["condition"]: c for c in cells}
    a, b, c = by.get("A"), by.get("B"), by.get("C")
    served = {s for cell in cells for s in cell["served_by"] + cell["gateway_providers"]} - {"None"}
    checks = {
        "preflight": pre.get("ok", False),
        "all_cells_ran": len(by) == 3 and all(x["status"] not in INFRASTRUCTURE for x in cells),
        "usage_on_every_request": all(x["usage_reported_every_turn"] for x in cells),
        "a_tool_calls_parsed_and_ended_honestly": bool(a) and a["status"] in (
            "completed", "budget_exhausted", "invalid_output", "timeout") and a["tool_calls"] > 0,
        # A8.7 P5: any malformed tool call, on any attempt, sends the route for investigation before evaluation
        "no_malformed_tool_calls": not any(str(x.get("error")).startswith(MALFORMED_TOOL_CALL) for x in all_attempts),
        "bc_parseable_envelope": all(x and x["status"] == "completed" for x in (b, c)),
        "no_output_truncation": not any("output token limit" in str(x.get("error")) for x in cells),
        "pinned_provider_only": served <= {profile.gateway_route} and bool(served),
        "replay_identical": not replay_problems,
        "graded_by_frozen_grader": graded,
    }
    return {"checks": checks, "qualified": all(checks.values())}


def reconcile_billing(ledger: SpendLedger, key: str, response_ids, *, get=gateway_get, wait: float = 3.0) -> dict:
    """A10: book the gateway's reported charges for these responses into the ledger before any further paid activity
    or qualification. A charge above what was settled halts the ledger; a charge that cannot be looked up leaves
    billing unverified."""
    gens = lookup_generations(key, sorted({i for i in response_ids if i}), get=get, wait=wait)
    known = {gid: g.get("total_cost") for gid, g in gens["found"].items() if type(g.get("total_cost")) in (int, float)}
    discrepancies = ledger.reconcile_charges(known, source="gateway generation records")
    return {"found": gens["found"], "missing": gens["missing"], "discrepancies": discrepancies}


def run(plan_path: Path, root: Path, out: Path, *, ledger: SpendLedger, key: str, transport_factory=None,
        get=gateway_get, git_commit: str, lookup_wait: float = 3.0, approvals_path: Path = APPROVALS,
        freeze: dict | None = None) -> dict:
    """Stage 1 on the authoritative path (A10): each model's batch is authorized from the approved plan bytes and its
    schedule persisted before the preflight; known gateway charges are reconciled before each batch and before
    qualification."""
    plan_data = json.loads(plan_path.read_text(encoding="utf-8"))
    require_public(plan_data, root)
    out.mkdir(parents=True, exist_ok=True)
    report = {"schema": REPORT_SCHEMA, "plan_sha256": _sha_file(plan_path), "git_commit": git_commit,
              "dataset": "v0.2", "split": "dev", "limit_usd": ledger.limit_usd, "scope_limits": ledger.scope_limits,
              "ledger_id": ledger.ledger_id, "credits_before": credits(get(key, "/credits")), "models": []}
    if transport_factory is None:
        def transport_factory(profile):
            return http_transport(profile.base_url + "/chat/completions", key, profile.request_timeout_seconds)
    halted = None
    for single in model_plans(plan_data):
        profile = InferenceProfile.from_dict(single["profiles"][0])
        entry = {"model_id": profile.model_id, "profile_id": profile.profile_id, "profile_sha256": profile.sha256,
                 "route": profile.gateway_route, "gateway_options": profile.gateway_options, "pricing": profile.pricing}
        report["models"].append(entry)
        if halted:
            entry["skipped"] = f"not run: {halted}"
            continue
        batch_id = "p4-stage1-" + profile.profile_id
        store = out / batch_id / "store"
        common = dict(batch_id=batch_id, store_root=store, ledger=ledger, git_commit=git_commit,
                      approvals_path=approvals_path, freeze=freeze, model=profile.model_id)
        auth = prepare(plan_path, root, **common)          # A10: the schedule exists before the preflight
        plan = auth.plan
        # A9: the preflight is paid, so it is recorded once per batch and reused on resume, never resent
        recorded = out / batch_id / "preflight.json"
        if recorded.is_file():
            pre = json.loads(recorded.read_text(encoding="utf-8"))
        elif ledger.state()["halted"]:
            pre = {"ok": False, "error": "the ledger is halted by a billing discrepancy", "spend_limit": True}
        else:
            pre = preflight(profile, GuardedTransport(transport_factory(profile), ledger, profile,
                                                      context={"batch_id": batch_id, "run_id": "preflight"}))
            if not pre.get("spend_limit"):
                write_immutable(recorded, (json.dumps(pre, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        entry["preflight"] = pre
        if not pre["ok"]:
            entry["skipped"] = "preflight failed; no benchmark cell sent"
            entry["cell_states"] = export_summary_states(store, plan, batch_id)
            if pre.get("spend_limit"):
                halted = "spending limit reached"
            continue

        found_before = []

        def known_charges(l, store=store, recorded=recorded, found_before=found_before):
            ids = [json.loads(recorded.read_text()).get("response_id")] if recorded.is_file() else []
            ids += [e.get("response_id") for e in _ledger_events(l) if e.get("event") == "settle"
                    and e.get("batch_id") == batch_id]
            result = reconcile_billing(l, key, ids, get=get, wait=lookup_wait)
            found_before.extend(result["discrepancies"])
            return result
        # A refusal interrupts the batch (A8.9): completed cells stay, the refused cell gets no row and stays
        # outstanding. The authoritative path builds the guarded clients from the bound ledger; a resume must use it.
        try:
            summary = execute(plan_path, root, transport_factory=transport_factory, reconcile=known_charges, **common)
        except LedgerHalted as exc:          # the ledger halted on a known charge before the batch (A10); an
            # uncertain state, a busy lock or a refused authorization propagates and stops Stage 1 instead
            summary = {"interrupted": {"message": str(exc)}}
            halted = "the ledger is halted by a billing discrepancy"
        if summary["interrupted"]:
            entry["halted"] = summary["interrupted"]["message"]
        batch = snapshot_destination(out / batch_id / "exports")       # immutable, never overwritten (A9)
        receipt = export_batch(store, plan, batch_id, batch)
        entry["export"] = batch.name
        entry["cell_states"] = receipt["cell_states"]
        rows = [json.loads(l) for l in (batch / "raw/raw.jsonl").read_text().splitlines()]
        transcripts = [json.loads(l) for l in (batch / "raw/transcripts.jsonl").read_text().splitlines()]
        ids = [t.get("response_id") for tr in transcripts for t in tr.get("turns", [])]
        billing = reconcile_billing(ledger, key, ids + [pre.get("response_id")], get=get, wait=lookup_wait)
        gens = {"found": billing["found"], "missing": billing["missing"]}
        entry["generations_missing"] = len(gens["missing"])
        entry["billing_discrepancies"] = len(billing["discrepancies"]) + len(found_before)
        problems = []
        for row in rows:
            if row["condition"] == "A":
                records = load_visible_records(root / "data" / "dev" / row["environment_id"])
                problems += replay_trace(row, records, policy=plan.protocol.policy,
                                         max_retrieval_calls=plan.protocol.max_retrieval_calls,
                                         max_submissions=plan.protocol.max_submissions,
                                         record_format=plan.protocol.record_format)
        entry["replay_mismatches"] = problems
        graded = False
        if rows:
            prepare_matched_grader_input(raw=batch / "raw/raw.jsonl", manifest=batch / "raw/manifest.json",
                                         output=batch / "adapted")
            worlds = sorted({r["environment_id"] for r in rows})
            graded = all(subprocess.run(
                [sys.executable, "-m", "revenuescope.grading", "--runs", str(batch / "adapted/grader-input.jsonl"),
                 "--environment", str(root / "data" / "dev" / w), "--output", str(batch / f"scores-{w}.jsonl")],
                capture_output=True, text=True).returncode == 0 for w in worlds)
        entry["cells"] = [summarize_cell(r, t, gens["found"]) for r, t in zip(rows, transcripts)]
        terminal = {c["condition"]: c for c in sorted(entry["cells"], key=lambda c: c["attempt_index"])}
        entry["criteria"] = criteria(profile, pre, list(terminal.values()), problems, graded, entry["cells"])
        entry["criteria"]["checks"]["batch_complete"] = receipt["batch_complete"]
        # A10: known provider charges must be reconciled with the ledger before a profile qualifies
        entry["criteria"]["checks"]["billing_reconciled"] = (not entry["billing_discrepancies"] and not billing["missing"]
                                                             and not ledger.state()["halted"])
        entry["criteria"]["qualified"] = all(entry["criteria"]["checks"].values())
    report["credits_after"] = credits(get(key, "/credits"))
    report["ledger"] = ledger.state()
    (out / "stage1-report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return report


CREDIT_FIELDS = ("balance", "total_used")


_DECIMAL = re.compile(r"-?[0-9]{1,9}(\.[0-9]{1,8})?")


def credits(response: object) -> dict:
    """The allowlisted credit fields, and only as decimal amounts; any other field or value is dropped (A9, A10)."""
    data = response if isinstance(response, dict) else {}
    out = {}
    for k in CREDIT_FIELDS:
        value = data.get(k)
        if type(value) in (int, float) or (isinstance(value, str) and _DECIMAL.fullmatch(value)):
            out[k] = value
    return out


def export_summary_states(store: Path, plan, batch_id: str) -> dict:
    from .matched import cell_states
    states = cell_states(store, plan, batch_id)
    return {state: sum(1 for v in states.values() if v == state) for state in sorted(set(states.values()))}


def _ledger_events(ledger: SpendLedger) -> list[dict]:
    return [json.loads(line) for line in Path(ledger.path).read_text(encoding="utf-8").splitlines() if line.strip()]


def _sha_file(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--limit-usd", type=float, required=True, help="approved overall limit for this ledger")
    parser.add_argument("--model-limit", action="append", default=[], metavar="MODEL=USD",
                        help="optional per-model share of the limit")
    parser.add_argument("--ledger", type=Path, help="spending ledger (default: <output>/spend-ledger.jsonl)")
    parser.add_argument("--key-file", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--authorization", help="the spending authorization reference recorded in the Stage 1 "
                                                 "approval (decisions/evaluation-approvals.json); required to execute")
    parser.add_argument("--execute", action="store_true", help="send requests (paid); without it, check offline only")
    args = parser.parse_args()
    if args.execute and not args.authorization:
        parser.exit(2, "--execute needs --authorization: the reference recorded in the approved Stage 1 entry.\n")
    plan_data = json.loads(args.plan.read_text(encoding="utf-8"))
    require_public(plan_data, PUBLIC_ROOT)
    load_plan(plan_data)                                   # token-budget, context and wall-clock checks
    scopes = dict(item.split("=", 1) for item in args.model_limit)
    scope_limits = {k: float(v) for k, v in scopes.items()}
    summary = {"plan": str(args.plan), "limit_usd": args.limit_usd, "scope_limits": scope_limits,
               "largest_reservations": worst_cases(plan_data)}
    if not args.execute:
        print(json.dumps({**summary, "mode": "offline check; nothing sent"}, indent=2, sort_keys=True))
        return
    ledger = SpendLedger(args.ledger or args.output / "spend-ledger.jsonl", limit_usd=args.limit_usd,
                         scope_limits=scope_limits, authorization=args.authorization)
    try:                                   # authorization first: no key is read and nothing is contacted without it
        authorize(args.plan, PUBLIC_ROOT, ledger=ledger)
    except NotAuthorized as exc:
        parser.exit(2, f"Not authorized; nothing was read or sent: {exc}\n")
    key = read_key(args.key_file)
    credits = gateway_get(key, "/credits")
    try:
        balance = float(credits["balance"])
    except (KeyError, TypeError, ValueError):
        parser.exit(2, f"Could not read the AI Gateway credit balance ({credits.get('error', 'unexpected reply')}).\n")
    if balance < args.limit_usd:
        parser.exit(2, f"The credit balance (${balance:.2f}) is below the requested limit; lower --limit-usd.\n")
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout
    if dirty.strip():
        parser.exit(2, "Commit or stash local changes first, so the run records an exact code version.\n")
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                            check=True).stdout.strip()
    try:
        report = run(args.plan, PUBLIC_ROOT, args.output, ledger=ledger, key=key, git_commit=commit)
    except NotAuthorized as exc:
        parser.exit(2, f"Not authorized; nothing was sent: {exc}\n")
    print(json.dumps({"credits_before": report["credits_before"], "credits_after": report["credits_after"],
                      "ledger": report["ledger"],
                      "qualified": {m["model_id"]: (m.get("criteria") or {}).get("qualified", False)
                                    for m in report["models"]}}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
