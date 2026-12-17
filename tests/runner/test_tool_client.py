"""Inference profiles and the tool-calling Chat Completions client, with an injected transport (no network)."""

import pytest

from revenuescope.runner.inference import VERCEL_GATEWAY_URL, InferenceProfile
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.tool_client import ChatCompletionsClient, SingleTurnProvider

BASE = dict(profile_id="p1", model_id="vendor/model-x", provider="openai-compatible",
            base_url="https://models.example/v1/", max_output_tokens=4096)


def response(message, finish="stop", usage=None):
    return {"choices": [{"message": message, "finish_reason": finish}],
            "usage": usage or {"prompt_tokens": 11, "completion_tokens": 7}}


def client(transport, **profile):
    return ChatCompletionsClient(InferenceProfile(**{**BASE, **profile}), transport=transport)


def test_profile_validation_and_hash():
    profile = InferenceProfile(**BASE)
    assert profile.base_url == "https://models.example/v1" and len(profile.sha256) == 64
    assert InferenceProfile.from_dict(profile.to_dict()) == profile
    bad = [dict(provider="magic"), dict(base_url="http://x.example/v1"), dict(base_url="https://u:p@x.example/v1"),
           dict(max_output_tokens=0), dict(temperature=3), dict(extra_body={"messages": []}),
           dict(extra_body={"temperature": 1}), dict(gateway_route="vendor")]
    for change in bad:
        with pytest.raises(ValueError):
            InferenceProfile(**{**BASE, **change})
    with pytest.raises(ValueError):
        InferenceProfile.from_dict({**BASE, "api_key": "secret"})
    gateway = InferenceProfile(**{**BASE, "provider": "vercel-gateway", "base_url": VERCEL_GATEWAY_URL,
                                  "gateway_route": "vendor", "temperature": None})
    assert gateway.gateway_route == "vendor"


def test_request_bodies_follow_the_profile():
    sent = []
    c = client(lambda body: sent.append(body) or response({"content": "hi"}), extra_body={"reasoning_effort": "low"})
    c.complete([{"role": "user", "content": "q"}], [{"type": "function", "function": {"name": "t"}}])
    assert sent[0] == {"model": "vendor/model-x", "messages": [{"role": "user", "content": "q"}],
                       "tools": [{"type": "function", "function": {"name": "t"}}], "tool_choice": "auto",
                       "max_tokens": 4096, "temperature": 0, "reasoning_effort": "low"}
    c.complete([{"role": "user", "content": "q"}], None)
    assert "tools" not in sent[1] and "tool_choice" not in sent[1]
    g = ChatCompletionsClient(InferenceProfile(**{**BASE, "provider": "vercel-gateway", "base_url": VERCEL_GATEWAY_URL,
                                                  "gateway_route": "vendor", "temperature": None}),
                              transport=lambda body: sent.append(body) or response({"content": ""}))
    g.complete([{"role": "user", "content": "q"}], None)
    assert sent[2]["max_completion_tokens"] == 4096 and sent[2]["providerOptions"] == {"gateway": {"only": ["vendor"]}}
    assert "temperature" not in sent[2] and "max_tokens" not in sent[2]


def test_tool_calls_usage_and_reasoning_are_parsed():
    message = {"role": "assistant", "content": None, "reasoning_content": "plan",
               "tool_calls": [{"id": "a1", "type": "function", "function": {"name": "search_crm", "arguments": '{"query":"x"}'}},
                              {"type": "function", "function": {"name": "get_record", "arguments": {"app": "crm", "record_id": "crm:a"}}}]}
    turn = client(lambda body: response(message, "tool_calls", {"prompt_tokens": 5, "completion_tokens": 3, "cost": 0.002})).complete([], [])
    assert [(c.call_id, c.name) for c in turn.tool_calls] == [("a1", "search_crm"), ("call_1", "get_record")]
    assert turn.tool_calls[1].arguments == '{"app": "crm", "record_id": "crm:a"}'
    assert (turn.input_tokens, turn.output_tokens, turn.cost_usd, turn.reasoning) == (5, 3, 0.002, "plan")
    assert "reasoning_content" not in turn.message                       # not fed back unless the provider needs it
    keep = ChatCompletionsClient(InferenceProfile(**BASE), transport=lambda body: response(message, "tool_calls"),
                                 return_reasoning=True).complete([], [])
    assert keep.message["reasoning_content"] == "plan"


def test_malformed_envelopes_are_provider_errors():
    for bad in ({}, {"choices": []}, {"choices": [{"message": "x"}]}, {"choices": [{"message": {"content": 5}}]},
                {"choices": [{"message": {"content": None, "tool_calls": [{"function": None}]}}]}):
        with pytest.raises(ProviderError):
            client(lambda body, bad=bad: bad).complete([], None)


def test_single_turn_adapter_for_b_and_c():
    provider = SingleTurnProvider(client(lambda body: response({"content": '{"a":1}'}, "stop")))
    result = provider.run("prompt text")
    assert result.submission_raw == '{"a":1}' and result.finish_reason == "stop" and result.input_tokens == 11
    assert provider.messages == [{"role": "user", "content": "prompt text"}]


def test_cache_reads_and_reasoning_tokens_are_recorded_when_reported():
    usage = {"prompt_tokens": 1000, "completion_tokens": 300, "prompt_tokens_details": {"cached_tokens": 900},
             "completion_tokens_details": {"reasoning_tokens": 250}}
    turn = client(lambda body: response({"role": "assistant", "content": "x"}, "stop", usage)).complete([], [])
    assert (turn.input_tokens, turn.cached_input_tokens, turn.reasoning_tokens) == (1000, 900, 250)
    plain = client(lambda body: response({"role": "assistant", "content": "x"}, "stop")).complete([], [])
    assert plain.cached_input_tokens is None and plain.reasoning_tokens is None
