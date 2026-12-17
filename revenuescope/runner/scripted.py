"""Deterministic scripted chat clients for offline runs: no network, no model and no answer keys.

A ``ScriptedClient`` plays a list of steps. A step is either fixed (``Step``) or a function of the conversation so far,
which lets a scripted agent read tool results and decide what to do next. The client records every request it
receives, so tests can check exactly what a model would have seen.
"""

import json
from collections.abc import Callable
from copy import deepcopy
from dataclasses import dataclass

from .mock import ProviderError
from .tool_client import AssistantTurn, ToolCall


@dataclass(frozen=True)
class Step:
    content: str | None = None
    calls: tuple = ()  # (tool_name, arguments) pairs; arguments are a dict or raw JSON text
    finish_reason: str | None = None
    input_tokens: int | None = 100
    output_tokens: int | None = 20
    cost_usd: float | None = None
    reasoning: str | None = None


StepSource = Step | Callable[[list[dict]], Step]


class ScriptedClient:
    def __init__(self, steps: list[StepSource]):
        self._steps = list(steps)
        self.requests: list[dict] = []

    def complete(self, messages: list[dict], tools: list[dict] | None) -> AssistantTurn:
        self.requests.append({"messages": deepcopy(messages), "tools": deepcopy(tools)})
        if not self._steps:
            raise ProviderError("The scripted client has no further steps")
        step = self._steps.pop(0)
        if callable(step):
            step = step(deepcopy(messages))
        turn = len(self.requests) - 1
        calls = tuple(
            ToolCall(f"call_{turn}_{i}", name, args if isinstance(args, str) else json.dumps(args, ensure_ascii=False))
            for i, (name, args) in enumerate(step.calls)
        )
        message = {"role": "assistant", "content": step.content}
        if calls:
            message["tool_calls"] = [
                {"id": c.call_id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                for c in calls
            ]
        return AssistantTurn(
            content=step.content, tool_calls=calls,
            finish_reason=step.finish_reason or ("tool_calls" if calls else "stop"),
            input_tokens=step.input_tokens, output_tokens=step.output_tokens, elapsed_ms=0,
            cost_usd=step.cost_usd, reasoning=step.reasoning, message=message,
        )


def tool_results(messages: list[dict]) -> list[dict]:
    """Parsed tool results in conversation order (a helper for reactive scripted agents)."""
    return [json.loads(m["content"]) for m in messages if m.get("role") == "tool"]


def returned_records(messages: list[dict]) -> dict[str, dict]:
    """Every record the tools have returned so far, by record ID."""
    found = {}
    for result in tool_results(messages):
        for record in result.get("records") or []:
            found[record["record_id"]] = record
        if isinstance(result.get("record"), dict):
            found[result["record"]["record_id"]] = result["record"]
    return found
