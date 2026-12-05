"""Prepare, without publishing, a two-cell Valkyrie transport smoke bundle."""

import argparse
import hashlib
import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from subprocess import check_output

from .conditions import ADR_0003_DATE_INSTRUCTION, ADR_0005_PROMPT_INSTRUCTION, prompt_template_hash
from .extraction import extract_submission, strict_json_loads
from .live_smoke import _check_approved_cost
from .mock_batch_cli import prepare_batch_inputs
from .plan import preview_plan
from .records import RAW_VALIDATOR
from .schedule import draft_manifest


_AGENT_NAME = "revenuescope-helix-smoke"
_BASE_URL = "https://lmc378--ep-deepseek-v4-1-flash-server.us-west.modal.direct/v1"
_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
_TASK = "pilot_helix_001_t02"
_PINNED_IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
_BUNDLE_MODULES = (
    "__init__.py", "attempt_store.py", "chat_provider.py", "conditions.py", "extraction.py",
    "mock.py", "raw-run.schema.json", "records.py", "schedule.py", "visible.py",
)
_CONTRACT = """name: revenuescope-helix-smoke
install_cmd: ""
run_cmd: python3 /bundle/revenuescope-helix-smoke/run_agent.py "{problem_statement_path}" --model "{model}"
final_output: /logs/revenuescope-smoke
output_artifacts:
  - {path: scope/raw.jsonl, source: /logs/revenuescope-smoke/raw.jsonl, required: true}
  - {path: scope/manifest.json, source: /logs/revenuescope-smoke/manifest.json, required: true}
secrets:
  OPENAI_API_KEY: modal-model-key
defaults:
  model: {type: str, required: true}
"""
_VERIFIER_DETAILS = '{"status":"success","scores":{"transport_only":{"value":0}}}'


def _write(root: Path, relative: str, content: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content)


def _verified_calibration(directory: Path, plan: dict, dataset_commit: str) -> dict:
    manifest = strict_json_loads((directory / "manifest.json").read_bytes())
    receipt = strict_json_loads((directory / "receipt.json").read_bytes())
    if (
        manifest["mode"] != "valkyrie-adr0005-calibration"
        or manifest.get("submission_policy") != "adr-0005"
        or manifest.get("excluded_from_results") is not True
        or manifest["dataset_commit"] != dataset_commit
        or manifest["task_ids"] != [_TASK] or sorted(manifest["conditions"]) != ["B", "C"]
        or manifest["model_ids"] != plan["model_ids"]
        or manifest["provider_endpoint"] != _BASE_URL + "/chat/completions"
        or manifest["execution"] != plan["execution"]
        or any(manifest["limits"][key] != plan["limits"][key] for key in (
            "max_output_tokens", "max_tool_calls", "timeout_seconds",
        ))
        or receipt.get("ready_for_scoring") is not True
        or receipt["batch_id"] != manifest["batch_id"]
        or receipt["task_id"] != _TASK
        or manifest.get("response_format") not in (None, {"type": "json_object"})
    ):
        raise ValueError("Pilot settings do not match a successful ADR-0005 calibration")
    rows = [strict_json_loads(line) for line in (directory / "raw.jsonl").read_bytes().splitlines()]
    if len(rows) != 2 or {row["condition"] for row in rows} != {"B", "C"}:
        raise ValueError("Calibration must contain exactly one B row and one C row")
    for row in rows:
        RAW_VALIDATOR.validate(row)
        if (
            row["batch_id"] != manifest["batch_id"] or row["task_id"] != _TASK
            or row["status"] != "completed" or row["model_id"] != plan["model_ids"][0]
            or row["usage"]["finish_reason"] != "stop"
        ):
            raise ValueError("Pilot continuation requires two completed ADR-0005 calibration rows")
        parsed, extraction = extract_submission(row["submission_raw"])
        if (
            extraction != row["extraction"]
            or json.dumps(parsed, sort_keys=True) != json.dumps(row["submission_parsed"], sort_keys=True)
        ):
            raise ValueError("Calibration extraction does not match the raw response")
    return manifest


