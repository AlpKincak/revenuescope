"""Valkyrie entry point for one prebuilt RevenueScope smoke cell."""

import argparse
import json
import os
from pathlib import Path

from revenuescope.runner.attempt_store import write_immutable
from revenuescope.runner.chat_provider import ChatCompletionsProvider
from revenuescope.runner.conditions import PreparedCondition, PublicTask
from revenuescope.runner.records import run_condition_attempt


# ADR-0007 A10: this historical runner is disabled at its callable boundary as well as its CLI. Only the legacy
# regression tests switch it on, together with a fake provider, to re-check historical bundles; never for execution.
HISTORICAL_EXECUTION_ENABLED = False


def run_cell(cell: dict, *, model_id: str, api_key: str, output: Path) -> None:
    if not HISTORICAL_EXECUTION_ENABLED:
        raise ValueError("This historical runner is disabled (ADR-0007 A9, A10): paid managed execution is not bound "
                         "to a spending authorization")
    manifest = cell["manifest"]
    if model_id not in manifest["model_ids"] or len(manifest["model_ids"]) != 1:
        raise ValueError("The selected model must match the approved smoke manifest")
    mode = manifest.get("mode")
    response_format = manifest.get("response_format")
    calibrated = mode in (
        "valkyrie-adr0005-calibration", "valkyrie-adr0005-pilot", "valkyrie-adr0005-heldout",
    )
    json_object = calibrated and response_format == {"type": "json_object"}
    if (
        (not calibrated and mode != "valkyrie-live-smoke")
        or (response_format is not None and not json_object)
        or (calibrated and (
            manifest.get("submission_policy") != "adr-0005"
            or manifest.get("excluded_from_results") is not (mode == "valkyrie-adr0005-calibration")
        ))
    ):
        raise ValueError("Unknown managed response format for this run mode")
    provider_options = {}
    if manifest.get("gateway_route"):
        provider_options["gateway_route"] = manifest["gateway_route"]
    provider = ChatCompletionsProvider(
        base_url=cell["base_url"], api_key=api_key, model_id=model_id,
        max_output_tokens=manifest["limits"]["max_output_tokens"],
        timeout_seconds=manifest["limits"]["timeout_seconds"],
        json_object=json_object,
        **provider_options,
    )
    output.mkdir(parents=True, exist_ok=True)
    with (output / "claim").open("x", encoding="utf-8") as claim:
        claim.write("Reserved one inference request\n")
        claim.flush()
        os.fsync(claim.fileno())
    task = PublicTask(**cell["task"])
    prepared = PreparedCondition(
        cell["condition"], task, cell["prompt"], "adr-0005" if calibrated else "strict-json",
    )
    row = run_condition_attempt(
        provider, prepared, batch_id=manifest["batch_id"], model_id=model_id,
    )
    write_immutable(output / "raw.jsonl", (json.dumps(row, sort_keys=True) + "\n").encode())
    write_immutable(
        output / "manifest.json", (json.dumps(manifest, sort_keys=True) + "\n").encode(),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem_statement")
    parser.add_argument("--model", required=True)
    args = parser.parse_args()
    parser.exit(2, "This historical runner is disabled (ADR-0007 A9): paid managed execution is not bound to a "
                   "spending authorization.\n")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        parser.exit(2, "Missing Valkyrie-managed inference credential.\n")
    cell = json.loads(Path("/workspace/smoke-cell.json").read_text(encoding="utf-8"))
    run_cell(cell, model_id=args.model, api_key=api_key, output=Path("/logs/revenuescope-smoke"))


if __name__ == "__main__":
    main()
