"""Prompt sizes and Condition A token use per world (ADR-0007, A1-A3). Answer-blind: reads only visible data.

For every world it measures, under each record format (``json`` and the dataset protocol's format):

* the A, B and C prompts of the task with the longest objective (the prompts of a world differ only in the objective);
* the cumulative input of Condition A runs that use the whole retrieval allowance with one call per turn, the most
  expensive way to use it. Two trajectories come from the answer-unaware baselines in ``retrieval_baselines``
  (``sweep``, ``crawler``), run to the full cap on every task; one is an upper bound in which every call returns the
  largest page the world can produce (the ten largest records of one application).

Per request, the input is: the tool definitions, the prompt and every earlier message (each assistant turn counted as
its tool call plus ``assistant_tokens`` of text, each tool message as its rendered content), plus
``MESSAGE_OVERHEAD`` tokens per message. A run is the retrieval calls plus ``extra_turns`` turns that add no records
(submission attempts and the reminder), so the bound covers ``max_turns`` requests in all.

Token counters: ``chars`` always; local tokenizers when their libraries are installed (``tiktoken:<encoding>``,
``hf:<name>=<tokenizer.json>``). Nothing is sent anywhere. Counts from a tokenizer are measurements for models using
that tokenizer; for models whose tokenizer is not public they are estimates.

    python -m revenuescope.diagnostics.token_budget --root datasets/v0.2 --counter tiktoken:o200k_base --output out.json
"""

import argparse
import json
import statistics
from collections.abc import Callable
from pathlib import Path

from revenuescope.runner.conditions import PublicTask, build_condition_a, build_condition_b, build_condition_c
from revenuescope.runner.encoding import render_tool_content, result_records
from revenuescope.runner.inputs import load_oracle_facts, load_visible_records
from revenuescope.runner.protocols import DatasetProtocol, load_protocol
from revenuescope.runner.tools import ToolEnvironment, replay_arguments

from .retrieval_baselines import crawler, sweep
from .worlds import APPS, world_dirs

MESSAGE_OVERHEAD = 4
Counter = Callable[[str], int]


def load_counters(specs: list[str]) -> dict[str, Counter]:
    counters: dict[str, Counter] = {"chars": len}
    for spec in specs:
        kind, _, rest = spec.partition(":")
        if kind == "tiktoken":
            import tiktoken

            encoding = tiktoken.get_encoding(rest)
            counters[rest] = lambda text, e=encoding: len(e.encode(text, disallowed_special=()))
        elif kind == "hf":
            from tokenizers import Tokenizer

            name, _, path = rest.partition("=")
            tokenizer = Tokenizer.from_file(path)
            counters[name] = lambda text, t=tokenizer: len(t.encode(text, add_special_tokens=False).ids)
        else:
            raise ValueError(f"Unknown counter {spec!r}; use tiktoken:<encoding> or hf:<name>=<tokenizer.json>")
    return counters


def _tasks(env_dir: Path) -> list[PublicTask]:
    from revenuescope.data.io import load_public_tasks

    return [PublicTask(t["environment_id"], t["task_id"], t["pair_group_id"], t["objective"])
            for t in load_public_tasks(env_dir)]


def _count(counters: dict[str, Counter], text: str) -> dict[str, int]:
    return {name: fn(text) for name, fn in counters.items()}


def _protocol_in(protocol: DatasetProtocol, record_format: str) -> DatasetProtocol:
    from dataclasses import replace

    return replace(protocol, record_format=record_format)


def prompt_sizes(env_dir: Path, protocol: DatasetProtocol, counters: dict[str, Counter], record_format: str) -> dict:
    task = max(_tasks(env_dir), key=lambda t: len(t.objective))
    proto = _protocol_in(protocol, record_format)
    kwargs = {"policy": "adr-0005", "prompt_v2": True}
    prompts = {
        "A": build_condition_a(task, environment_card=proto.environment_card(), **kwargs).prompt,
        "B": build_condition_b(task, load_visible_records(env_dir), record_format=record_format, **kwargs).prompt,
        "C": build_condition_c(task, load_oracle_facts(env_dir), record_format=record_format, **kwargs).prompt,
    }
    return {condition: _count(counters, text) for condition, text in prompts.items()}


def _assistant_text(name: str, arguments: dict) -> str:
    return json.dumps({"name": name, "arguments": json.dumps(arguments)})


def _cumulative(base: int, turns: list[int], max_turns: int) -> int:
    """Sum of per-request inputs: request t carries ``base`` plus every earlier turn's tokens."""
    total, carried = 0, 0
    for t in range(max_turns):
        total += base + carried
        carried += turns[t] if t < len(turns) else 0
    return total


def _trajectories(records: list[dict], tasks: list[PublicTask], proto: DatasetProtocol, record_format: str) -> dict:
    """Per strategy and task: the (assistant text, tool message) pairs of a full-cap run, rendered in the format."""
    cap = proto.max_retrieval_calls
    out: dict = {}
    for label, strategy in (("sweep", sweep), ("crawler", crawler)):
        for task in tasks:
            probe = ToolEnvironment(records, policy=proto.policy, max_retrieval_calls=cap)
            strategy(records, task.objective, cap, proto.policy, env=probe)
            replay = ToolEnvironment(records, policy=proto.policy, max_retrieval_calls=cap, record_format=record_format)
            pairs = []
            for entry in probe.trace:
                result = replay.call(entry["tool_name"], replay_arguments(entry["arguments"]))
                pairs.append((_assistant_text(entry["tool_name"], entry["arguments"]),
                              render_tool_content(result, record_format)))
            out[label, task.task_id] = pairs
    pages = []
    for app in APPS:
        app_records = sorted((r for r in records if r["app"] == app), key=lambda r: -len(json.dumps(r, ensure_ascii=False)))
        page = {**result_records(app_records[:proto.policy.page_size], record_format), "next_cursor": "0" * 64,
                "error": None}
        pages.append(render_tool_content(page, record_format))
    out["largest_pages"] = pages
    return out