def build_bundle(
    plan: dict,
    *,
    root: Path,
    destination: Path,
    dataset_commit: str,
    batch_id: str,
    request_ceiling_cents: int,
    calibration: bool = False,
    json_calibration: bool = False,
    pilot_after_calibration: Path | None = None,
) -> dict:
    pilot = pilot_after_calibration is not None
    if sum((calibration, json_calibration, pilot)) > 1:
        raise ValueError("Choose one ADR-0005 run mode")
    adr_0005 = calibration or json_calibration or pilot
    policy = "adr-0005" if adr_0005 else "strict-json"
    if (
        plan["split"] != "pilot" or sorted(plan["conditions"]) != ["B", "C"]
        or plan["model_ids"] != [_MODEL] or plan["execution"]["smoke_task_id"] != _TASK
        or plan["execution"]["temperature"] != 0 or plan["execution"]["provider_seed"] is not None
        or plan["execution"]["max_provider_retries"] != 0 or plan["limits"]["max_tool_calls"] != 0
    ):
        raise ValueError(f"Use the single-model {_TASK} B/C plan")
    if adr_0005 and not pilot:
        if plan["task_ids"] != [_TASK]:
            raise ValueError("ADR-0005 calibration must contain only Helix t02")
        if type(request_ceiling_cents) is not int or not 1 <= request_ceiling_cents <= 2:
            raise ValueError("Calibration ceiling must be one or two cents per request")
        if 2 * request_ceiling_cents > plan["limits"]["budget_usd_cents"]:
            raise ValueError("Calibration plan exceeds its separate proposed cap")
    else:
        _check_approved_cost(plan, request_ceiling_cents)
    if not re.fullmatch(r"[0-9a-f]{40}", dataset_commit):
        raise ValueError("Specify the full candidate commit")
    head = check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != dataset_commit:
        raise ValueError("Dataset checkout does not match the candidate commit")
    if pilot:
        calibration_manifest = _verified_calibration(pilot_after_calibration, plan, dataset_commit)
        if len(plan["task_ids"]) != 9:
            raise ValueError("The promoted pilot must contain the nine configured pilot tasks")
        if batch_id == calibration_manifest["batch_id"]:
            raise ValueError("The promoted pilot needs a new batch ID")
        json_calibration = calibration_manifest["response_format"] == {"type": "json_object"}
    public_paths = ["data/manifest.json"]
    for task_id in plan["task_ids"] if pilot else [_TASK]:
        world_id = task_id.rsplit("_t", 1)[0]
        if not re.fullmatch(r"pilot_[a-z0-9]+_[0-9]{3}", world_id):
            raise ValueError("Invalid pilot environment ID")
        public_paths.extend((f"data/pilot/{world_id}/visible", f"data/pilot/{world_id}/oracle"))
    if check_output(["git", "-C", str(root), "status", "--porcelain", "--", *public_paths], text=True):
        raise ValueError("Model inputs differ from the pinned export")
    smoke_plan = plan if pilot else {**plan, "task_ids": [_TASK], "logical_run_count": 2}
    prepared = prepare_batch_inputs(smoke_plan, root, policy=policy)
    dataset = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
    module_root = Path(__file__).resolve().parent
    code_hash = hashlib.sha256()
    for name in (*_BUNDLE_MODULES, "managed_agent.py"):
        code_hash.update(name.encode() + b"\0" + (module_root / name).read_bytes())
    provenance = {
        "provider_endpoint": _BASE_URL + "/chat/completions",
        "prompt_template_sha256": {
            condition: prompt_template_hash(condition, policy=policy) for condition in ("B", "C")
        },
        "rendered_prompt_sha256": {
            (f"{task_id}/{condition}" if pilot else condition): hashlib.sha256(
                item.prompt.encode()
            ).hexdigest()
            for (task_id, condition), item in prepared.items()
        },
        "adr_0003_date_instruction": ADR_0003_DATE_INSTRUCTION,
        "dataset_commit": dataset_commit,
        "runner_source_sha256": code_hash.hexdigest(),
        "conditional_request_ceiling_cents": request_ceiling_cents,
        "execution": plan["execution"],
    }
    if not pilot:
        provenance["reserved_smoke_usd_cents"] = 2 * request_ceiling_cents
    mode = "valkyrie-adr0005-calibration" if adr_0005 else "valkyrie-live-smoke"
    if adr_0005:
        provenance.update(
            submission_policy=policy, excluded_from_results=not pilot,
            response_format={"type": "json_object"} if json_calibration else None,
            adr_0005_prompt_instruction=ADR_0005_PROMPT_INSTRUCTION,
        )
    if pilot:
        mode = "valkyrie-adr0005-pilot"
        for condition in ("B", "C"):
            prompt = provenance["rendered_prompt_sha256"][f"{_TASK}/{condition}"]
            if prompt != calibration_manifest["rendered_prompt_sha256"][condition]:
                raise ValueError("Helix pilot prompts differ from the successful calibration")
        provenance["calibration_batch_id"] = calibration_manifest["batch_id"]
        provenance["calibration_config_hash"] = calibration_manifest["config_hash"]
        provenance["reserved_pilot_usd_cents"] = smoke_plan["logical_run_count"] * request_ceiling_cents
    runner_commit = check_output(
        ["git", "-C", str(module_root), "rev-parse", "HEAD"], text=True,
    ).strip()
    manifest = draft_manifest(
        {**smoke_plan, **provenance}, batch_id=batch_id, git_commit=runner_commit,
        dataset_version=dataset["dataset_version"], dataset_hash=dataset["dataset_hash"],
        seed=plan["execution"]["schedule_seed"], max_provider_retries=0,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    manifest.update(provenance, mode=mode)
    destination.mkdir()
    agent_name = _AGENT_NAME
    if pilot:
        agent_name = "revenuescope-adr0005-pilot"
    elif adr_0005:
        suffix = "-json" if json_calibration else ""
        agent_name = f"revenuescope-helix-calibration{suffix}"
    agent = destination / agent_name
    _write(agent, "contract.yaml", _CONTRACT.replace(_AGENT_NAME, agent_name))
    _write(agent, "run_agent.py", (module_root / "managed_agent.py").read_text(encoding="utf-8"))
    _write(agent, "revenuescope/__init__.py", "")
    for name in _BUNDLE_MODULES:
        _write(agent, "revenuescope/runner/" + name, (module_root / name).read_text(encoding="utf-8"))
    data = destination / "dataset"
    _write(data, "score_types.json", json.dumps({
        "transport_only": {"unit": "count", "description": "Placeholder; score the raw rows offline"},
    }) + "\n")
    _write(data, "metric.py", """import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("-i", required=True)
parser.add_argument("-o", type=Path, required=True)
args = parser.parse_args()
args.o.write_text('{"transport_only":0}', encoding="utf-8")
""")
    _write(data, "harbor.yaml", "datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    _write(data, "samples/details.json", _VERIFIER_DETAILS + "\n")
    _write(data, "samples/reward.json", '{"reward":0,"transport_only":0}\n')
    for (task_id, condition), attempt in prepared.items():
        if pilot:
            prefix = task_id.replace("_", "-")
        elif adr_0005:
            prefix = "helix-t02-json-calibration" if json_calibration else "helix-t02-calibration"
        else:
            prefix = "helix-t02"
        name = f"{prefix}-{condition.lower()}"
        task = data / name
        _write(task, "instruction.md", "Run the prepared RevenueScope smoke cell at `/workspace/smoke-cell.json`.\n")
        _write(task, "task.toml", f"""schema_version = "1.3"

[task]
name = "team16/{name}"

[metadata.valkyrie]
verifier_result_file = "details.json"

[agent]
timeout_sec = 120.0

[environment]
cpus = 1.0
memory_mb = 512
storage_mb = 1024

[verifier]
environment_mode = "separate"
timeout_sec = 20.0

[verifier.environment]
cpus = 1.0
memory_mb = 512
storage_mb = 1024
""")
        _write(task, "environment/Dockerfile", f"""FROM {_PINNED_IMAGE}
RUN pip install --no-cache-dir jsonschema==4.26.0
WORKDIR /workspace
COPY smoke-cell.json /workspace/smoke-cell.json
""")
        _write(task, "environment/smoke-cell.json", json.dumps({
            "task": asdict(attempt.task), "condition": condition, "prompt": attempt.prompt,
            "base_url": _BASE_URL, "manifest": manifest,
        }, ensure_ascii=False, sort_keys=True) + "\n")
        _write(task, "tests/Dockerfile", f"FROM {_PINNED_IMAGE}\nCOPY test.sh /tests/test.sh\n")
        _write(task, "tests/test.sh", f"""#!/bin/sh
set -eu
mkdir -p /logs/verifier
# This neutral result is not a benchmark score. Luc grades the raw rows offline.
printf '%s\n' '{_VERIFIER_DETAILS}' > /logs/verifier/details.json
printf '%s\n' '{{"reward":0,"transport_only":0}}' > /logs/verifier/reward.json
""")
        (task / "tests/test.sh").chmod(0o755)
    _write(destination, "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--dataset-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--request-ceiling-cents", type=int, required=True)
    calibration = parser.add_mutually_exclusive_group()
    calibration.add_argument("--calibration", action="store_true")
    calibration.add_argument("--json-calibration", action="store_true")
    calibration.add_argument("--pilot-after-calibration", type=Path)
    args = parser.parse_args()
    plan = preview_plan(args.config, split="pilot", condition_list="B,C")
    build_bundle(
        plan, root=args.dataset_root, destination=args.output, dataset_commit=args.dataset_commit,
        batch_id=args.batch_id, request_ceiling_cents=args.request_ceiling_cents,
        calibration=args.calibration, json_calibration=args.json_calibration,
        pilot_after_calibration=args.pilot_after_calibration,
    )
    count = plan["logical_run_count"] if args.pilot_after_calibration is not None else 2
    print(f"Prepared {count} local cells at {args.output}. No files were uploaded.")


if __name__ == "__main__":
    main()
