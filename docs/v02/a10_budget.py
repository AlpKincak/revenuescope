"""A10 experimental budget and model selection (no model calls, no credentials). Prints the tables in
docs/v02/BUDGET_AND_MODELS.md.

Inputs and what each one is:

* **Measured** (``costs.py``): the aggregate token counts of the frozen worlds and the public development worlds in
  ``tables-v1``, from local tokenizers (o200k_base as the reference; mistral-nemo as the most token-hungry one).
* **Recorded, not verified for this account** (``provider_costs.SHORTLIST``): each pinned provider's list price in
  the public Vercel AI Gateway catalog on 2026-12-17. Prices must be re-read at approval time.
* **Assumed** (the scenarios below): Condition A calls per run, output and reasoning tokens, whether caching works,
  the infrastructure re-attempt rate and interruptions.
* **Not known at all:** any credit balance, its type or its expiry. Nothing here assumes that a credit exists.

    python docs/v02/a10_budget.py                                 # estimates only
    python docs/v02/a10_budget.py --stage1 <stage1-report.json>   # replace them with measured Stage 1 data

The Stage 1 report is the local report of the public qualification run (public development data only).
"""

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costs  # noqa: E402
import provider_costs as pc  # noqa: E402

PRICES = {m: p for _, _, m, _, p in pc.SHORTLIST}
ROUTE = {m: r for _, _, m, r, _ in pc.SHORTLIST}

LINEUPS = {
    "minimum": ["deepseek/deepseek-v4.1-flash", "openai/gpt-6.1-terra", "anthropic/claude-sonnet-5.5"],
    "preferred": ["mistral/mistral-large-4", "zai/glm-5.4"],          # in addition to the minimum lineup
    "optional": ["alibaba/qwen4-max", "google/gemini-4-hydrogen", "moonshotai/kimi-k3.1-pro",
                 "openai/gpt-6-luna", "anthropic/claude-haiku-5.5",
                 "openai/gpt-6.3-astra", "google/gemini-4-neon", "anthropic/claude-opus-5.5"],
}

# The registered design per model (never reduced to fit a budget): tasks x conditions x repetitions.
STAGES = {"stage1": ("Stage 1 (public qualification)", 1, 1), "calibration": ("Calibration", 12, 3),
          "evaluation": ("Held-out evaluation", 60, 3)}

# name: (A calls, output profile, caching works, tokenizer, infrastructure re-attempt rate)
SCENARIOS = {
    "expected": (30, "reasoning", True, "o200k_base", 0.03),
    "conservative": (50, "reasoning", True, "mistral-nemo", 0.10),
    "caching fails": (50, "reasoning", False, "mistral-nemo", 0.10),
}
RESTART_SHARE = 0.01          # interruption allowance: restarted A runs, 1% of a stage's A cells (at least one)
LIMIT_MARGIN = 1.5            # measured forecast -> limit, after Stage 1 (one cell per condition is a small sample)
CACHE_WORKS = 0.5             # measured cached / input in A at or above this counts as caching working


def requests_per_cell(calls: int) -> dict:
    """A: one request per turn, ``calls`` turns with one call each, then the submission turn and its reply
    (``costs.a_run``); B and C: one request each."""
    return {"A": calls + 3, "B": 1, "C": 1}


def tokens_per_cell(scenario: str, *, public: bool = False) -> dict:
    """Input and output tokens (reasoning included) per cell and condition. ``public``: Stage 1's development prompts
    (largest development B and C prompts), otherwise the frozen worlds' median prompts."""
    calls, output, _, counter, _ = SCENARIOS[scenario]
    a = costs.a_run(counter, calls)
    bc_out, turn_out, answer_out = costs.OUTPUT[output]
    if public:
        dev = costs.SUMMARY["sets"]["development (public, 4 worlds)"]["summary"]["formats"]["tables-v1"]
        b, c = dev["prompts"]["B"][counter]["max"], dev["prompts"]["C"][counter]["max"]
    else:
        b, c = costs.prompts(counter, "B"), costs.prompts(counter, "C")
    return {"A": (a["cumulative_input"], calls * turn_out + answer_out), "B": (b, bc_out), "C": (c, bc_out)}


def cell_dollars(model: str, scenario: str) -> dict:
    calls, output, caching, counter, _ = SCENARIOS[scenario]
    return pc.cell_costs(PRICES[model], counter, calls, output, caching)


def stage_dollars(model: str, stage: str, scenario: str) -> float:
    """One model's stage: every planned cell and the scenario's infrastructure re-attempt allowance (ADR-0006 D10:
    at most one re-attempt per cell)."""
    _, tasks, reps = STAGES[stage]
    retry = SCENARIOS[scenario][4]
    if stage == "stage1":
        legacy = {"expected": "expected", "conservative": "high", "caching fails": "caching fails"}[scenario]
        base = pc.stage1_cost(PRICES[model], legacy)
    else:
        base = tasks * reps * sum(cell_dollars(model, scenario).values())
    return base * (1 + retry)