def run_tokens(env_dir: Path, protocol: DatasetProtocol, counters: dict[str, Counter], record_format: str, *,
               assistant_tokens: int = 200, extra_turns: int = 10) -> dict:
    records = load_visible_records(env_dir)
    proto = _protocol_in(protocol, record_format)
    cap, max_turns = proto.max_retrieval_calls, proto.max_retrieval_calls + extra_turns
    tasks = _tasks(env_dir)
    specs = json.dumps(proto.tool_specs(), sort_keys=True)
    card = proto.environment_card()
    runs = _trajectories(records, tasks, proto, record_format)
    out: dict = {}
    for name, n in counters.items():
        prompt = max(n(build_condition_a(t, policy="adr-0005", prompt_v2=True, environment_card=card).prompt)
                     for t in tasks)
        base = n(specs) + prompt + MESSAGE_OVERHEAD
        assistant_extra = assistant_tokens * (4 if n is len else 1)   # chars: about four characters a token
        out[name] = {"base_request": base, "trajectories": {}}
        for label in ("sweep", "crawler"):
            worst = None
            for task in tasks:
                turns = [n(a) + assistant_extra + n(c) + 2 * MESSAGE_OVERHEAD for a, c in runs[label, task.task_id]]
                # Pad to the full allowance with the trajectory's own mean turn; then come the turns without records.
                calls, mean = len(turns), round(statistics.mean(turns)) if turns else 0
                turns += [mean] * (cap - calls)
                total = _cumulative(base, turns, max_turns)
                if worst is None or total > worst["cumulative_input"]:
                    worst = {"task_id": task.task_id, "calls_executed": calls, "mean_turn": mean,
                             "cumulative_input": total, "last_request_input": base + sum(turns)}
            out[name]["trajectories"][label] = worst
        largest = max(n(page) for page in runs["largest_pages"])
        turn = n(_assistant_text("search_finance", {"query": "x" * 40, "cursor": "0" * 64})) + assistant_extra \
            + largest + 2 * MESSAGE_OVERHEAD
        out[name]["trajectories"]["largest_pages"] = {
            "largest_page": largest, "cumulative_input": _cumulative(base, [turn] * cap, max_turns),
            "last_request_input": base + turn * cap,
        }
    return out


def measure(root: Path, protocol: DatasetProtocol, counters: dict[str, Counter], formats: tuple[str, ...], *,
            with_runs: bool = True, assistant_tokens: int = 200) -> dict:
    worlds = {}
    for env_dir in world_dirs(root):
        entry = {"split": env_dir.parent.name, "records": len(load_visible_records(env_dir)), "formats": {}}
        for fmt in formats:
            entry["formats"][fmt] = {"prompts": prompt_sizes(env_dir, protocol, counters, fmt)}
            if with_runs:
                entry["formats"][fmt]["condition_a"] = run_tokens(env_dir, protocol, counters, fmt,
                                                                  assistant_tokens=assistant_tokens)
        worlds[env_dir.name] = entry
    return {"dataset": protocol.dataset, "counters": list(counters), "formats": list(formats),
            "assistant_tokens": assistant_tokens, "message_overhead": MESSAGE_OVERHEAD, "worlds": worlds,
            "summary": summarize(worlds, formats, list(counters), with_runs)}


def summarize(worlds: dict, formats, counters, with_runs: bool) -> dict:
    """Aggregates only (min / median / max over worlds), safe to publish for a confidential set."""
    def agg(values):
        return {"min": min(values), "median": round(statistics.median(values)), "max": max(values)} if values else None

    out = {"worlds": len(worlds), "records": agg([w["records"] for w in worlds.values()]), "formats": {}}
    for fmt in formats:
        f = {"prompts": {c: {k: agg([w["formats"][fmt]["prompts"][c][k] for w in worlds.values()]) for k in counters}
                         for c in "ABC"}}
        if with_runs:
            f["condition_a_cumulative_input"] = {
                k: {label: agg([w["formats"][fmt]["condition_a"][k]["trajectories"][label]["cumulative_input"]
                                for w in worlds.values()]) for label in ("sweep", "crawler", "largest_pages")}
                for k in counters}
            f["condition_a_last_request"] = {
                k: agg([w["formats"][fmt]["condition_a"][k]["trajectories"]["largest_pages"]["last_request_input"]
                        for w in worlds.values()]) for k in counters}
        out["formats"][fmt] = f
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Prompt sizes and Condition A token use (answer-blind, offline).")
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--dataset", default="v0.2")
    parser.add_argument("--counter", action="append", default=[], help="tiktoken:<encoding> or hf:<name>=<path>")
    parser.add_argument("--no-runs", action="store_true", help="prompt sizes only")
    parser.add_argument("--assistant-tokens", type=int, default=200)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--summary-only", action="store_true", help="print only the aggregate summary")
    args = parser.parse_args(argv)
    protocol = load_protocol(args.dataset)
    formats = tuple(dict.fromkeys(("json", protocol.record_format)))
    report = measure(args.root, protocol, load_counters(args.counter), formats, with_runs=not args.no_runs,
                     assistant_tokens=args.assistant_tokens)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"] if args.summary_only else report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
