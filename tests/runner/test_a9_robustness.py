"""ADR-0007 A9: response-boundary robustness found by the independent A8 audit (H3 boundary cases, H4 error text).

These fix crashes and inconsistent container handling without changing the approved A8.7 classification; the
substantive malformed-response policy is a separate proposal (docs/v02/A9_MALFORMED_POLICY_PROPOSAL.md)."""

import json

import pytest

from revenuescope.runner.inference import InferenceProfile
from revenuescope.runner.mock import ProviderError, ProviderHTTPError
from revenuescope.runner.tool_client import ChatCompletionsClient, MalformedToolCall, _entry_sha256, sanitized_error

PROFILE = InferenceProfile(profile_id="p", model_id="v/m", provider="openai-compatible",
                           base_url="https://sim.invalid/v1", max_output_tokens=1024)


def complete(message):
    return ChatCompletionsClient(PROFILE, transport=lambda b: {"choices": [{"message": message}]}).complete([], None)


@pytest.mark.parametrize("container", [0, "", {}, False, "bad", 7])
def test_every_non_list_tool_call_container_is_an_invalid_envelope(container):
    """Audit: falsey non-lists (0, '', {}, False) silently became 'no calls' while truthy ones were refused."""
    with pytest.raises(ProviderError, match="invalid response envelope"):
        complete({"content": "ok", "tool_calls": container})
    assert complete({"content": "ok", "tool_calls": None}).tool_calls == ()
    assert complete({"content": "ok", "tool_calls": []}).tool_calls == ()


@pytest.mark.parametrize("message", [
    {"content": None, "tool_calls": [{"function": {"name": chr(0xD800)}}]},
    {"content": None, "tool_calls": [{"function": {"name": None}, "arguments": chr(0xD800)}]},
    {"content": "text " + chr(0xDFFF)},
])
def test_text_that_is_not_valid_unicode_is_an_invalid_envelope_never_a_crash(message):
    """Audit: an escaped lone surrogate raised UnicodeEncodeError outside the provider-failure branch."""
    with pytest.raises(ProviderError, match="not valid Unicode"):
        complete(message)
    assert len(_entry_sha256({"name": chr(0xD800)})) == 64           # evidence hashing can never raise either


def test_malformed_evidence_is_bounded():
    big = {"function": {"name": None, "arguments": "x" * 20000}}
    with pytest.raises(MalformedToolCall) as caught:
        complete({"content": None, "tool_calls": [big]})
    entry = caught.value.evidence["defects"][0]["entry"]
    assert entry["truncated"] is True and entry["length"] > 20000 and len(json.dumps(entry)) < 2000


def test_dual_defect_precedence_is_recorded_as_it_stands():
    """Current approved behaviour (A8.7): non-text content is checked first, so the response is a confirmed provider
    failure and not an ambiguous one. The proposal document asks whether to change this precedence."""
    with pytest.raises(ProviderError) as caught:
        complete({"content": ["not text"], "tool_calls": [{"function": {"name": None}}]})
    assert not isinstance(caught.value, MalformedToolCall)


@pytest.mark.parametrize("exc, code", [
    (ProviderError("SYNTHETIC_AUDIT_MARKER secret text"), "provider_error: ProviderError"),
    (ProviderHTTPError(503), "Provider HTTP status 503"),
    (ProviderError("Provider HTTP status 429"), "Provider HTTP status 429"),
    (ProviderError("Provider connection failed"), "Provider connection failed"),
])
def test_report_facing_error_codes_never_carry_free_text(exc, code):
    assert sanitized_error(exc) == code
