"""Valkyrie entry point for one prebuilt matched A/B/C cell (ADR-0006).

The cell file (``/workspace/cell.json``) carries everything model-visible: the prompt, and for Condition A the world's
visible records, plus the inference profile, the limits and the hashes the collector checks. The model key comes from
the Valkyrie-managed secret (``OPENAI_API_KEY``) and is never written anywhere. The agent refuses a model other than
the cell's, a profile or prompt whose hash does not match, and a second execution in the same sandbox.

ADR-0007 A9: **managed execution against a real provider is disabled.** A sandbox cannot share the local, file-locked
spending ledger, so its spending could not be bounded by an approved authorization. ``main`` refuses any profile that
is not simulated (an endpoint under the reserved ``.invalid`` domain) before sending anything, and ``run_cell`` makes
no request without an injected transport for such a profile. A simulated profile can run the packaged entry point with
scripted responses (``REVENUESCOPE_SIMULATED_RESPONSES``), which the isolated packaging test uses. Harness errors are
recorded with a sanitized code; exception text is never written.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path

from datetime import datetime, timezone

from revenuescope.runner.agent_loop import (
    TRANSCRIPT_SCHEMA, LoopLimits, canonical, run_condition_a, sha256_text, single_turn_transcript,
)
from revenuescope.runner.attempt_store import write_immutable
from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.inference import InferenceProfile
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.lineage import transcript_bytes
from revenuescope.runner.package import runner_identity
from revenuescope.runner.records import RAW_VALIDATOR, run_condition_attempt
from revenuescope.runner.protocols import protocol_from_config
from revenuescope.runner.tool_client import TOOL_CALL_POLICY, ChatCompletionsClient, SingleTurnProvider

CELL_SCHEMA = "revenuescope-matched-cell-1"
OUTPUT = Path("/logs/revenuescope-matched")
CELL_PATH = Path("/workspace/cell.json")
SIMULATED_RESPONSES = "REVENUESCOPE_SIMULATED_RESPONSES"     # JSON list of chat responses, simulated profiles only


def simulated_transport(path: Path):
    """Scripted chat-completions responses for a simulated (``.invalid``) profile, one per request, in order."""
    responses = iter(json.loads(path.read_text(encoding="utf-8")))

    def transport(body: dict) -> dict:
        try:
            return next(responses)
        except StopIteration:
            raise ProviderError("Simulated provider has no further responses") from None
    return transport


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def harness_error_record(cell: dict, profile: InferenceProfile, attempt: int, exc: BaseException) -> tuple[dict, dict]:
    """An explicit infrastructure-failure row for an unexpected harness exception (never a model outcome)."""
    now = datetime.now(timezone.utc).isoformat()
    task = cell["task"]
    row = {
        "schema_version": "1.0.0", "run_id": cell["run_id"], "attempt_index": attempt, "batch_id": cell["batch_id"],
        "environment_id": task["environment_id"], "task_id": task["task_id"], "pair_group_id": task["pair_group_id"],
        "condition": cell["condition"], "model_id": cell["model_id"], "repeat_index": cell["repeat_index"],
        "status": "harness_error", "started_at": now, "finished_at": now, "submission_raw": None,
        "submission_parsed": None, "tool_trace": [],
        "usage": {"input_tokens": None, "output_tokens": None, "tool_calls": 0, "elapsed_ms": None, "cost_usd": None,
                  "finish_reason": None},
        "error": f"harness_error: {type(exc).__name__}",           # sanitized: no exception text (A9)
    }
    if cell["condition"] != "A":
        row["extraction"] = None
    RAW_VALIDATOR.validate(row)
    transcript = {
        "schema": TRANSCRIPT_SCHEMA, "run_id": row["run_id"], "attempt_index": attempt, "batch_id": row["batch_id"],
        "condition": row["condition"], "task_id": row["task_id"], "model_id": row["model_id"], "status": row["status"],
        "error": row["error"], "provider": profile.provider, "inference_profile": profile.to_dict(),
        "inference_profile_sha256": profile.sha256, "prompt_sha256": cell["prompt_sha256"],
        "tool_call_policy": TOOL_CALL_POLICY, "runner_source_sha256": runner_identity(),
        "failure": {"turn": None, "kind": "harness_error", "error_class": type(exc).__name__, "http_status": None},
        "turns": [], "messages": [], "raw_row_sha256": sha256_text(canonical(row)),
    }
    return row, transcript


def run_cell(cell: dict, *, model: str, api_key: str | None, output: Path, transport=None) -> dict:
    if cell.get("schema") != CELL_SCHEMA:
        raise ValueError("Unknown cell format")
    attempt = cell.get("attempt_index", 0)
    if attempt not in (0, 1):
        raise ValueError("A cell is attempt 0 or its single infrastructure re-attempt (1)")
    if model != cell["model_id"]:
        raise ValueError("The selected model does not match this cell")
    profile = InferenceProfile.from_dict(cell["profile"])
    if profile.sha256 != cell["profile_sha256"] or profile.model_id != model:
        raise ValueError("The inference profile does not match its recorded hash")
    if not profile.simulated:        # A10: at the callable boundary too, whatever transport is injected
        raise ValueError("Managed execution against a real provider is disabled (ADR-0007 A9, A10): no spending "
                         "authorization can bound it; paid inference runs locally through revenuescope.runner.execute")
    if _sha(cell["prompt"]) != cell["prompt_sha256"]:
        raise ValueError("The prompt does not match its recorded hash")
    protocol = protocol_from_config(cell.get("protocol"))     # no protocol field: a v0.1.1 cell
    if cell["search_policy_sha256"] != protocol.policy.sha256 or cell["limits"] != protocol.limits:
        raise ValueError("This runner implements a different search policy or limits than the cell expects")
    output.mkdir(parents=True, exist_ok=True)
    with (output / "claim").open("x", encoding="utf-8") as claim:     # one execution per sandbox
        claim.write("Reserved one cell execution\n")
        claim.flush()
        os.fsync(claim.fileno())
    prepared = PreparedCondition(cell["condition"], PublicTask(**cell["task"]), cell["prompt"], "adr-0005")
    try:
        client = ChatCompletionsClient(profile, api_key=api_key, transport=transport)
        if cell["condition"] == "A":
            limits = LoopLimits.for_profile(profile, max_retrieval_calls=protocol.max_retrieval_calls)
            row, transcript = run_condition_a(
                prepared, cell["visible_records"], client, batch_id=cell["batch_id"], model_id=model, profile=profile,
                limits=limits, repeat_index=cell["repeat_index"], attempt_index=attempt, protocol=protocol,
            )
        else:
            provider = SingleTurnProvider(client)
            row = run_condition_attempt(provider, prepared, batch_id=cell["batch_id"], model_id=model,
                                        repeat_index=cell["repeat_index"], attempt_index=attempt)
            transcript = single_turn_transcript(row, provider, profile, prepared)
    except Exception as exc:  # an unexpected harness failure: recorded explicitly as infrastructure
        row, transcript = harness_error_record(cell, profile, attempt, exc)
    if row["run_id"] != cell["run_id"]:
        raise ValueError("The produced run ID does not match the cell")
    write_immutable(output / "raw.jsonl", (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))
    write_immutable(output / "transcript.json", transcript_bytes(transcript))
    write_immutable(output / "cell-sha256.txt", (_sha(json.dumps(cell, sort_keys=True)) + "\n").encode("utf-8"))
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem_statement")
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    cell = json.loads(Path(os.environ.get("REVENUESCOPE_CELL_PATH", CELL_PATH)).read_text(encoding="utf-8"))
    output = Path(os.environ.get("REVENUESCOPE_OUTPUT_DIR", OUTPUT))
    if not InferenceProfile.from_dict(cell["profile"]).simulated:
        parser.exit(2, "Managed execution against a real provider is disabled (ADR-0007 A9). Run paid cells locally "
                       "through the spending guard.\n")
    script = os.environ.get(SIMULATED_RESPONSES)
    if not script:
        parser.exit(2, f"A simulated profile needs scripted responses in {SIMULATED_RESPONSES}.\n")
    run_cell(cell, model=args.model, api_key=None, output=output, transport=simulated_transport(Path(script)))


if __name__ == "__main__":
    main()
