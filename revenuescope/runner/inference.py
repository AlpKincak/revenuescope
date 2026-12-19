"""Per-model inference profiles (ADR-0006, D16).

A profile fixes everything about how one model is called: endpoint, provider protocol, temperature, reasoning
settings, output limit, token and time limits. The same profile is used for that model in conditions A, B and C.

Token limits (ADR-0007, A3, keeps them apart):

* ``max_output_tokens``: per request, output including any reasoning tokens;
* ``context_window_tokens`` (v0.2): the model's per-request context window, declared so a plan can check that the
  largest prompt plus ``max_output_tokens`` fits before anything runs;
* ``cumulative_input_token_cap`` (v0.2): input tokens summed over all requests of one Condition A run;
* ``cumulative_token_cap``: input plus output tokens summed over one Condition A run (ADR-0006);
* ``prompt_tokenizer`` (v0.2): the name of a tokenizer measured in ``datasets/v0.2/protocol.json`` that matches the
  model's own, or unset when the model's tokenizer is not public (the plan check then adds a margin).

Provider pinning and prices (Phase 4, ADR-0007 A7):

* ``gateway_route``: the one Vercel AI Gateway provider allowed to serve the model (``providerOptions.gateway.only``),
  so neither another provider nor another model can substitute. It may differ from the model's creator, for an
  open-weight model served by a host such as ``fireworks``.
* ``gateway_options``: the only other gateway routing options a profile may set: ``caching`` (``"auto"``),
  ``zeroDataRetention`` and ``disallowPromptTraining``. Fallback lists, ordering and sorting are refused.
* ``pricing``: the pinned provider's list prices in USD per million tokens (``input``, ``cached_input``,
  ``cache_write``, ``output``), and optionally a ``long_context`` tier that applies from ``threshold`` prompt tokens,
  used by the pre-call spending guard (``spend.py``). Reasoning is billed as output.

The v0.2 and Phase 4 fields are left out of ``to_dict`` while unset, so every earlier profile keeps its hash.
Profiles are chosen from dev and pilot calibration only, never by inspecting evaluation-task outputs. The profile
stores no credential; the API key is supplied separately at run time.
"""

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from urllib.parse import urlsplit

VERCEL_GATEWAY_URL = "https://ai-gateway.vercel.sh/v1"
PROVIDERS = ("openai-compatible", "vercel-gateway")
# Request fields the harness controls. A profile's extra_body may not override them.
RESERVED_REQUEST_FIELDS = frozenset({
    "model", "messages", "tools", "tool_choice", "max_tokens", "max_completion_tokens", "temperature",
    "stream", "n", "response_format", "providerOptions", "parallel_tool_calls",
})


