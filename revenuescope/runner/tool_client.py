"""Multi-turn, tool-calling Chat Completions client (ADR-0006, D9) with an injectable transport.

One client serves A (tools, many turns) and B/C (no tools, one turn) for a model, so all three conditions share the
same inference profile. Tests and scripted runs inject a transport and make no network calls.
"""

import hashlib
import json
import re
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


# ADR-0007 A8.7: classification of structurally malformed tool calls, frozen before held-out execution.
TOOL_CALL_POLICY = "a8-tool-call-provenance-1"
MALFORMED_TOOL_CALL = "malformed_tool_call"          # the fixed error code written to the raw row
FUNCTION_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")    # the function-name rule of the chat-completions tool contract
# Rules that would confirm a malformed call as model-generated, from the response alone. None is adopted: no
# response field reliably shows who produced a malformed call. A rule may be added only by an approved amendment
# before held-out execution, never from outcomes.
MODEL_GENERATED_RULES: tuple = ()


def tool_call_defect(raw: object) -> str | None:
    """The structural defect of one ``tool_calls`` entry, or None when it is well formed. Missing, null, empty,
    non-string and rule-breaking function names are one class (A8.7). A well-formed name of a tool that does not
    exist is not a defect: the dispatcher charges it as ``unknown_tool`` (ADR-0006)."""
    if not isinstance(raw, dict):
        return "entry_not_object"
    if "function" not in raw:
        return "function_missing"
    function = raw["function"]
    if not isinstance(function, dict):
        return "function_not_object"
    if "name" not in function:
        return "name_missing"
    name = function["name"]
    if name is None:
        return "name_null"
    if not isinstance(name, str):
        return "name_not_string"
    if name == "":
        return "name_empty"
    if not FUNCTION_NAME.fullmatch(name):
        return "name_invalid"
    return None


class MalformedToolCall(ProviderError):
    """A response with at least one structurally malformed tool call (ADR-0007 A8.7).

    Its provenance cannot be established from the response, so the attempt ends as an ambiguous infrastructure
    failure (status ``provider_error``; one D10 re-attempt). The message carries fixed defect codes only; the minimum
    evidence (the malformed entries and response metadata) is in ``evidence`` and goes to the controlled-access
    transcript, never to the raw row or to logs."""

    def __init__(self, defects: list[str], evidence: dict):
        super().__init__(f"{MALFORMED_TOOL_CALL}: {', '.join(sorted(set(defects)))}")
        self.defects = defects
        self.evidence = evidence


def classify_malformed(evidence: dict) -> str:
    """``model_generated`` only if a frozen confirmation rule applies; otherwise ``ambiguous_infrastructure``."""
    return "model_generated" if any(rule(evidence) for rule in MODEL_GENERATED_RULES) else "ambiguous_infrastructure"


def _entry_sha256(entry: object) -> str:
    # ASCII escapes: any text, including an unpaired surrogate, hashes without an encoding error (A9)
    return hashlib.sha256(json.dumps(entry, sort_keys=True, ensure_ascii=True, default=str).encode("ascii")).hexdigest()


EVIDENCE_ENTRY_LIMIT = 4096     # characters of one stored malformed entry (A9: bounded restricted evidence)