def interruption_allowance(model: str, stage: str, scenario: str) -> float:
    """An interrupted A run restarts from its first turn after reconciliation, so the work before the interruption is
    paid twice. Allowance: 1% of the stage's A cells (at least one) at a full A cell's cost. It is a contingency, not
    part of a limit: an interruption halts the batch, and resuming needs reconciliation and an audited raise."""
    _, tasks, reps = STAGES[stage]
    return max(1, math.ceil(RESTART_SHARE * tasks * reps)) * cell_dollars(model, scenario)["A"]


def worst_case(model: str, stage: str) -> float:
    """Cap-bound: every A cell and its one re-attempt at the 3.5M cumulative input cap at the highest input rate with
    60 turns of 32,768 output tokens; B and C at the largest prompt and the output limit, each re-attempted once. The
    ledger refuses any request that would cross an approved limit, so this is what the limits must stop, not a cost."""
    p_in, _, p_write, p_out = PRICES[model]
    _, tasks, reps = STAGES[stage]
    cap = costs.PROTOCOL["token_budgets"]["min_cumulative_input_tokens"]
    runs = tasks * reps
    a = 2 * runs * (cap * max(p_in, p_write) + costs.MAX_TURNS * 32_768 * p_out) / 1e6
    bc = 2 * runs * sum(costs.prompts("mistral-nemo", k, "max") * max(p_in, p_write) + 32_768 * p_out
                        for k in ("B", "C")) / 1e6
    return a + bc


def largest_reservation(model: str) -> float:
    """The guard's largest single reservation: the largest v0.2 request plus the output limit (32,768) at list prices.
    The limit needs this much headroom or the last request of a batch is refused (an interruption, not an attempt)."""
    p_in, _, p_write, p_out = PRICES[model]
    largest = max(costs.prompts("mistral-nemo", k, "max") for k in ("B", "C")) * 1.10
    return (largest * max(p_in, p_write) + 32_768 * p_out) / 1e6


def nice(x: float) -> float:
    """Round a limit up: to $0.50 below $10, to $5 below $100, otherwise to $10."""
    step = 0.5 if x < 10 else 5 if x < 100 else 10
    return math.ceil(x / step) * step


def recommended_limit(model: str, stage: str) -> float:
    """Before any measurement. Stage 1: the caching-fails figure, because caching is unmeasured until Stage 1 runs.
    Calibration and evaluation: the conservative figure (caching works), valid only for a model whose Stage 1 run
    confirms caching. For any other model, use the caching-fails figure. Both include two reservations of headroom."""
    scenario = "caching fails" if stage == "stage1" else "conservative"
    return nice(stage_dollars(model, stage, scenario) + 2 * largest_reservation(model))


def lineup_models(name: str) -> list[str]:
    return LINEUPS["minimum"] + (LINEUPS["preferred"] if name in ("preferred", "optional") else []) + \
        (LINEUPS["optional"] if name == "optional" else [])