def validate_base_url(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("The model base URL must be a string")
    parts = urlsplit(value)
    if (
        parts.scheme != "https" or not parts.hostname or parts.username or parts.password
        or parts.query or parts.fragment
    ):
        raise ValueError("The model base URL must be an https:// URL without credentials, query or fragment")
    return value.rstrip("/")


_OPTIONAL_LIMITS = ("cumulative_input_token_cap", "context_window_tokens")
_OPTIONAL_FIELDS = (*_OPTIONAL_LIMITS, "prompt_tokenizer", "gateway_options", "pricing")
_ROUTE = re.compile(r"[a-z][A-Za-z0-9-]{0,63}")
GATEWAY_OPTIONS = {"caching": ("auto",), "zeroDataRetention": (True, False), "disallowPromptTraining": (True, False)}
PRICE_FIELDS = ("input", "cached_input", "cache_write", "output")


def _prices_ok(prices: object) -> bool:
    return (isinstance(prices, dict) and set(prices) == set(PRICE_FIELDS)
            and all(type(v) in (int, float) and 0 <= v < 1000 for v in prices.values()))


def _valid_pricing(pricing: object) -> bool:
    if not isinstance(pricing, dict):
        return False
    base = {k: v for k, v in pricing.items() if k != "long_context"}
    tier = pricing.get("long_context")
    return _prices_ok(base) and (tier is None or (
        isinstance(tier, dict) and type(tier.get("threshold")) is int and tier["threshold"] > 0
        and _prices_ok({k: v for k, v in tier.items() if k != "threshold"})))


@dataclass(frozen=True)
class InferenceProfile:
    profile_id: str
    model_id: str
    provider: str
    base_url: str
    max_output_tokens: int
    temperature: float | None = 0
    extra_body: dict = field(default_factory=dict)
    request_timeout_seconds: int = 60
    run_timeout_seconds: int = 900
    cumulative_token_cap: int = 400_000
    gateway_route: str | None = None
    selection_note: str = ""
    cumulative_input_token_cap: int | None = None
    context_window_tokens: int | None = None
    prompt_tokenizer: str | None = None
    gateway_options: dict | None = None
    pricing: dict | None = None

    def __post_init__(self):
        if not isinstance(self.profile_id, str) or not self.profile_id or not isinstance(self.model_id, str) or not self.model_id:
            raise ValueError("A profile needs a profile_id and a model_id")
        if self.provider not in PROVIDERS:
            raise ValueError(f"Unknown provider protocol: {self.provider!r}")
        object.__setattr__(self, "base_url", validate_base_url(self.base_url))
        for name in ("max_output_tokens", "request_timeout_seconds", "run_timeout_seconds", "cumulative_token_cap",
                     *_OPTIONAL_LIMITS):
            value = getattr(self, name)
            if name in _OPTIONAL_LIMITS and value is None:
                continue
            if type(value) is not int or value < 1:
                raise ValueError(f"{name} must be a positive integer")
        if self.prompt_tokenizer is not None and (not isinstance(self.prompt_tokenizer, str) or not self.prompt_tokenizer):
            raise ValueError("prompt_tokenizer must be a non-empty string or null")
        if self.temperature is not None and (
            type(self.temperature) not in (int, float) or not 0 <= self.temperature <= 2
        ):
            raise ValueError("temperature must be null or between 0 and 2")
        if not isinstance(self.extra_body, dict) or set(self.extra_body) & RESERVED_REQUEST_FIELDS:
            raise ValueError("extra_body must be an object that does not override harness-controlled fields")
        json.dumps(self.extra_body, allow_nan=False)
        if self.provider == "vercel-gateway":
            if (
                self.base_url != VERCEL_GATEWAY_URL or not isinstance(self.gateway_route, str)
                or not _ROUTE.fullmatch(self.gateway_route) or "/" not in self.model_id
            ):
                raise ValueError("Vercel Gateway profiles need the Gateway URL, a creator/model ID and one provider route")
        elif self.gateway_route is not None or self.gateway_options is not None:
            raise ValueError("gateway_route and gateway_options apply only to vercel-gateway profiles")
        if self.gateway_options is not None and (
            not isinstance(self.gateway_options, dict) or not self.gateway_options
            or any(key not in GATEWAY_OPTIONS or value not in GATEWAY_OPTIONS[key] or type(value) is not
                   type(GATEWAY_OPTIONS[key][0]) for key, value in self.gateway_options.items())
        ):
            raise ValueError(f"gateway_options may set only {sorted(GATEWAY_OPTIONS)} (no fallbacks, order or sort)")
        if self.pricing is not None and not _valid_pricing(self.pricing):
            raise ValueError(f"pricing needs exactly {list(PRICE_FIELDS)} in USD per million tokens, and optionally "
                             "long_context with a threshold (prompt tokens) and the same four prices")

    def to_dict(self) -> dict:
        data = asdict(self)
        for name in _OPTIONAL_FIELDS:
            if data[name] is None:
                del data[name]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "InferenceProfile":
        unknown = set(data) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"Unknown profile fields: {sorted(unknown)}")
        return cls(**data)

    @property
    def simulated(self) -> bool:
        """True only for an endpoint under the reserved ``.invalid`` domain (RFC 2606), which no real provider can
        serve. Every other profile is treated as paid (ADR-0007 A9)."""
        host = (urlsplit(self.base_url).hostname or "").lower()
        return host == "invalid" or host.endswith(".invalid")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True).encode("utf-8")).hexdigest()