def _bounded(entry: object) -> object:
    text = json.dumps(entry, sort_keys=True, ensure_ascii=True, default=str)
    if len(text) <= EVIDENCE_ENTRY_LIMIT:
        return entry
    return {"truncated": True, "length": len(text), "prefix": text[:EVIDENCE_ENTRY_LIMIT // 4]}


# Provider failure messages that are fixed strings and may reach a raw row unchanged (A9, H4).
FIXED_ERRORS = frozenset({
    "Provider request timed out", "Provider connection failed", "Provider response exceeds the transport size limit",
    "Provider returned an invalid response envelope", "Provider returned non-text completion content",
    "Provider returned text that is not valid Unicode", "Simulated provider has no further responses",
    "Simulated provider error",
})
_HTTP_STATUS = re.compile(r"Provider HTTP status [0-9]{3}")


def sanitized_error(exc: BaseException) -> str:
    """The report-facing error code for a provider failure: a fixed message, an HTTP status or a malformed-call code;
    otherwise only the exception class. Free text from a provider, adapter or transport is never written (A9)."""
    message = str(exc)
    if isinstance(exc, MalformedToolCall) or message in FIXED_ERRORS or _HTTP_STATUS.fullmatch(message):
        return message
    if isinstance(exc, ProviderHTTPError):
        return f"Provider HTTP status {exc.status}"
    return f"provider_error: {type(exc).__name__}"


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
        try:            # A9: text that is not valid Unicode (an unpaired surrogate) is an invalid envelope, never a crash
            json.dumps(response, ensure_ascii=False, default=str).encode("utf-8")
        except UnicodeEncodeError:
            raise ProviderError("Provider returned text that is not valid Unicode") from None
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
        raw_calls = message.get("tool_calls")
        if raw_calls is None:
            raw_calls = []
        elif not isinstance(raw_calls, list):      # A9: falsey non-lists (0, "", {}, False) too, not just truthy ones
            raise ProviderError("Provider returned an invalid response envelope")
        reasoning = next((message[key] for key in ("reasoning_content", "reasoning")
                          if isinstance(message.get(key), str) and message[key]), None)
        defects = [(index, d) for index, raw in enumerate(raw_calls) if (d := tool_call_defect(raw)) is not None]
        if defects:
            raise MalformedToolCall([d for _, d in defects], self._evidence(response, choice, raw_calls, defects,
                                                                           content, reasoning))
        calls = []
        for index, raw in enumerate(raw_calls):
            function = raw["function"]
            arguments = function.get("arguments", "")
            if not isinstance(arguments, str):
                arguments = json.dumps(arguments, ensure_ascii=False)
            call_id = raw.get("id") if isinstance(raw.get("id"), str) and raw.get("id") else f"call_{index}"
            calls.append(ToolCall(call_id, function["name"], arguments))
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


    @staticmethod
    def _evidence(response: dict, choice: dict, raw_calls: list, defects: list, content, reasoning) -> dict:
        """The minimum evidence for investigating a malformed tool call (A8.7, P1): the malformed entries themselves,
        their hashes, and response metadata. Content and reasoning are recorded by length only."""
        usage = response.get("usage")
        evidence = {
            "policy": TOOL_CALL_POLICY,
            "defects": [{"index": i, "defect": d, "entry_sha256": _entry_sha256(raw_calls[i]),
                         "entry": _bounded(raw_calls[i])} for i, d in defects],
            "tool_call_count": len(raw_calls),
            "finish_reason": choice.get("finish_reason") if isinstance(choice.get("finish_reason"), str) else None,
            "input_tokens": _count(usage, "prompt_tokens"), "output_tokens": _count(usage, "completion_tokens"),
            "reasoning_tokens": _count(usage.get("completion_tokens_details") if isinstance(usage, dict) else None,
                                       "reasoning_tokens"),
            "response_id": generation_id(response),
            "served_by": (lambda v: v if isinstance(v, str) and len(v) <= 64 else None)(
                _path(response, "provider_metadata", "gateway", "routing", "finalProvider")),
            "content_chars": len(content) if isinstance(content, str) else 0,
            "reasoning_chars": len(reasoning) if isinstance(reasoning, str) else 0,
        }
        evidence["classification"] = classify_malformed(evidence)
        return evidence


def failure_record(exc: ProviderError, *, turn: int) -> dict:
    """What the transcript keeps about a turn that failed at the provider (A8.7 P1 and review item U4): fixed codes and
    metadata, plus the malformed entries for a malformed tool call. Never the request, credentials or other content."""
    record = {"turn": turn, "error_class": type(exc).__name__, "http_status": getattr(exc, "status", None)}
    if isinstance(exc, MalformedToolCall):
        record.update(kind=MALFORMED_TOOL_CALL, **exc.evidence)
    else:
        record["kind"] = "provider_error"
    return record


def answer_text(content: str | None) -> str:
    """The raw answer a B/C row records for a completion's content (A11, I4: the one convention producer and verifier
    share). A null completion is recorded as the empty string, an eligible terminal model outcome, never dropped."""
    return content if isinstance(content, str) else ""


class SingleTurnProvider:
    """Adapts a ChatClient to the B/C ``Provider`` interface used by ``records.run_condition_attempt``."""

    def __init__(self, client: ChatClient):
        self._client = client
        self.turn: AssistantTurn | None = None
        self.messages: list[dict] = []
        self.failure: dict | None = None

    def run(self, prompt: str) -> ProviderResponse:
        self.messages = [{"role": "user", "content": prompt}]
        try:
            self.turn = self._client.complete(self.messages, None)
        except ProviderError as exc:
            self.failure = failure_record(exc, turn=0)
            raise
        return ProviderResponse(
            answer_text(self.turn.content), input_tokens=self.turn.input_tokens, output_tokens=self.turn.output_tokens,
            elapsed_ms=self.turn.elapsed_ms, cost_usd=self.turn.cost_usd, finish_reason=self.turn.finish_reason,
        )
