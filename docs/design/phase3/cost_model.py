"""Run counts, inference calls and token scenarios per model for the Phase 3 dataset alternatives (analysis only).

Token sizes for 500-record worlds come from scaling_probe.py: B prompt ~37k, C prompt ~46k, A first request ~1.7k, about
700 tokens per returned page of 10 records. A's cumulative input grows with the square of the number of turns, because
every turn resends the conversation. All figures are per model, before any provider discount (prompt caching can cut
repeated-prefix input cost substantially; see the proposal).

    python3 docs/design/phase3/cost_model.py
"""

import math

EVAL_TASKS = (48, 60, 72)
CONDITIONS, REPETITIONS = 3, 3
QUALIFICATION_TASKS, CALIBRATION_TASKS = 6, 12        # public dev worlds; confidential calibration worlds
INFRA_RETRY_RATE, CONTINGENCY = 0.03, 0.15
B_PROMPT, C_PROMPT, A_FIRST, PAGE = 37_000, 46_000, 1_700, 700

A_SCENARIOS = {                                       # turns (one tool call per turn plus the submission), tokens per turn
    "targeted (13 calls)": (14, 450),
    "exploratory (25 calls)": (26, 600),
    "budget spent (40 calls)": (41, 740),
}
OUTPUT_PROFILES = {                                   # output tokens per response: B/C answer, each A turn
    "non-reasoning": (600, 150),
    "moderate reasoning": (4_000, 1_500),
    "heavy reasoning (Kimi-like)": (12_000, 4_000),
}


def a_input(turns: int, per_turn: int) -> float:
    """Sum over turns of the context sent: first request plus everything returned before it."""
    return sum(A_FIRST + t * per_turn for t in range(turns))


def table() -> list[dict]:
    rows = []
    for tasks in EVAL_TASKS:
        eval_runs = tasks * CONDITIONS * REPETITIONS
        setup_runs = (QUALIFICATION_TASKS + CALIBRATION_TASKS) * CONDITIONS          # one repetition each
        runs = math.ceil((eval_runs + setup_runs) * (1 + INFRA_RETRY_RATE))
        per_condition_runs = runs / CONDITIONS
        for a_name, (turns, per_turn) in A_SCENARIOS.items():
            for out_name, (bc_out, a_out) in OUTPUT_PROFILES.items():
                inp = per_condition_runs * (B_PROMPT + C_PROMPT + a_input(turns, per_turn))
                out = per_condition_runs * (2 * bc_out + turns * a_out)
                calls = per_condition_runs * (2 + turns)
                rows.append({"eval_tasks": tasks, "runs": runs, "a_scenario": a_name, "output_profile": out_name,
                             "inference_calls": round(calls), "input_tokens_millions": round(inp * (1 + CONTINGENCY) / 1e6, 1),
                             "output_tokens_millions": round(out * (1 + CONTINGENCY) / 1e6, 2)})
    return rows


def precision() -> list[dict]:
    """Approximate 95% half-width for one condition's exact-scope rate (p = 0.5, three objectives per world,
    intraclass correlation 0.3 between a world's tasks; repetitions averaged within task)."""
    out = []
    for tasks in (24, *EVAL_TASKS):
        design_effect = 1 + (3 - 1) * 0.3
        se = math.sqrt(0.25 / tasks * design_effect)
        out.append({"tasks": tasks, "worlds": tasks // 3, "half_width_points": round(196 * se, 1)})
    return out


def main():
    print("| evaluation tasks | runs per model (all phases, with retries) | A scenario | output profile | inference calls | input tokens (M) | output tokens (M) |")
    print("|---:|---:|---|---|---:|---:|---:|")
    for r in table():
        print(f"| {r['eval_tasks']} | {r['runs']} | {r['a_scenario']} | {r['output_profile']} | {r['inference_calls']:,} | "
              f"{r['input_tokens_millions']} | {r['output_tokens_millions']} |")
    print("\n| tasks | worlds | 95% half-width, one condition (percentage points) |\n|---:|---:|---:|")
    for p in precision():
        print(f"| {p['tasks']} | {p['worlds']} | ±{p['half_width_points']} |")
    print(f"\nA cumulative input per run: " + ", ".join(f"{n}: {a_input(t, k) / 1000:.0f}k" for n, (t, k) in A_SCENARIOS.items()))


if __name__ == "__main__":
    main()
