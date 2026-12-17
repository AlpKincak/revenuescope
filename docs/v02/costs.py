"""v0.2 token and cost estimates per model (no model calls). Prints the tables in docs/v02/COSTS.md.

Inputs are measured, not assumed: ``datasets/v0.2/token-budget-summary.json`` holds the aggregate token counts of the
frozen worlds in ``tables-v1`` (local tokenizers; ``revenuescope.diagnostics.token_budget``). The reference tokenizer
is o200k_base; the most token-hungry measured tokenizer (mistral-nemo) is shown alongside. What is assumed is how a
model behaves: how many Condition A calls it makes (one per turn, the most expensive pattern), and how many output
and reasoning tokens it writes. Prices are left out (P-11): multiply the token columns by a model's per-million rates.

    python docs/v02/costs.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUMMARY = json.loads((ROOT / "datasets/v0.2/token-budget-summary.json").read_text())
FROZEN = SUMMARY["sets"]["calibration and evaluation (confidential, 24 worlds, frozen)"]
PROTOCOL = json.loads((ROOT / "datasets/v0.2/protocol.json").read_text())
CAP, MAX_TURNS = PROTOCOL["max_retrieval_calls"], PROTOCOL["max_retrieval_calls"] + 10
TASKS = {"calibration": 12, "evaluation": 60}
REPEATS, INFRA_RETRY_RATE = 3, 0.03
A_CALLS = {"focused (16 calls, the median focused route)": 16, "moderate (30 calls)": 30,
           f"full allowance ({CAP} calls)": CAP}
OUTPUT = {   # per B/C answer, per A turn, per A final answer
    "no reasoning": (1_500, 150, 1_500),
    "reasoning": (8_000, 800, 4_000),
}
CACHE_READ, CACHE_WRITE = 0.10, 1.25   # price multipliers used for the "price-equivalent" column (typical, not universal)


def prompts(counter: str, condition: str, stat: str = "median") -> int:
    return FROZEN["summary"]["formats"]["tables-v1"]["prompts"][condition][counter][stat]


def a_run(counter: str, calls: int) -> dict:
    """One A run with one call per turn: request t resends the first request plus every earlier turn."""
    turns = FROZEN["condition_a_turns"][counter]
    base, turn = turns["base_request_max"], turns["sweep_mean_turn_median"]
    requests = [base + min(t, calls) * turn for t in range(calls + 1)] + [base + calls * turn] * 2   # + submit, reply
    new = base + calls * turn                       # tokens that are not a resent prefix
    return {"cumulative_input": sum(requests), "last_request": requests[-1], "new_tokens": new,
            "cached_prefix": sum(requests) - new}


def per_model(counter: str, calls: int, output: tuple[int, int, int]) -> dict:
    cells = {name: n * REPEATS for name, n in TASKS.items()}          # cells per condition
    runs = sum(cells.values())
    b, c = prompts(counter, "B"), prompts(counter, "C")
    a = a_run(counter, calls)
    bc_out, a_turn_out, a_answer_out = output
    inputs = runs * (b + c + a["cumulative_input"])
    out = runs * (2 * bc_out + calls * a_turn_out + a_answer_out)
    # caching: A's resent prefix is read from cache; B/C: at best 2 of 3 identical repetitions hit within the TTL
    equivalent = runs * (a["cached_prefix"] * CACHE_READ + a["new_tokens"] * CACHE_WRITE
                         + (b + c) * (1 / 3 * CACHE_WRITE + 2 / 3 * CACHE_READ))
    return {"a_run": a, "input_M": inputs / 1e6, "input_equivalent_M": equivalent / 1e6, "output_M": out / 1e6,
            "share_A": runs * a["cumulative_input"] / inputs}


def main() -> None:
    counters = ("o200k_base", "mistral-nemo")
    print("| Tokenizer | B prompt (median / max) | C prompt (median / max) | A first request | A turn (median) |")
    print("|---|---:|---:|---:|---:|")
    for k in counters:
        t = FROZEN["condition_a_turns"][k]
        print(f"| {k} | {prompts(k, 'B'):,} / {prompts(k, 'B', 'max'):,} | {prompts(k, 'C'):,} / {prompts(k, 'C', 'max'):,}"
              f" | {t['base_request_max']:,} | {t['sweep_mean_turn_median']:,} |")
    print("\n| Tokenizer | A behaviour | A cumulative input per run | A last request |")
    print("|---|---|---:|---:|")
    for k in counters:
        for name, calls in A_CALLS.items():
            a = a_run(k, calls)
            print(f"| {k} | {name} | {a['cumulative_input']:,} | {a['last_request']:,} |")
    print("\n| Tokenizer | A behaviour | Output | Input per model (M) | A share of input | Price-equivalent input with "
          "caching (M) | Output per model (M) |")
    print("|---|---|---|---:|---:|---:|---:|")
    for k in counters:
        for name, calls in A_CALLS.items():
            for label, output in OUTPUT.items():
                m = per_model(k, calls, output)
                print(f"| {k} | {name} | {label} | {m['input_M']:.0f} | {m['share_A']:.0%} | "
                      f"{m['input_equivalent_M']:.0f} | {m['output_M']:.1f} |")
    runs = sum(TASKS.values()) * REPEATS
    planned = runs * 3
    print(f"\nCells per model: calibration {TASKS['calibration'] * REPEATS * 3}, evaluation {TASKS['evaluation'] * REPEATS * 3}; "
          f"planned {planned}; expected executions about {round(planned * (1 + INFRA_RETRY_RATE))} "
          f"({INFRA_RETRY_RATE:.0%} infrastructure re-attempts); at most {planned * 2}.")
    cap = PROTOCOL["token_budgets"]["min_cumulative_input_tokens"]
    print(f"Worst case per A cell: the cumulative input cap, {cap:,} tokens; per model "
          f"{runs * 2 * cap / 1e6:,.0f}M input tokens if every A cell and its one re-attempt reached it.")


if __name__ == "__main__":
    main()
