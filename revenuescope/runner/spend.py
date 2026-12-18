"""Pre-call spending guard (Phase 4, ADR-0007 A7): no request is sent unless its worst-case cost fits the budget.

Gateway budgets are soft caps (the request that crosses a limit still completes), so paid runs also pass every request
through a local ledger:

* **Before sending**, the request's worst-case cost is reserved: an upper bound on its input tokens priced at the
  highest input rate the provider can charge (uncached input or a cache write), plus the full output limit priced at
  the output rate (reasoning is billed as output and counted in the output limit), plus any fixed per-request fee.
  The request is refused with ``SpendLimitReached`` if that reservation, added to everything already committed and
  every reservation still open (concurrent requests, other processes), would exceed the run's limit or the model's
  share of it.
* **After a response**, the reservation is settled at the larger of the cost computed from the reported usage at the
  profile's prices and any cost the gateway reports. Missing usage settles at the full reservation.
* **After a failure**, a request the gateway rejected with an HTTP status that is never billed (400, 401, 402, 403,
  404, 409, 413, 422, 429) is settled at zero. A timeout, a connection failure or any other error may still have been
  billed upstream, so it settles at the full reservation. Every re-attempt is a new request with its own reservation.
* A reservation that is never settled (a crash) stays counted at its full amount.

The input bound is the UTF-8 byte length of the messages and tool definitions plus a fixed allowance for chat
formatting: byte-level tokenizers never produce more tokens than bytes, so the bound holds for every model, at the
price of over-reserving about threefold for English text. The ledger is a JSON-lines file under an exclusive file
lock, so concurrent threads and processes share one budget. It stores amounts and request sizes, never content.
"""

import fcntl
import json
import os
import threading
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from .inference import InferenceProfile
from .mock import ProviderError, ProviderHTTPError
from .tool_client import generation_id

FORMAT_ALLOWANCE_TOKENS = 2_000       # tool-definition rendering and system framing the provider adds
PER_MESSAGE_ALLOWANCE_TOKENS = 16     # role and separator tokens per message
NEVER_BILLED_STATUSES = frozenset({400, 401, 402, 403, 404, 409, 413, 422, 429})
LEDGER_SCHEMA = "revenuescope-spend-ledger-1"


class SpendLimitReached(ProviderError):
    """The next request's worst-case cost does not fit the remaining approved budget; nothing was sent."""


@dataclass(frozen=True)
class Prices:
    """USD per million tokens at the pinned provider, plus a fixed fee per billed request.

    ``long_context`` (optional) holds the prices that apply to a whole request from ``long_threshold`` prompt tokens.
    """
    input: float
    cached_input: float
    cache_write: float
    output: float
    per_request: float = 0.0
    long_threshold: int | None = None
    long_context: "Prices | None" = None

    @classmethod
    def from_profile(cls, profile: InferenceProfile, per_request: float = 0.0) -> "Prices":
        if profile.pricing is None:
            raise ValueError(f"Profile {profile.profile_id} has no pricing; a paid run needs the pinned provider's prices")
        base = {k: v for k, v in profile.pricing.items() if k != "long_context"}
        tier = profile.pricing.get("long_context")
        long_prices = None if tier is None else cls(
            **{k: v for k, v in tier.items() if k != "threshold"}, per_request=per_request)
        return cls(**base, per_request=per_request, long_threshold=None if tier is None else tier["threshold"],
                   long_context=long_prices)

    def at(self, prompt_tokens: int) -> "Prices":
        """The prices that apply to a request with this many prompt tokens."""
        if self.long_context is not None and prompt_tokens >= self.long_threshold:
            return self.long_context
        return self

    @property
    def max_input(self) -> float:
        return max(self.input, self.cache_write, self.cached_input)


