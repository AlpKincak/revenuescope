"""Inference profiles and the tool-calling Chat Completions client, with an injected transport (no network)."""

import json

import pytest

from revenuescope.runner.inference import VERCEL_GATEWAY_URL, InferenceProfile
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.tool_client import (
    MODEL_GENERATED_RULES, TOOL_CALL_POLICY, ChatCompletionsClient, MalformedToolCall, SingleTurnProvider,
    classify_malformed, tool_call_defect,
)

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


MALFORMED = {
    "entry_not_object": "call",
    "function_missing": {"id": "c1", "type": "function"},
    "function_not_object": {"id": "c1", "type": "function", "function": "search_crm"},
    "name_missing": {"id": "c1", "type": "function", "function": {"arguments": "{}"}},
    "name_null": {"id": "c1", "type": "function", "function": {"name": None, "arguments": "{}"}},
    "name_not_string": {"id": "c1", "type": "function", "function": {"name": 7, "arguments": "{}"}},
    "name_empty": {"id": "c1", "type": "function", "function": {"name": "", "arguments": "{}"}},
    "name_invalid": {"id": "c1", "type": "function", "function": {"name": "functions.search_crm", "arguments": "{}"}},
}


@pytest.mark.parametrize("defect", sorted(MALFORMED))
def test_every_malformed_function_name_shape_is_one_ambiguous_class(defect):
    """ADR-0007 A8.7: missing, null, empty, non-string and rule-breaking names are treated alike. The error carries
    fixed codes only; the minimum evidence travels on the exception for the controlled-access transcript."""
    good = {"id": "ok", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "secret"}'}}
    message = {"role": "assistant", "content": "visible text", "reasoning_content": "private plan",
               "tool_calls": [good, MALFORMED[defect]]}
    usage = {"prompt_tokens": 9, "completion_tokens": 4, "completion_tokens_details": {"reasoning_tokens": 2}}
    with pytest.raises(MalformedToolCall) as caught:
        client(lambda body: {**response(message, "tool_calls", usage), "id": "gen_1"}).complete([], [])
    exc = caught.value
    assert str(exc) == f"malformed_tool_call: {defect}" and "secret" not in str(exc)
    ev = exc.evidence
    assert ev["policy"] == TOOL_CALL_POLICY and ev["classification"] == "ambiguous_infrastructure"
    assert [(d["index"], d["defect"]) for d in ev["defects"]] == [(1, defect)]
    assert ev["defects"][0]["entry"] == MALFORMED[defect] and len(ev["defects"][0]["entry_sha256"]) == 64
    assert (ev["tool_call_count"], ev["finish_reason"], ev["input_tokens"], ev["reasoning_tokens"]) == (2, "tool_calls", 9, 2)
    assert (ev["content_chars"], ev["reasoning_chars"], ev["response_id"]) == (12, 12, "gen_1")
    assert "visible text" not in json.dumps(ev) and "private plan" not in json.dumps(ev)   # lengths only
    assert classify_malformed(ev) == "ambiguous_infrastructure" and MODEL_GENERATED_RULES == ()


def test_well_formed_unknown_names_still_reach_the_dispatcher():
    """A well-formed name of a tool that does not exist is the model's choice: charged as unknown_tool (ADR-0006)."""
    message = {"role": "assistant", "content": None,
               "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "browse_everything", "arguments": "{}"}}]}
    turn = client(lambda body: response(message, "tool_calls")).complete([], [])
    assert [(c.call_id, c.name) for c in turn.tool_calls] == [("c1", "browse_everything")]
    assert tool_call_defect({"function": {"name": "x" * 64}}) is None
    assert tool_call_defect({"function": {"name": "x" * 65}}) == "name_invalid"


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


GATEWAY = dict(BASE, provider="vercel-gateway", base_url=VERCEL_GATEWAY_URL, temperature=None)


def test_gateway_profiles_pin_one_provider_and_allow_only_safe_options():
    hosted = InferenceProfile(**GATEWAY, gateway_route="fireworks",
                              gateway_options={"caching": "auto", "zeroDataRetention": True, "disallowPromptTraining": True},
                              pricing={"input": 0.3, "cached_input": 0.006, "cache_write": 0.3, "output": 1.2})
    assert hosted.gateway_route == "fireworks" and InferenceProfile.from_dict(hosted.to_dict()) == hosted
    for change in (dict(gateway_route="Fire works"), dict(gateway_route=None), dict(model_id="no-creator"),
                   dict(gateway_options={"order": ["a", "b"]}), dict(gateway_options={"models": ["x/y"]}),
                   dict(gateway_options={"zeroDataRetention": 1}), dict(gateway_options={"caching": "manual"}),
                   dict(gateway_options={}), dict(pricing={"input": 1}), dict(pricing={"input": -1, "cached_input": 0,
                                                                                         "cache_write": 0, "output": 0}),
                   dict(pricing={"input": 1, "cached_input": 0, "cache_write": 0, "output": 0,
                                 "long_context": {"input": 1, "cached_input": 0, "cache_write": 0, "output": 0}})):
        with pytest.raises(ValueError):
            InferenceProfile(**{**GATEWAY, "gateway_route": "fireworks", **change})
    with pytest.raises(ValueError):
        InferenceProfile(**BASE, gateway_options={"caching": "auto"})          # gateway options need the gateway
    assert "gateway_options" not in InferenceProfile(**BASE).to_dict() and "pricing" not in InferenceProfile(**BASE).to_dict()
    sent = []
    ChatCompletionsClient(hosted, transport=lambda body: sent.append(body) or response({"content": ""})).complete(
        [{"role": "user", "content": "q"}], None)
    assert sent[0]["providerOptions"] == {"gateway": {"only": ["fireworks"], "caching": "auto", "zeroDataRetention": True,
                                                      "disallowPromptTraining": True}}


def test_generation_id_and_serving_provider_are_recorded():
    reply = response({"content": "hi"})
    reply.update(id="chatcmpl-1", provider_metadata={"gateway": {"generationId": "gen_9", "routing": {"finalProvider": "openai"}}})
    turn = client(lambda body: reply).complete([], None)
    assert (turn.response_id, turn.served_by) == ("gen_9", "openai")
    plain = client(lambda body: {**response({"content": "hi"}), "id": "chatcmpl-2"}).complete([], None)
    assert (plain.response_id, plain.served_by) == ("chatcmpl-2", None)
