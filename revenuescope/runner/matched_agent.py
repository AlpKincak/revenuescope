"""Valkyrie entry point for one prebuilt matched A/B/C cell (ADR-0006).

The cell file (``/workspace/cell.json``) carries everything model-visible: the prompt, and for Condition A the world's
visible records, plus the inference profile, the limits and the hashes the collector checks. The model key comes from
the Valkyrie-managed secret (``OPENAI_API_KEY``) and is never written anywhere. The agent refuses a model other than
the cell's, a profile or prompt whose hash does not match, and a second execution in the same sandbox.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path

from revenuescope.runner.agent_loop import LoopLimits, run_condition_a, single_turn_transcript
from revenuescope.runner.attempt_store import write_immutable
from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.inference import InferenceProfile
from revenuescope.runner.records import run_condition_attempt
from revenuescope.runner.search import STRICT_AND_V1
from revenuescope.runner.tool_client import ChatCompletionsClient, SingleTurnProvider

CELL_SCHEMA = "revenuescope-matched-cell-1"
OUTPUT = Path("/logs/revenuescope-matched")


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def run_cell(cell: dict, *, model: str, api_key: str | None, output: Path, transport=None) -> dict:
    if cell.get("schema") != CELL_SCHEMA:
        raise ValueError("Unknown cell format")
    if model != cell["model_id"]:
        raise ValueError("The selected model does not match this cell")
    profile = InferenceProfile.from_dict(cell["profile"])
    if profile.sha256 != cell["profile_sha256"] or profile.model_id != model:
        raise ValueError("The inference profile does not match its recorded hash")
    if _sha(cell["prompt"]) != cell["prompt_sha256"]:
        raise ValueError("The prompt does not match its recorded hash")
    if cell["search_policy_sha256"] != STRICT_AND_V1.sha256:
        raise ValueError("This runner implements a different search policy than the cell expects")
    output.mkdir(parents=True, exist_ok=True)
    with (output / "claim").open("x", encoding="utf-8") as claim:     # one execution per sandbox
        claim.write("Reserved one cell execution\n")
        claim.flush()
        os.fsync(claim.fileno())
    client = ChatCompletionsClient(profile, api_key=api_key, transport=transport)
    prepared = PreparedCondition(cell["condition"], PublicTask(**cell["task"]), cell["prompt"], "adr-0005")
    if cell["condition"] == "A":
        limits = LoopLimits.for_profile(profile, max_retrieval_calls=cell["limits"]["max_retrieval_calls"])
        row, transcript = run_condition_a(
            prepared, cell["visible_records"], client, batch_id=cell["batch_id"], model_id=model, profile=profile,
            limits=limits, repeat_index=cell["repeat_index"],
        )
    else:
        provider = SingleTurnProvider(client)
        row = run_condition_attempt(provider, prepared, batch_id=cell["batch_id"], model_id=model,
                                    repeat_index=cell["repeat_index"])
        transcript = single_turn_transcript(row, provider, profile, prepared)
    if row["run_id"] != cell["run_id"]:
        raise ValueError("The produced run ID does not match the cell")
    write_immutable(output / "raw.jsonl", (json.dumps(row, sort_keys=True) + "\n").encode("utf-8"))
    write_immutable(output / "transcript.json", (json.dumps(transcript, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
    write_immutable(output / "cell-sha256.txt", (_sha(json.dumps(cell, sort_keys=True)) + "\n").encode("utf-8"))
    return row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem_statement")
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        parser.exit(2, "Missing Valkyrie-managed inference credential.\n")
    cell = json.loads(Path("/workspace/cell.json").read_text(encoding="utf-8"))
    run_cell(cell, model=args.model, api_key=api_key, output=OUTPUT)


if __name__ == "__main__":
    main()