def input_token_bound(body: dict) -> int:
    messages = body.get("messages") or []
    text = json.dumps([messages, body.get("tools") or []], ensure_ascii=False)
    return len(text.encode("utf-8")) + FORMAT_ALLOWANCE_TOKENS + PER_MESSAGE_ALLOWANCE_TOKENS * len(messages)


def output_limit(body: dict) -> int:
    value = body.get("max_completion_tokens", body.get("max_tokens"))
    if type(value) is not int or value < 1:
        raise ValueError("A guarded request must set its output limit")
    return value


def worst_case_usd(body: dict, prices: Prices) -> float:
    bound = input_token_bound(body)
    tier = prices.at(bound)
    return (bound * tier.max_input + output_limit(body) * tier.output) / 1e6 + tier.per_request


def _int(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None


def usage_cost_usd(response: dict, prices: Prices, *, caching: bool) -> float | None:
    """A conservative cost from reported usage, or None when the usage needed to price the request is missing.

    Uncached input is priced at the cache-write rate when caching is on and that rate is higher (chat completions do
    not always report cache writes separately). Reasoning tokens larger than the reported output are added on top,
    for providers that report them outside ``completion_tokens``.
    """
    usage = response.get("usage") if isinstance(response, dict) else None
    if not isinstance(usage, dict):
        return None
    prompt, completion = _int(usage.get("prompt_tokens")), _int(usage.get("completion_tokens"))
    if prompt is None or completion is None:
        return None
    details = usage.get("prompt_tokens_details") if isinstance(usage.get("prompt_tokens_details"), dict) else {}
    cached = min(_int(details.get("cached_tokens")) or 0, prompt)
    reasoning = _int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
                     if isinstance(usage.get("completion_tokens_details"), dict) else None) or 0
    output = completion + (reasoning if reasoning > completion else 0)
    tier = prices.at(prompt)
    uncached_rate = max(tier.input, tier.cache_write) if caching else tier.input
    return ((prompt - cached) * uncached_rate + cached * tier.cached_input + output * tier.output) / 1e6 \
        + tier.per_request


def reported_cost_usd(response: dict) -> float | None:
    usage = response.get("usage") if isinstance(response, dict) else None
    cost = usage.get("cost") if isinstance(usage, dict) else None
    return float(cost) if type(cost) in (int, float) and cost >= 0 else None


