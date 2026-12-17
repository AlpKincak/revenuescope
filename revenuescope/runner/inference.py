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

The v0.2 fields are left out of ``to_dict`` while unset, so every earlier profile keeps its hash.
Profiles are chosen from dev and pilot calibration only, never by inspecting evaluation-task outputs. The profile
stores no credential; the API key is supplied separately at run time.
"""

import hashlib
import json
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
            if self.base_url != VERCEL_GATEWAY_URL or not self.gateway_route or self.model_id.partition("/")[0] != self.gateway_route:
                raise ValueError("Vercel Gateway profiles need the Gateway URL and a route matching the model prefix")
        elif self.gateway_route is not None:
            raise ValueError("gateway_route applies only to vercel-gateway profiles")

    def to_dict(self) -> dict:
        data = asdict(self)
        for name in (*_OPTIONAL_LIMITS, "prompt_tokenizer"):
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
    def sha256(self) -> str:
        return hashlib.sha256(json.dumps(self.to_dict(), sort_keys=True).encode("utf-8")).hexdigest()
