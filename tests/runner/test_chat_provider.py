import io
import json
from urllib.error import HTTPError

import pytest

from revenuescope.runner.chat_provider import ChatCompletionsProvider
from revenuescope.runner.conditions import PublicTask, build_condition_b
from revenuescope.runner.records import run_condition_attempt
from revenuescope.runner.attempt_store import next_attempt_index


def _provider(**overrides):
    options = {
        "base_url": "https://provider.example/v1",
        "api_key": "fake-key",
        "model_id": "provider/model",
        "max_output_tokens": 256,
        "timeout_seconds": 12,
        **overrides,
    }
    return ChatCompletionsProvider(**options)


PREPARED = build_condition_b(PublicTask("world", "t1", "pair", "Select records."), [])


def test_transport_sends_one_request_and_records_usage(monkeypatch):
    provider = _provider()
    answer = '{"included_record_ids":[],"total_usd_cents":0,"evidence_record_ids":[],"task_relevant_relationships":[]}'
    calls = []

    def transport(request, *, timeout):
        calls.append((request, timeout))
        return io.BytesIO(json.dumps({
            "choices": [{"message": {"content": answer}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 42, "completion_tokens": 10},
        }).encode("utf-8"))

    monkeypatch.setattr(provider, "_open", transport)
    row = run_condition_attempt(provider, PREPARED, batch_id="lab", model_id="provider/model")
    (request, timeout), = calls
    assert request.full_url == "https://provider.example/v1/chat/completions"
    assert request.get_header("Authorization") == "Bearer fake-key"
    assert timeout == 12
    assert json.loads(request.data) == {
        "model": "provider/model", "messages": [{"role": "user", "content": PREPARED.prompt}],
        "max_tokens": 256, "temperature": 0,
    }
    assert row["status"] == "completed" and row["submission_raw"] == answer
    assert row["usage"]["input_tokens"] == 42
    assert row["usage"]["output_tokens"] == 10
    assert row["usage"]["cost_usd"] is None
    assert row["usage"]["finish_reason"] == "stop"
    assert "fake-key" not in json.dumps(row)


def test_gateway_pins_route_and_completion_cap_without_temperature(monkeypatch):
    provider = _provider(
        base_url="https://ai-gateway.vercel.sh/v1",
        model_id="openai/gpt-5-mini",
        gateway_route="openai",
    )
    requests = []

    def transport(request, *, timeout):
        requests.append(json.loads(request.data))
        return io.BytesIO(b'{"choices":[{"message":{"content":"{}"},"finish_reason":"stop"}]}')

    monkeypatch.setattr(provider, "_open", transport)
    provider.run("prompt")
    assert requests == [{
        "model": "openai/gpt-5-mini", "messages": [{"role": "user", "content": "prompt"}],
        "max_completion_tokens": 256, "providerOptions": {"gateway": {"only": ["openai"]}},
    }]
    with pytest.raises(ValueError, match="Gateway URL"):
        _provider(model_id="openai/gpt-5-mini", gateway_route="openai")


def test_http_errors_do_not_expose_response_body(monkeypatch):
    provider = _provider()

    def transport(request, *, timeout):
        raise HTTPError(request.full_url, 429, "Rate limit", None, io.BytesIO(b"fake-key"))

    monkeypatch.setattr(provider, "_open", transport)
    row = run_condition_attempt(provider, PREPARED, batch_id="lab", model_id="provider/model")
    assert row["status"] == "provider_error"
    assert row["error"] == "Provider HTTP status 429"
    assert row["usage"]["cost_usd"] is None
    assert "fake-key" not in json.dumps(row)


def test_transport_timeout_is_infrastructure_missing(monkeypatch):
    provider = _provider()

    def transport(request, *, timeout):
        raise TimeoutError()

    monkeypatch.setattr(provider, "_open", transport)
    row = run_condition_attempt(provider, PREPARED, batch_id="lab", model_id="provider/model")
    assert row["status"] == "provider_error"
    assert row["error"] == "Provider request timed out"
    assert row["submission_raw"] is None
    assert row["usage"]["elapsed_ms"] is not None
    assert next_attempt_index([row], max_provider_retries=0) is None
    assert next_attempt_index([row], max_provider_retries=1) == 1


def test_truncated_answer_retains_raw_text_but_cannot_be_accepted(monkeypatch):
    provider = _provider()
    payload = {"choices": [{"message": {"content": "{}"}, "finish_reason": "length"}]}
    monkeypatch.setattr(provider, "_open", lambda request, timeout: io.BytesIO(
        json.dumps(payload).encode("utf-8")
    ))
    row = run_condition_attempt(provider, PREPARED, batch_id="lab", model_id="provider/model")
    assert row["status"] == "invalid_output"
    assert row["submission_raw"] == "{}" and row["submission_parsed"] is None
    assert row["usage"]["finish_reason"] == "length"


def test_fenced_json_is_preserved_and_rejected_under_strict_transport(monkeypatch):
    provider = _provider()
    answer = ('```json\n{"included_record_ids":[],"total_usd_cents":0,'
              '"evidence_record_ids":[],"task_relevant_relationships":[]}\n```')
    payload = {"choices": [{"message": {"content": answer}, "finish_reason": "stop"}]}
    monkeypatch.setattr(provider, "_open", lambda request, timeout: io.BytesIO(
        json.dumps(payload).encode("utf-8")
    ))
    row = run_condition_attempt(provider, PREPARED, batch_id="lab", model_id="provider/model")
    assert row["status"] == "invalid_output"
    assert row["submission_raw"] == answer
    assert row["submission_parsed"] is None
    assert row["usage"]["finish_reason"] == "stop"


def test_json_mode_is_opt_in_and_does_not_fall_back(monkeypatch):
    provider = _provider(json_object=True)
    requests = []

    def transport(request, *, timeout):
        requests.append(json.loads(request.data))
        raise HTTPError(request.full_url, 400, "Unsupported", None, io.BytesIO())

    monkeypatch.setattr(provider, "_open", transport)
    row = run_condition_attempt(provider, PREPARED, batch_id="test", model_id="provider/model")
    assert len(requests) == 1 and requests[0]["response_format"] == {"type": "json_object"}
    assert row["status"] == "provider_error"
    assert row["submission_parsed"] is None


@pytest.mark.parametrize("base_url", [
    "http://provider.example/v1",
    "https://user:password@provider.example/v1",
    "https://provider.example/v1?key=not-allowed",
])
def test_transport_rejects_insecure_or_credential_bearing_urls(base_url):
    with pytest.raises(ValueError, match="credential-free HTTPS"):
        _provider(base_url=base_url)
