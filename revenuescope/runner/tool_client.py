"""Multi-turn, tool-calling Chat Completions client (ADR-0006, D9) with an injectable transport.

One client serves A (tools, many turns) and B/C (no tools, one turn) for a model, so all three conditions share the
same inference profile. Tests and scripted runs inject a transport and make no network calls.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from time import perf_counter
from typing import Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener

from .chat_provider import _MAX_RESPONSE_BYTES, _NoRedirect
from .inference import InferenceProfile
from .mock import ProviderError, ProviderHTTPError, ProviderResponse, ProviderTimeout

Transport = Callable[[dict], dict]


@dataclass(frozen=True)
class ToolCall:
    call_id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class AssistantTurn:
    content: str | None
    tool_calls: tuple[ToolCall, ...] = ()
    finish_reason: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    elapsed_ms: int | None = None
    cost_usd: float | None = None
    reasoning: str | None = None
    message: dict = field(default_factory=dict)
    cached_input_tokens: int | None = None    # provider-reported prompt-cache reads, when the provider reports them
    reasoning_tokens: int | None = None       # provider-reported reasoning share of output_tokens, when reported
    response_id: str | None = None            # the provider's or gateway's ID for this generation, when reported
    served_by: str | None = None              # the gateway's report of the provider that served it, when reported


class ChatClient(Protocol):
    def complete(self, messages: list[dict], tools: list[dict] | None) -> AssistantTurn: ...


def generation_id(response: object) -> str | None:
    """The gateway's generation ID (for billing lookups) when reported, else the response ID."""
    for value in (_path(response, "provider_metadata", "gateway", "generationId"), _path(response, "id")):
        if isinstance(value, str) and value:
            return value
    return None


def _path(value: object, *keys: str) -> object:
    for key in keys:
        value = value.get(key) if isinstance(value, dict) else None
    return value


def _count(usage: object, name: str) -> int | None:
    value = usage.get(name) if isinstance(usage, dict) else None
    return value if type(value) is int and value >= 0 else None


