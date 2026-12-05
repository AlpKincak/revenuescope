"""Prepare, without publishing, a two-cell Valkyrie transport smoke bundle."""

import argparse
import hashlib
import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from subprocess import check_output

from .conditions import ADR_0003_DATE_INSTRUCTION, prompt_template_hash
from .live_smoke import _check_approved_cost
from .mock_batch_cli import prepare_batch_inputs
from .plan import preview_plan
from .schedule import draft_manifest


_AGENT_NAME = "revenuescope-helix-smoke"
_BASE_URL = "https://lmc378--ep-deepseek-v4-1-flash-server.us-west.modal.direct/v1"
_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
_TASK = "pilot_helix_001_t02"
_PINNED_IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
_BUNDLE_MODULES = (
    "__init__.py", "attempt_store.py", "chat_provider.py", "conditions.py",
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


def build_bundle(
    plan: dict,
    *,
    root: Path,
    destination: Path,
    dataset_commit: str,
    batch_id: str,
    request_ceiling_cents: int,
) -> dict:
    if (
        plan["split"] != "pilot" or sorted(plan["conditions"]) != ["B", "C"]
        or plan["model_ids"] != [_MODEL] or plan["execution"]["smoke_task_id"] != _TASK
        or plan["execution"]["temperature"] != 0 or plan["execution"]["provider_seed"] is not None
        or plan["execution"]["max_provider_retries"] != 0 or plan["limits"]["max_tool_calls"] != 0
    ):
        raise ValueError("Use the approved single-model Helix B/C smoke plan")
    _check_approved_cost(plan, request_ceiling_cents)
    if not re.fullmatch(r"[0-9a-f]{40}", dataset_commit):
        raise ValueError("Specify the full candidate commit")
    head = check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if head != dataset_commit:
        raise ValueError("Dataset checkout does not match the candidate commit")
    public_paths = ["data/manifest.json", "data/pilot/pilot_helix_001/visible",
                    "data/pilot/pilot_helix_001/oracle"]
    if check_output(["git", "-C", str(root), "status", "--porcelain", "--", *public_paths], text=True):
        raise ValueError("Helix model inputs differ from the pinned export")
    smoke_plan = {**plan, "task_ids": [_TASK], "logical_run_count": 2}
    prepared = prepare_batch_inputs(smoke_plan, root)
    dataset = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
    module_root = Path(__file__).resolve().parent
    code_hash = hashlib.sha256()
    for name in (*_BUNDLE_MODULES, "managed_agent.py"):
        code_hash.update(name.encode() + b"\0" + (module_root / name).read_bytes())
    provenance = {
        "provider_endpoint": _BASE_URL + "/chat/completions",
        "prompt_template_sha256": {condition: prompt_template_hash(condition) for condition in ("B", "C")},
        "rendered_prompt_sha256": {
            condition: hashlib.sha256(prepared[_TASK, condition].prompt.encode()).hexdigest()
            for condition in ("B", "C")
        },
        "adr_0003_date_instruction": ADR_0003_DATE_INSTRUCTION,
        "dataset_commit": dataset_commit,
        "runner_source_sha256": code_hash.hexdigest(),
        "conditional_request_ceiling_cents": request_ceiling_cents,
        "reserved_smoke_usd_cents": 2 * request_ceiling_cents,
        "execution": plan["execution"],
    }
    runner_commit = check_output(
        ["git", "-C", str(module_root), "rev-parse", "HEAD"], text=True,
    ).strip()
    manifest = draft_manifest(
        {**smoke_plan, **provenance}, batch_id=batch_id, git_commit=runner_commit,
        dataset_version=dataset["dataset_version"], dataset_hash=dataset["dataset_hash"],
        seed=plan["execution"]["schedule_seed"], max_provider_retries=0,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    manifest.update(provenance, mode="valkyrie-live-smoke")
    destination.mkdir()
    agent = destination / _AGENT_NAME
    _write(agent, "contract.yaml", _CONTRACT)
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
    for condition in ("B", "C"):
        attempt = prepared[_TASK, condition]
        name = f"helix-t02-{condition.lower()}"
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
    args = parser.parse_args()
    plan = preview_plan(args.config, split="pilot", condition_list="B,C")
    build_bundle(
        plan, root=args.dataset_root, destination=args.output, dataset_commit=args.dataset_commit,
        batch_id=args.batch_id, request_ceiling_cents=args.request_ceiling_cents,
    )
    print(f"Prepared two local smoke cells at {args.output}. No files were uploaded.")


if __name__ == "__main__":
    main()
