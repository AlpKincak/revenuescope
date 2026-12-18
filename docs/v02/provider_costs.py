"""Phase 4 dollar forecasts for the shortlisted models (no model calls). Prints the tables in docs/v02/PROVIDERS.md.

Token counts come from ``costs.py`` (measured on the frozen worlds with local tokenizers; o200k_base as the reference,
mistral-nemo as the most token-hungry measured tokenizer). Prices are the pinned provider's list prices in the Vercel AI
Gateway catalog on 2026-12-17, in USD per million tokens. What is assumed is behaviour: Condition A calls per run,
output and reasoning tokens (``costs.OUTPUT``), and whether prompt caching works.

* **Caching works:** A's resent prefix is billed at the cache-read rate and its new tokens at the higher of the input
  and cache-write rates. B and C are billed as cache writes with no hits (their order is randomized), which is
  conservative.
* **No caching:** every input token at the input rate.

    python docs/v02/provider_costs.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import costs  # noqa: E402

# family, tier, model ID, pinned provider, (input, cached input, cache write, output) in USD per million tokens
SHORTLIST = [
    ("DeepSeek", "efficient", "deepseek/deepseek-v4.1-flash", "fireworks", (0.30, 0.006, 0.30, 1.20)),
    ("OpenAI", "mid", "openai/gpt-6.1-terra", "openai", (1.00, 0.05, 1.25, 5.00)),
    ("Anthropic", "upper", "anthropic/claude-sonnet-5.5", "anthropic", (2.00, 0.10, 2.50, 10.00)),
    ("Google", "mid", "google/gemini-4-hydrogen", "vertex", (1.50, 0.075, 1.50, 7.50)),
    ("Moonshot", "upper", "moonshotai/kimi-k3.1-pro", "togetherai", (2.00, 0.20, 2.00, 10.00)),
    ("Z.ai", "mid", "zai/glm-5.4", "baseten", (1.40, 0.18, 1.40, 4.40)),
    ("Qwen", "mid", "alibaba/qwen4-max", "alibaba", (1.50, 0.075, 1.875, 4.50)),
    ("Mistral", "mid", "mistral/mistral-large-4", "mistral", (0.70, 0.07, 0.70, 2.10)),
    # tier contrasts within a family
    ("OpenAI", "small", "openai/gpt-6-luna", "openai", (0.10, 0.01, 0.125, 0.50)),
    ("Anthropic", "small", "anthropic/claude-haiku-5.5", "anthropic", (0.10, 0.01, 0.125, 0.50)),
    ("OpenAI", "frontier", "openai/gpt-6.3-astra", "openai", (8.00, 0.40, 10.00, 40.00)),
    ("Google", "frontier", "google/gemini-4-neon", "vertex", (3.00, 0.15, 3.00, 15.00)),
    ("Anthropic", "frontier", "anthropic/claude-opus-5.5", "anthropic", (4.00, 0.20, 5.00, 20.00)),
]
STAGE_TASKS = {"Stage 2 (calibration)": 12, "Stage 3 (evaluation)": 60}
RETRY = 1 + costs.INFRA_RETRY_RATE
SCENARIOS = {   # (A calls, output profile, caching works, tokenizer counter)
    "expected": (30, "reasoning", True, "o200k_base"),
    "low": (16, "no reasoning", True, "o200k_base"),
    "high": (50, "reasoning", True, "mistral-nemo"),
    "caching fails": (50, "reasoning", False, "mistral-nemo"),
}


def cell_costs(prices, counter: str, calls: int, output: str, caching: bool) -> dict:
    """Dollars for one A, one B and one C cell."""
    p_in, p_read, p_write, p_out = prices
    a = costs.a_run(counter, calls)
    bc_out, a_turn_out, a_answer_out = costs.OUTPUT[output]
    new_rate = max(p_in, p_write) if caching else p_in
    if caching:
        a_in = a["new_tokens"] * new_rate + a["cached_prefix"] * p_read
    else:
        a_in = a["cumulative_input"] * p_in
    out = {
        "A": (a_in + (calls * a_turn_out + a_answer_out) * p_out) / 1e6,
        "B": (costs.prompts(counter, "B") * new_rate + bc_out * p_out) / 1e6,
        "C": (costs.prompts(counter, "C") * new_rate + bc_out * p_out) / 1e6,
    }
    return out


def stage_cost(prices, tasks: int, scenario: str) -> float:
    calls, output, caching, counter = SCENARIOS[scenario]
    cells = cell_costs(prices, counter, calls, output, caching)
    return tasks * costs.REPEATS * sum(cells.values()) * RETRY


def stage1_cost(prices, scenario: str) -> float:
    """One public development task (the largest development prompts), A, B and C once."""
    calls, output, caching, counter = SCENARIOS[scenario]
    dev = costs.SUMMARY["sets"]["development (public, 4 worlds)"]["summary"]["formats"]["tables-v1"]
    b, c = dev["prompts"]["B"][counter]["max"], dev["prompts"]["C"][counter]["max"]
    p_in, p_read, p_write, p_out = prices
    cells = cell_costs(prices, counter, calls, output, caching)
    new_rate = max(p_in, p_write) if caching else p_in
    bc_out = costs.OUTPUT[output][0]
    return cells["A"] + ((b + c) * new_rate + 2 * bc_out * p_out) / 1e6


def worst_case(prices) -> float:
    """Every A cell and its one re-attempt at the 3.5M input cap at the highest input rate; B/C at the largest prompt."""
    p_in, p_read, p_write, p_out = prices
    cap = costs.PROTOCOL["token_budgets"]["min_cumulative_input_tokens"]
    tasks = sum(STAGE_TASKS.values()) * costs.REPEATS
    a = 2 * tasks * (cap * max(p_in, p_write) + costs.MAX_TURNS * 32_768 * p_out) / 1e6
    bc = 2 * tasks * sum(costs.prompts("mistral-nemo", k, "max") * max(p_in, p_write) + 32_768 * p_out
                         for k in ("B", "C")) / 1e6
    return a + bc


def main() -> None:
    print("| Family | Tier | Model (pinned provider) | Stage 1 | Stage 1 if caching fails | Stage 2 expected | Stage 3 expected | Stage 2+3 low "
          "| Stage 2+3 expected | Stage 2+3 high | Stage 2+3 if caching fails | Cap-bound worst case |")
    print("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    totals = {s: 0.0 for s in SCENARIOS}
    rows = []
    for family, tier, model, route, prices in SHORTLIST:
        s1 = stage1_cost(prices, "high")
        s2 = stage_cost(prices, STAGE_TASKS["Stage 2 (calibration)"], "expected")
        s3 = stage_cost(prices, STAGE_TASKS["Stage 3 (evaluation)"], "expected")
        both = {s: sum(stage_cost(prices, t, s) for t in STAGE_TASKS.values()) for s in SCENARIOS}
        rows.append((model, both))
        print(f"| {family} | {tier} | `{model}` ({route}) | ${s1:,.2f} | ${stage1_cost(prices, 'caching fails'):,.2f} | ${s2:,.2f} | ${s3:,.2f} | ${both['low']:,.0f} "
              f"| ${both['expected']:,.0f} | ${both['high']:,.0f} | ${both['caching fails']:,.0f} | ${worst_case(prices):,.0f} |")
    print("\nStage 1 column: the 'high' scenario on the largest development prompts (one task, A/B/C once).")
    print("\nSweep scenarios (Stage 2 + Stage 3, expected / high):")
    sweeps = {
        "minimum: three priority models": ["deepseek/deepseek-v4.1-flash", "openai/gpt-6.1-terra",
                                           "anthropic/claude-sonnet-5.5"],
        "core: one model per family (8)": [m for f, t, m, r, p in SHORTLIST[:8]],
        "core plus small-tier contrasts (10)": [m for f, t, m, r, p in SHORTLIST[:10]],
        "full shortlist (13)": [m for f, t, m, r, p in SHORTLIST],
    }
    by_model = dict(rows)
    for name, models in sweeps.items():
        exp = sum(by_model[m]["expected"] for m in models)
        high = sum(by_model[m]["high"] for m in models)
        fails = sum(by_model[m]["caching fails"] for m in models)
        print(f"| {name} | {len(models)} | ${exp:,.0f} | ${high:,.0f} | ${fails:,.0f} |")


if __name__ == "__main__":
    main()
