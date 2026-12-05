"""Single-request chat-completions transport for B/C."""

import json
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from .mock import ProviderError, ProviderResponse, ProviderTimeout


_MAX_RESPONSE_BYTES = 4 * 1024 * 1024
VERCEL_GATEWAY_URL = "https://ai-gateway.vercel.sh/v1"


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _token_count(usage: object, field: str) -> int | None:
    if not isinstance(usage, dict):
        return None
    value = usage.get(field)
    return value if type(value) is int and value >= 0 else None


class ChatCompletionsProvider:
    """Send one bounded request to an explicitly selected HTTPS endpoint."""

    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model_id: str,
        max_output_tokens: int,
        timeout_seconds: int,
        json_object: bool = False,
        gateway_route: str | None = None,
    ):
        url = urlsplit(base_url)
        if (
            url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.query or url.fragment
        ):
            raise ValueError("Use a credential-free HTTPS base URL")
        if not api_key or not model_id or "\r" in api_key or "\n" in api_key:
            raise ValueError("A model ID and valid authentication token are required")
        if any(type(value) is not int or value <= 0 for value in (max_output_tokens, timeout_seconds)):
            raise ValueError("Provider request limits must be positive integers")
        if type(json_object) is not bool:
            raise ValueError("JSON object mode must be explicitly enabled or disabled")
        if gateway_route is not None and (
            base_url.rstrip("/") != VERCEL_GATEWAY_URL
            or not isinstance(gateway_route, str) or not gateway_route
            or model_id.partition("/")[0] != gateway_route
        ):
            raise ValueError("Use Vercel's Gateway URL and a matching provider route")
        self._endpoint = base_url.rstrip("/") + "/chat/completions"
        self._api_key = api_key
        self._model_id = model_id
        self._max_output_tokens = max_output_tokens
        self._timeout_seconds = timeout_seconds
        self._json_object = json_object
        self._gateway_route = gateway_route
        self._open = build_opener(_NoRedirect()).open

    def run(self, prompt: str) -> ProviderResponse:
        payload = {
            "model": self._model_id,
            "messages": [{"role": "user", "content": prompt}],
        }
        if self._gateway_route is None:
            payload.update(max_tokens=self._max_output_tokens, temperature=0)
        else:
            payload.update(
                max_completion_tokens=self._max_output_tokens,
                providerOptions={"gateway": {"only": [self._gateway_route]}},
            )
        if self._json_object:
            payload["response_format"] = {"type": "json_object"}
        request = Request(
            self._endpoint,
            data=json.dumps(payload, allow_nan=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self._api_key},
            method="POST",
        )
        started = perf_counter()
        try:
            with self._open(request, timeout=self._timeout_seconds) as body:
                payload = body.read(_MAX_RESPONSE_BYTES + 1)
        except HTTPError as exc:
            exc.close()
            raise ProviderError(f"Provider HTTP status {exc.code}") from None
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
            response = json.loads(payload)
            choice = response["choices"][0]
            content = choice["message"]["content"]
        except (TypeError, ValueError, KeyError, IndexError):
            raise ProviderError("Provider returned an invalid response envelope") from None
        if content is None:
            content = ""
        if not isinstance(content, str):
            raise ProviderError("Provider returned non-text completion content")
        usage = response.get("usage")
        finish_reason = choice.get("finish_reason")
        return ProviderResponse(
            content,
            input_tokens=_token_count(usage, "prompt_tokens"),
            output_tokens=_token_count(usage, "completion_tokens"),
            elapsed_ms=round((perf_counter() - started) * 1000),
            cost_usd=None,
            finish_reason=finish_reason if isinstance(finish_reason, str) else None,
        )