def http_transport(endpoint: str, api_key: str, timeout_seconds: int) -> Transport:
    if not api_key or "\r" in api_key or "\n" in api_key:
        raise ValueError("A valid API key is required")
    opener = build_opener(_NoRedirect()).open

    def send(body: dict) -> dict:
        request = Request(
            endpoint, data=json.dumps(body, allow_nan=False).encode("utf-8"), method="POST",
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + api_key},
        )
        try:
            with opener(request, timeout=timeout_seconds) as response:
                payload = response.read(_MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            exc.close()
            raise ProviderHTTPError(exc.code) from None
        except TimeoutError:
            raise ProviderTimeout("Provider request timed out") from None
        except URLError as exc:
            if isinstance(exc.reason, TimeoutError):
                raise ProviderTimeout("Provider request timed out") from None
            raise ProviderError("Provider connection failed") from None
        except OSError:
            raise ProviderError("Provider connection failed") from None
        if len(payload) > _MAX_RESPONSE_BYTES:
            raise ProviderError("Provider response exceeds the transport size limit")
        try:
            return json.loads(payload)
        except ValueError:
            raise ProviderError("Provider returned an invalid response envelope") from None

    return send


class ChatCompletionsClient:
    """Calls one OpenAI-compatible endpoint with one fixed inference profile."""

    def __init__(
        self, profile: InferenceProfile, *, api_key: str | None = None, transport: Transport | None = None,
        return_reasoning: bool = False,
    ):
        self.profile = profile
        self.return_reasoning = return_reasoning
        if transport is None:
            transport = http_transport(profile.base_url + "/chat/completions", api_key or "", profile.request_timeout_seconds)
        self._transport = transport

    def request_body(self, messages: list[dict], tools: list[dict] | None) -> dict:
        p = self.profile
        body: dict = {"model": p.model_id, "messages": messages}
        if tools:
            body["tools"] = tools
            body["tool_choice"] = "auto"
        if p.provider == "vercel-gateway":
            body["max_completion_tokens"] = p.max_output_tokens
            body["providerOptions"] = {"gateway": {"only": [p.gateway_route], **(p.gateway_options or {})}}
        else:
            body["max_tokens"] = p.max_output_tokens
        if p.temperature is not None:
            body["temperature"] = p.temperature
        body.update(json.loads(json.dumps(p.extra_body)))
        return body

    def complete(self, messages: list[dict], tools: list[dict] | None) -> AssistantTurn:
        started = perf_counter()
        response = self._transport(self.request_body(messages, tools))
        elapsed = round((perf_counter() - started) * 1000)
        try:
            choice = response["choices"][0]
            message = choice["message"]
        except (TypeError, KeyError, IndexError):
            raise ProviderError("Provider returned an invalid response envelope") from None
        if not isinstance(message, dict):
            raise ProviderError("Provider returned an invalid response envelope")
        content = message.get("content")
        if content is not None and not isinstance(content, str):
            raise ProviderError("Provider returned non-text completion content")
        calls = []
        for index, raw in enumerate(message.get("tool_calls") or []):
            try:
                function = raw["function"]
                name = function["name"]
                arguments = function.get("arguments", "")
            except (TypeError, KeyError):
                raise ProviderError("Provider returned a malformed tool call") from None
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments, ensure_ascii=False)
            call_id = raw.get("id") if isinstance(raw.get("id"), str) and raw.get("id") else f"call_{index}"
            calls.append(ToolCall(call_id, name if isinstance(name, str) else "", arguments))
        reasoning = next((message[key] for key in ("reasoning_content", "reasoning")
                          if isinstance(message.get(key), str) and message[key]), None)
        history = {"role": "assistant", "content": content}
        if calls:
            history["tool_calls"] = [
                {"id": c.call_id, "type": "function", "function": {"name": c.name, "arguments": c.arguments}}
                for c in calls
            ]
        if self.return_reasoning and reasoning is not None:
            history["reasoning_content"] = reasoning
        usage = response.get("usage")
        cost = usage.get("cost") if isinstance(usage, dict) else None
        finish = choice.get("finish_reason")
        routing = _path(response, "provider_metadata", "gateway", "routing", "finalProvider")
        response_id = generation_id(response)
        return AssistantTurn(
            content=content, tool_calls=tuple(calls), finish_reason=finish if isinstance(finish, str) else None,
            input_tokens=_count(usage, "prompt_tokens"), output_tokens=_count(usage, "completion_tokens"),
            elapsed_ms=elapsed, cost_usd=cost if type(cost) in (int, float) and cost >= 0 else None,
            reasoning=reasoning, message=history,
            cached_input_tokens=_count(usage.get("prompt_tokens_details") if isinstance(usage, dict) else None,
                                       "cached_tokens"),
            reasoning_tokens=_count(usage.get("completion_tokens_details") if isinstance(usage, dict) else None,
                                    "reasoning_tokens"),
            response_id=response_id,
            served_by=routing if isinstance(routing, str) and routing else None,
        )


class SingleTurnProvider:
    """Adapts a ChatClient to the B/C ``Provider`` interface used by ``records.run_condition_attempt``."""

    def __init__(self, client: ChatClient):
        self._client = client
        self.turn: AssistantTurn | None = None
        self.messages: list[dict] = []

    def run(self, prompt: str) -> ProviderResponse:
        self.messages = [{"role": "user", "content": prompt}]
        self.turn = self._client.complete(self.messages, None)
        return ProviderResponse(
            self.turn.content or "", input_tokens=self.turn.input_tokens, output_tokens=self.turn.output_tokens,
            elapsed_ms=self.turn.elapsed_ms, cost_usd=self.turn.cost_usd, finish_reason=self.turn.finish_reason,
        )
