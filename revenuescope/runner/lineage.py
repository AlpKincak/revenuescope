"""Attempt lineage checks shared by the collector and the official evaluation verifier (ADR-0007 A9).

A raw row and its transcript are one attempt only if every field they share agrees, the transcript is of the current
contract (schema, tool-call policy, runner identity), the embedded inference profile *body* hashes to the manifest's
profile hash (not just a copied hash string), and the prompt is the manifest's rendered prompt. A failure record must
agree with the row's sanitized error code. These checks never read model outcomes.
"""

import hashlib
import json

from .agent_loop import TRANSCRIPT_SCHEMA, canonical, sha256_text
from .inference import InferenceProfile
from .tool_client import MALFORMED_TOOL_CALL, TOOL_CALL_POLICY

SHARED_FIELDS = ("run_id", "attempt_index", "batch_id", "condition", "task_id", "model_id", "status", "error")


def transcript_bytes(transcript: dict) -> bytes:
    """The canonical stored form of a transcript (ASCII escapes, so any text survives encoding)."""
    return json.dumps(transcript, sort_keys=True, ensure_ascii=True).encode("ascii") + b"\n"


def verify_attempt_pair(row: dict, transcript: dict, manifest: dict) -> list[str]:
    """Every disagreement between a raw row, its transcript and the manifest; empty when the pair is one attempt."""
    problems = []
    if transcript.get("raw_row_sha256") != sha256_text(canonical(row)):
        problems.append("transcript is not linked to its raw row")
    for name in SHARED_FIELDS:
        if transcript.get(name) != row.get(name):
            problems.append(f"transcript {name} {transcript.get(name)!r} differs from the raw row's {row.get(name)!r}")
    if transcript.get("schema") != TRANSCRIPT_SCHEMA:
        problems.append(f"transcript schema {transcript.get('schema')!r} is not {TRANSCRIPT_SCHEMA}")
    if transcript.get("tool_call_policy") != TOOL_CALL_POLICY or manifest.get("tool_call_policy") != TOOL_CALL_POLICY:
        problems.append("tool-call policy differs from the frozen policy")
    if not manifest.get("runner_source_sha256") or transcript.get("runner_source_sha256") != manifest["runner_source_sha256"]:
        problems.append("runner identity differs from the manifest's")
    expected = (manifest.get("profiles") or {}).get(row.get("model_id"), {})
    try:
        body = InferenceProfile.from_dict(transcript.get("inference_profile") or {})
        body_sha = body.sha256
    except (TypeError, ValueError, KeyError):
        body_sha = None
    if not expected.get("sha256") or transcript.get("inference_profile_sha256") != expected["sha256"] \
            or body_sha != expected["sha256"]:
        problems.append("embedded inference profile does not hash to the manifest's profile")
    key = f"{row.get('task_id')}/{row.get('condition')}"
    if transcript.get("prompt_sha256") != (manifest.get("rendered_prompt_sha256") or {}).get(key):
        problems.append("prompt differs from the manifest's rendered prompt")
    failure = transcript.get("failure")
    malformed_row = str(row.get("error") or "").startswith(MALFORMED_TOOL_CALL)
    malformed_failure = isinstance(failure, dict) and failure.get("kind") == MALFORMED_TOOL_CALL
    if malformed_row != malformed_failure:
        problems.append("failure record and raw error code disagree on a malformed tool call")
    if malformed_failure and failure.get("policy") != TOOL_CALL_POLICY:
        problems.append("malformed tool-call evidence was classified under another policy")
    if row.get("status") in ("provider_error", "harness_error") and not isinstance(failure, dict):
        problems.append("an infrastructure attempt has no failure record")
    return problems


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