class SpendLedger:
    """A shared, file-locked budget: ``limit_usd`` overall, optionally ``scope_limits`` per model."""

    def __init__(self, path: Path, *, limit_usd: float, scope_limits: dict[str, float] | None = None):
        if not 0 < limit_usd < 1e6:
            raise ValueError("The spending limit must be a positive amount in USD")
        scope_limits = dict(scope_limits or {})
        if any(not 0 < v <= limit_usd for v in scope_limits.values()):
            raise ValueError("Each model's share must be positive and within the overall limit")
        self.path, self.limit_usd, self.scope_limits = Path(path), float(limit_usd), scope_limits
        self._thread_lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._locked() as handle:
            events = self._events(handle)
            header = {"event": "open", "schema": LEDGER_SCHEMA, "limit_usd": self.limit_usd,
                      "scope_limits": self.scope_limits}
            opened = [e for e in events if e["event"] == "open"]
            if opened and {k: opened[0][k] for k in header if k in opened[0]} != header:
                raise ValueError("This ledger was opened with a different limit; start a new ledger for a new approval")
            if not opened:
                self._append(handle, {**header, "at": _now()})

    @contextmanager
    def _locked(self):
        with self._thread_lock, self.path.open("a+", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            try:
                yield handle
            finally:
                fcntl.flock(handle, fcntl.LOCK_UN)

    @staticmethod
    def _events(handle) -> list[dict]:
        handle.seek(0)
        return [json.loads(line) for line in handle.read().splitlines() if line.strip()]

    @staticmethod
    def _append(handle, event: dict) -> None:
        handle.seek(0, os.SEEK_END)
        handle.write(json.dumps(event, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())

    @staticmethod
    def _state(events: list[dict]) -> dict:
        reserved, settled = {}, {}
        for e in events:
            if e["event"] == "reserve":
                reserved[e["id"]] = e
            elif e["event"] == "settle":
                settled[e["id"]] = e
        committed, open_, scopes = 0.0, 0.0, {}
        for rid, r in reserved.items():
            amount = settled[rid]["usd"] if rid in settled else r["usd"]
            if rid in settled:
                committed += amount
            else:
                open_ += amount
            scopes[r["scope"]] = scopes.get(r["scope"], 0.0) + amount
        return {"committed_usd": committed, "open_usd": open_, "by_scope_usd": scopes,
                "requests": len(reserved), "unsettled": len(reserved) - len(settled.keys() & reserved.keys())}

    def state(self) -> dict:
        with self._locked() as handle:
            return {"limit_usd": self.limit_usd, "scope_limits": self.scope_limits, **self._state(self._events(handle))}

    def reserve(self, scope: str, usd: float, meta: dict) -> str:
        with self._locked() as handle:
            state = self._state(self._events(handle))
            total = state["committed_usd"] + state["open_usd"] + usd
            scope_total = state["by_scope_usd"].get(scope, 0.0) + usd
            scope_limit = self.scope_limits.get(scope)
            if total > self.limit_usd or (scope_limit is not None and scope_total > scope_limit):
                raise SpendLimitReached(
                    f"Spending guard: a worst-case ${usd:.4f} request would bring {scope} to ${scope_total:.4f}"
                    f" and the run to ${total:.4f} (limits ${scope_limit if scope_limit is not None else self.limit_usd:.2f}"
                    f" and ${self.limit_usd:.2f}); nothing was sent")
            rid = uuid4().hex
            self._append(handle, {"event": "reserve", "id": rid, "scope": scope, "usd": usd, "at": _now(), **meta})
            return rid

    def settle(self, rid: str, usd: float, meta: dict) -> None:
        with self._locked() as handle:
            self._append(handle, {"event": "settle", "id": rid, "usd": usd, "at": _now(), **meta})


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GuardedTransport:
    """Wraps a transport so every request is reserved, sent, and settled in ``ledger`` under ``scope``."""

    def __init__(self, transport, ledger: SpendLedger, profile: InferenceProfile, *, per_request_usd: float = 0.0):
        self._transport, self.ledger, self.profile = transport, ledger, profile
        self.prices = Prices.from_profile(profile, per_request_usd)
        self.caching = bool(profile.gateway_options and profile.gateway_options.get("caching"))

    def __call__(self, body: dict) -> dict:
        if body.get("model") != self.profile.model_id:
            raise ValueError("The guarded request names a different model than its profile")
        reserve = worst_case_usd(body, self.prices)
        rid = self.ledger.reserve(self.profile.model_id, reserve, {
            "input_bound": input_token_bound(body), "output_limit": output_limit(body),
            "profile_sha256": self.profile.sha256})
        try:
            response = self._transport(body)
        except ProviderHTTPError as exc:
            billed = exc.status not in NEVER_BILLED_STATUSES
            self.ledger.settle(rid, reserve if billed else 0.0, {"outcome": f"http_{exc.status}"})
            raise
        except BaseException as exc:
            self.ledger.settle(rid, reserve, {"outcome": type(exc).__name__})
            raise
        computed = usage_cost_usd(response, self.prices, caching=self.caching)
        reported = reported_cost_usd(response)
        actual = reserve if computed is None else max(computed, reported or 0.0)
        usage = response.get("usage") if isinstance(response, dict) and isinstance(response.get("usage"), dict) else {}
        self.ledger.settle(rid, actual, {
            "outcome": "response", "computed_usd": computed, "reported_usd": reported,
            "prompt_tokens": _int(usage.get("prompt_tokens")), "completion_tokens": _int(usage.get("completion_tokens")),
            "response_id": generation_id(response)})
        return response
