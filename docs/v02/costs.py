"""v0.2 context and cost estimates, measured on the generated public development worlds (no model calls).

Token counts are characters / 4 of the exact model-visible inputs the runner builds (prompts, tool definitions and
tool results); real tokenizers on JSON often count 10-30% more. Prints the tables used in docs/v02/COSTS.md.

    python docs/v02/costs.py
"""

import json
import statistics
from pathlib import Path

from revenuescope.data.io import load_visible
from revenuescope.runner.matched import load_plan, prepare_inputs
from revenuescope.runner.protocols import load_protocol
from revenuescope.runner.tools import ToolEnvironment

ROOT = Path(__file__).resolve().parents[2]
V02 = ROOT / "datasets" / "v0.2"
PROTOCOL = load_protocol("v0.2")
PLANNED = {"evaluation": 60, "calibration": 12}     # tasks
REPEATS, CONDITIONS = 3, 3
INFRA_RETRY_RATE = 0.03                              # expected share of cells needing the one re-attempt (assumed)
A_SCENARIOS = {"focused (12 calls)": 12, "typical (20 calls)": 20,
               f"full budget ({PROTOCOL.max_retrieval_calls} calls)": PROTOCOL.max_retrieval_calls}
OUTPUT = {"B/C answer": 1500, "A turn": 150, "A answer": 1500}   # assumed output tokens (non-reasoning settings)


def tokens(text: str) -> int:
    return len(text) // 4


def measure(world: Path) -> dict:
    tasks = sorted(p.stem for p in (world / "visible" / "tasks").glob("*.json"))
    plan = load_plan({"schema": "revenuescope-matched-plan-1", "dataset": "v0.2", "split": "dev", "task_ids": tasks,
                      "conditions": ["A", "B", "C"], "repetitions": 1, "schedule_seed": 1, "purpose": "verification",
                      "condition_a": {"search_policy": PROTOCOL.policy.policy_id,
                                      "max_retrieval_calls": PROTOCOL.max_retrieval_calls, "max_submissions": 3},
                      "prompt": {"submission_policy": "adr-0005", "prompt_v2": True},
                      "profiles": [{"profile_id": "p", "model_id": "m/x", "provider": "openai-compatible",
                                    "base_url": "https://x.invalid/v1", "max_output_tokens": 2048}]})
    prepared = prepare_inputs(plan, V02)
    records = [r for app in ("crm", "slack", "finance") for r in load_visible(world)[app]]
    env = ToolEnvironment(records, policy=PROTOCOL.policy, max_retrieval_calls=10_000)
    pages = []
    for word in sorted({w for r in records[:: max(1, len(records) // 25)] for w in r["title"].split()[:1]}):
        for app in ("crm", "slack", "finance"):
            result = env.call(f"search_{app}", {"query": word})
            if result.get("records"):
                pages.append(tokens(json.dumps(result)))
    return {"world": world.name, "records": len(records),
            "B": max(tokens(prepared[(t, "B")][0].prompt) for t in tasks),
            "C": max(tokens(prepared[(t, "C")][0].prompt) for t in tasks),
            "A_first": max(tokens(prepared[(t, "A")][0].prompt) for t in tasks) + tokens(json.dumps(PROTOCOL.tool_specs())),
            "page": int(statistics.median(pages))}


def a_input(first: int, page: int, calls: int) -> int:
    """Cumulative input of an A run: every turn resends the prompt and the whole conversation so far."""
    per_turn_growth = page + OUTPUT["A turn"]
    return sum(first + i * per_turn_growth for i in range(calls + 1))


def per_model(size: dict, calls: int) -> dict:
    runs = {name: n * REPEATS for name, n in PLANNED.items()}          # per condition
    planned_cells = sum(runs.values()) * CONDITIONS
    a_in = a_input(size["A_first"], size["page"], calls)
    inputs = sum(runs.values()) * (size["B"] + size["C"] + a_in)
    outputs = sum(runs.values()) * (2 * OUTPUT["B/C answer"] + calls * OUTPUT["A turn"] + OUTPUT["A answer"])
    return {"planned_cells": planned_cells, "max_executions": planned_cells * 2,
            "expected_executions": round(planned_cells * (1 + INFRA_RETRY_RATE)),
            "a_cumulative_input": a_in, "input_tokens_M": round(inputs / 1e6, 1),
            "output_tokens_M": round(outputs / 1e6, 2),
            "input_tokens_M_with_cache": round((sum(runs.values()) * (size["B"] + size["C"]) * (1 / 3 + 2 / 3 * 0.1)
                                                + sum(runs.values()) * a_in * 0.2) / 1e6, 1)}


def main() -> None:
    sizes = [measure(p) for p in sorted((V02 / "data" / "dev").iterdir())]
    large = [s for s in sizes if s["records"] > 900]
    small = [s for s in sizes if s["records"] < 300]
    per_record_b = statistics.mean(s["B"] / s["records"] for s in large)
    per_record_c = statistics.mean(s["C"] / s["records"] for s in large)
    print("| World | Records | B prompt | C prompt | A first request (prompt + tools) | search page (median) |")
    print("|---|---:|---:|---:|---:|---:|")
    for s in sizes:
        print(f"| {s['world']} | {s['records']} | {s['B']:,} | {s['C']:,} | {s['A_first']:,} | {s['page']:,} |")
    print(f"\nPer record: B {per_record_b:.0f} tokens, C {per_record_c:.0f} tokens.\n")
    typical = {"records": 950, "B": round(per_record_b * 950), "C": round(per_record_c * 950),
               "A_first": max(s["A_first"] for s in large), "page": max(s["page"] for s in large)}
    half = {**typical, "records": 500, "B": round(per_record_b * 500), "C": round(per_record_c * 500)}
    print("| World size | A scenario | A cumulative input per run | Input per model (M tokens) | with caching (M) | "
          "Output per model (M) |")
    print("|---|---|---:|---:|---:|---:|")
    freeze = {**typical, "records": 1160, "B": round(per_record_b * 1160), "C": round(per_record_c * 1160)}
    for label, size in (("about 1,160 records", freeze), ("about 950 records", typical), ("about 500 records", half)):
        for name, calls in A_SCENARIOS.items():
            m = per_model(size, calls)
            print(f"| {label} | {name} | {m['a_cumulative_input']:,} | {m['input_tokens_M']} | "
                  f"{m['input_tokens_M_with_cache']} | {m['output_tokens_M']} |")
    m = per_model(typical, 20)
    print(f"\nRuns per model: planned {m['planned_cells']} cells; expected executions about {m['expected_executions']} "
          f"(assuming {INFRA_RETRY_RATE:.0%} infrastructure re-attempts); at most {m['max_executions']}.")


if __name__ == "__main__":
    main()