def print_estimates() -> None:
    print("## Cells and requests per model\n")
    print("| Stage | Tasks | Repetitions | Cells (A/B/C each) | Cells | Requests, expected (30 A calls) | "
          "Requests, full allowance (50) | With every cell re-attempted once |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for key, (label, tasks, reps) in STAGES.items():
        cells = tasks * reps
        exp = cells * sum(requests_per_cell(30).values()) + (1 if key == "stage1" else 0)
        full = cells * sum(requests_per_cell(50).values()) + (1 if key == "stage1" else 0)
        preflight = 1 if key == "stage1" else 0          # the preflight is never re-attempted (A11 review, P2)
        print(f"| {label} | {tasks} | {reps} | {cells} | {3 * cells} | {exp:,} | {full:,} | "
              f"{2 * (full - preflight) + preflight:,} |")
    print("\nStage 1 adds one preflight request per model.\n")

    print("## Tokens per cell and condition (input / output, reasoning included)\n")
    print("| Scenario | Data | A input | A output | B input | B output | C input | C output |")
    print("|---|---|---:|---:|---:|---:|---:|---:|")
    for scenario in ("expected", "conservative"):
        for public in (True, False):
            t = tokens_per_cell(scenario, public=public)
            data = "public development (Stage 1)" if public else "frozen worlds (calibration, evaluation)"
            print(f"| {scenario} | {data} | {t['A'][0]:,} | {t['A'][1]:,} | {t['B'][0]:,} | {t['B'][1]:,} | "
                  f"{t['C'][0]:,} | {t['C'][1]:,} |")
    cap = costs.PROTOCOL["token_budgets"]["min_cumulative_input_tokens"]
    print(f"\nCap-bound A: {cap:,} input tokens and up to {costs.MAX_TURNS} x 32,768 output tokens per attempt.\n")

    print("## Dollars per model and stage\n")
    print("| Lineup | Model (pinned provider) | Stage | Expected | Conservative | If caching fails | Interruption "
          "allowance | Cap-bound worst case | Recommended limit |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|")
    for lineup in ("minimum", "preferred", "optional"):
        for model in LINEUPS[lineup]:
            for stage, (label, _, _) in STAGES.items():
                vals = [stage_dollars(model, stage, s) for s in SCENARIOS]
                basis = "caching fails" if stage == "stage1" else "conservative"
                print(f"| {lineup} | `{model}` ({ROUTE[model]}) | {label} | ${vals[0]:,.2f} | ${vals[1]:,.2f} | "
                      f"${vals[2]:,.2f} | ${interruption_allowance(model, stage, basis):,.2f} | "
                      f"${worst_case(model, stage):,.0f} | ${recommended_limit(model, stage):,.2f} |")

    print("\n## Totals per lineup\n")
    print("| Lineup | Models | Stage | Expected | Conservative | If caching fails | Sum of recommended limits | "
          "Interruption allowance |")
    print("|---|---:|---|---:|---:|---:|---:|---:|")
    for lineup in ("minimum", "preferred", "optional"):
        models = lineup_models(lineup)
        for stage, (label, _, _) in list(STAGES.items()) + [("all", ("All three stages", 0, 0))]:
            stages = list(STAGES) if stage == "all" else [stage]
            vals = [sum(stage_dollars(m, s, sc) for m in models for s in stages) for sc in SCENARIOS]
            limit = sum(recommended_limit(m, s) for m in models for s in stages)
            allowance = sum(interruption_allowance(m, s, "caching fails" if s == "stage1" else "conservative")
                            for m in models for s in stages)
            print(f"| {lineup} | {len(models)} | {label} | ${vals[0]:,.0f} | ${vals[1]:,.0f} | ${vals[2]:,.0f} | "
                  f"${limit:,.0f} | ${allowance:,.0f} |")
    print("\nPreferred includes the minimum lineup; optional includes both.")


def measured(report_path: Path) -> None:
    """Replace the estimates with measured Stage 1 data (procedure in BUDGET_AND_MODELS.md, section 7)."""
    report = json.loads(report_path.read_text(encoding="utf-8"))
    print("| Model | Caching in A (cached / input) | Basis | Factor A | Factor B | Factor C | Calibration forecast | "
          "Calibration limit | Evaluation forecast (provisional) |")
    print("|---|---:|---|---:|---:|---:|---:|---:|---:|")
    for m in report.get("models", []):
        model = m.get("model_id")
        if model not in PRICES or not m.get("cells"):
            continue
        terminal = {c["condition"]: c for c in sorted(m["cells"], key=lambda c: c["attempt_index"])}
        a = terminal.get("A") or {}
        ratio = (a.get("cached_input_tokens") or 0) / a["input_tokens"] if a.get("input_tokens") else 0.0
        basis = "expected" if ratio >= CACHE_WORKS else "caching fails"
        calls, output, caching, counter, retry = SCENARIOS[basis]
        predicted_public = pc.cell_costs(PRICES[model], counter, calls, output, caching)
        dev = costs.SUMMARY["sets"]["development (public, 4 worlds)"]["summary"]["formats"]["tables-v1"]
        p_in, _, p_write, p_out = PRICES[model]
        rate = max(p_in, p_write) if caching else p_in
        bc_out = costs.OUTPUT[output][0]
        for k in ("B", "C"):          # Stage 1 used the largest development prompts
            predicted_public[k] = (dev["prompts"][k][counter]["max"] * rate + bc_out * p_out) / 1e6
        factors = {}
        for k in ("A", "B", "C"):
            cost = (terminal.get(k) or {}).get("gateway_cost_usd")
            factors[k] = cost / predicted_public[k] if cost and predicted_public[k] else None
        frozen = cell_dollars(model, basis)
        if None in factors.values():
            print(f"| `{model}` | {ratio:.0%} | {basis} | n/a | n/a | n/a | missing measured cost | keep the estimate | |")
            continue
        per_run = sum(frozen[k] * factors[k] for k in "ABC")
        cal = STAGES["calibration"][1] * STAGES["calibration"][2] * per_run * (1 + retry)
        ev = STAGES["evaluation"][1] * STAGES["evaluation"][2] * per_run * (1 + retry)
        limit = nice(max(cal * LIMIT_MARGIN, stage_dollars(model, "calibration", "expected"))
                     + 2 * largest_reservation(model))
        print(f"| `{model}` | {ratio:.0%} | {basis} | {factors['A']:.2f} | {factors['B']:.2f} | {factors['C']:.2f} | "
              f"${cal:,.2f} | ${limit:,.2f} | ${ev:,.2f} |")
    print("\nThe evaluation figure is provisional: the evaluation limit is set from calibration's measured cost per "
          "cell, not from Stage 1 (section 7).")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--stage1", type=Path, help="a local Stage 1 report (stage1-report.json) to measure from")
    args = parser.parse_args()
    if args.stage1:
        measured(args.stage1)
    else:
        print_estimates()


if __name__ == "__main__":
    main()
