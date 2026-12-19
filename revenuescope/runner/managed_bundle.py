"""Prepare a local managed Valkyrie B/C bundle.

The model endpoint is configuration, not code: pass ``--base-url`` or set ``REVENUESCOPE_PROVIDER_BASE_URL`` (the same
variable the live smoke uses). Every manifest records the endpoint its batch used in ``provider_endpoint``. Continuing
from a calibration requires the endpoint that the calibration manifest recorded, so historical manifests keep their
meaning.
"""

import argparse
import hashlib
import json
import os
import re
from collections.abc import Mapping
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from subprocess import check_output, run
from urllib.parse import urlsplit

from .conditions import (
    ADR_0003_DATE_INSTRUCTION, ADR_0005_PROMPT_INSTRUCTION, PROMPT_V2_INSTRUCTIONS, RELATION_TYPES,
    prompt_template_hash,
)
from .extraction import extract_submission, strict_json_loads
from .inputs import load_oracle_facts, load_visible_records
from .live_smoke import _check_approved_cost
from .mock_batch_cli import prepare_batch_inputs
from .plan import preview_plan
from .package import closure
from .records import RAW_VALIDATOR
from .schedule import draft_manifest


_AGENT_NAME = "revenuescope-helix-smoke"
PROVIDER_BASE_URL_ENV = "REVENUESCOPE_PROVIDER_BASE_URL"
_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash"
_TASK = "pilot_helix_001_t02"
_HELIX_INPUTS = ("data/pilot/pilot_helix_001/visible", "data/pilot/pilot_helix_001/oracle")
_PINNED_IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
# ADR-0007 A9: computed runtime closure of the historical entry point (its hand-written list had gone stale).
# Bundles from this builder are historical: their entry point refuses paid execution (managed_agent.main).
_BUNDLE_MODULES = tuple(Path(rel).name for rel in closure("revenuescope.runner.managed_agent")
                        if rel.startswith("revenuescope/runner/") and rel != "revenuescope/runner/managed_agent.py")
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


def resolve_base_url(base_url: str | None = None, environ: Mapping[str, str] | None = None) -> str:
    """Return the OpenAI-compatible model base URL from ``base_url`` or ``REVENUESCOPE_PROVIDER_BASE_URL``.

    No endpoint is built in. The value must be an https URL without credentials, query or fragment.
    """
    env = os.environ if environ is None else environ
    value = (base_url if base_url is not None else env.get(PROVIDER_BASE_URL_ENV)) or ""
    value = value.strip()
    if not value:
        raise ValueError(f"Set {PROVIDER_BASE_URL_ENV} or pass --base-url: no model endpoint is built in")
    parts = urlsplit(value)
    if (
        parts.scheme != "https" or not parts.hostname or parts.username or parts.password
        or parts.query or parts.fragment
    ):
        raise ValueError("The model base URL must be an https:// URL without credentials, query or fragment")
    return value.rstrip("/")


def _write(root: Path, relative: str, content: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(content)


def _pinned_helix_calibration_commit(root: Path, dataset_commit: str, directory: Path) -> str:
    commit = strict_json_loads((directory / "manifest.json").read_bytes())["dataset_commit"]
    git = ["git", "-C", str(root)]
    if (
        not re.fullmatch(r"[0-9a-f]{40}", commit)
        or run([*git, "merge-base", "--is-ancestor", commit, dataset_commit]).returncode != 0
        or run([*git, "diff", "--quiet", commit, dataset_commit, "--", *_HELIX_INPUTS]).returncode != 0
    ):
        raise ValueError("The held-out pin must descend from calibration with identical Helix inputs")
    return commit


def _check_v2_citations(rows: list[dict], helix: Path) -> None:
    oracle = load_oracle_facts(helix)
    source_ids = {
        "B": {record["record_id"] for record in load_visible_records(helix)},
        "C": {
            row["oracle_fact_id"]
            for group in ("entities", "financial_records", "relationships") for row in oracle[group]
        },
    }
    errors = []
    for row in rows:
        condition = row["condition"]
        answer = row["submission_parsed"]
        relationships = answer["task_relevant_relationships"]
        if not relationships or any(edge["relation_type"] not in RELATION_TYPES for edge in relationships):
            errors.append(f"{condition} did not demonstrate the declared relationship vocabulary")
        citation_lists = [answer["evidence_record_ids"], *(edge["supporting_record_ids"] for edge in relationships)]
        if any(not ids or not set(ids) <= source_ids[condition] for ids in citation_lists):
            errors.append(f"{condition} has missing citations or IDs outside its supplied source view")
    if errors:
        raise ValueError("Prompt v2 Helix check failed: " + ". ".join(errors))


def _verified_calibration(
    directory: Path, plan: dict, dataset_commit: str, *, prompt_v2: bool, root: Path, base_url: str,
) -> dict:
    manifest = strict_json_loads((directory / "manifest.json").read_bytes())
    receipt = strict_json_loads((directory / "receipt.json").read_bytes())
    if (
        manifest["mode"] != "valkyrie-adr0005-calibration"
        or manifest.get("submission_policy") != "adr-0005"
        or manifest.get("excluded_from_results") is not True
        or manifest.get("prompt_version", "v1") != ("v2" if prompt_v2 else "v1")
        or manifest["dataset_commit"] != dataset_commit
        or manifest["task_ids"] != [_TASK] or sorted(manifest["conditions"]) != ["B", "C"]
        or manifest["model_ids"] != plan["model_ids"]
        or manifest["provider_endpoint"] != base_url + "/chat/completions"
        or manifest["execution"] != plan["execution"]
        or any(manifest["limits"][key] != plan["limits"][key] for key in (
            "max_output_tokens", "max_tool_calls", "timeout_seconds",
        ))
        or receipt.get("ready_for_scoring") is not True
        or receipt["batch_id"] != manifest["batch_id"]
        or receipt["task_id"] != _TASK
        or manifest.get("response_format") not in (None, {"type": "json_object"})
    ):
        raise ValueError("Run settings do not match a successful ADR-0005 calibration")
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
            raise ValueError("Continuation requires two completed ADR-0005 calibration rows")
        parsed, extraction = extract_submission(row["submission_raw"])
        if (
            extraction != row["extraction"]
            or json.dumps(parsed, sort_keys=True) != json.dumps(row["submission_parsed"], sort_keys=True)
        ):
            raise ValueError("Calibration extraction does not match the raw response")
    if prompt_v2:
        _check_v2_citations(rows, root / "data/pilot/pilot_helix_001")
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
    heldout_after_calibration: Path | None = None,
    prompt_v2: bool = False,
    base_url: str | None = None,
) -> dict:
    pilot = pilot_after_calibration is not None
    heldout = heldout_after_calibration is not None
    if sum((calibration, json_calibration, pilot, heldout)) > 1:
        raise ValueError("Choose one ADR-0005 run mode")
    if prompt_v2 and not (calibration or heldout):
        raise ValueError("Prompt v2 is available for the Helix check and held-out only")
    reportable = pilot or heldout
    adr_0005 = calibration or json_calibration or reportable
    policy = "adr-0005" if adr_0005 else "strict-json"
    split = "heldout" if heldout else "pilot"
    if (
        plan["split"] != split or sorted(plan["conditions"]) != ["B", "C"]
        or plan["model_ids"] != [_MODEL] or plan["execution"]["smoke_task_id"] != _TASK
        or plan["execution"]["temperature"] != 0 or plan["execution"]["provider_seed"] is not None
        or plan["execution"]["max_provider_retries"] != 0 or plan["limits"]["max_tool_calls"] != 0
    ):
        raise ValueError(f"Use the single-model {_TASK} B/C plan")
    if adr_0005 and not reportable:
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
    base_url = resolve_base_url(base_url)
    calibration_dir = pilot_after_calibration or heldout_after_calibration
    if calibration_dir is not None:
        calibration_commit = dataset_commit
        if heldout:
            calibration_commit = _pinned_helix_calibration_commit(root, dataset_commit, calibration_dir)
        calibration_manifest = _verified_calibration(
            calibration_dir, plan, calibration_commit, prompt_v2=prompt_v2, root=root, base_url=base_url,
        )
        if pilot and len(plan["task_ids"]) != 9:
            raise ValueError("The promoted pilot must contain the nine configured pilot tasks")
        if batch_id == calibration_manifest["batch_id"]:
            raise ValueError("The reportable run needs a new batch ID")
        json_calibration = calibration_manifest["response_format"] == {"type": "json_object"}
    public_paths = ["data/manifest.json"]
    for task_id in plan["task_ids"] if reportable else [_TASK]:
        world_id = task_id.rsplit("_t", 1)[0]
        if not re.fullmatch(rf"{split}_[a-z0-9]+_[0-9]{{3}}", world_id):
            raise ValueError(f"Invalid {split} environment ID")
        public_paths.extend((f"data/{split}/{world_id}/visible", f"data/{split}/{world_id}/oracle"))
    if heldout:
        public_paths.extend(_HELIX_INPUTS)
    if check_output(["git", "-C", str(root), "status", "--porcelain", "--", *public_paths], text=True):
        raise ValueError("Model inputs differ from the pinned export")
    dataset = json.loads((root / "data/manifest.json").read_text(encoding="utf-8"))
    if heldout:
        heldout_tasks = [
            task_id
            for world in dataset["environments"] if world["split"] == "heldout"
            for task_id in world["task_ids"]
        ]
        if len(heldout_tasks) != 24 or sorted(plan["task_ids"]) != sorted(heldout_tasks):
            raise ValueError("The held-out plan must match all 24 tasks in the pinned dataset")
    bundle_plan = plan if reportable else {**plan, "task_ids": [_TASK], "logical_run_count": 2}
    prepared = prepare_batch_inputs(bundle_plan, root, policy=policy, prompt_v2=prompt_v2)
    module_root = Path(__file__).resolve().parent
    code_hash = hashlib.sha256()
    for name in (*_BUNDLE_MODULES, "managed_agent.py"):
        code_hash.update(name.encode() + b"\0" + (module_root / name).read_bytes())
    provenance = {
        "provider_endpoint": base_url + "/chat/completions",
        "prompt_template_sha256": {
            condition: prompt_template_hash(condition, policy=policy, prompt_v2=prompt_v2)
            for condition in ("B", "C")
        },
        "rendered_prompt_sha256": {
            (f"{task_id}/{condition}" if reportable else condition): hashlib.sha256(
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
    if not reportable:
        provenance["reserved_smoke_usd_cents"] = 2 * request_ceiling_cents
    mode = "valkyrie-adr0005-calibration" if adr_0005 else "valkyrie-live-smoke"
    if adr_0005:
        provenance.update(
            submission_policy=policy, excluded_from_results=not reportable,
            response_format={"type": "json_object"} if json_calibration else None,
            adr_0005_prompt_instruction=ADR_0005_PROMPT_INSTRUCTION,
        )
    if prompt_v2:
        provenance.update(prompt_version="v2", prompt_v2_instructions=list(PROMPT_V2_INSTRUCTIONS))
    if reportable:
        mode = f"valkyrie-adr0005-{split}"
        helix = prepared if pilot else prepare_batch_inputs(
            {**plan, "split": "pilot", "task_ids": [_TASK], "logical_run_count": 2},
            root, policy=policy, prompt_v2=prompt_v2,
        )
        for condition in ("B", "C"):
            prompt = hashlib.sha256(helix[_TASK, condition].prompt.encode()).hexdigest()
            if prompt != calibration_manifest["rendered_prompt_sha256"][condition]:
                raise ValueError("Helix prompts differ from the successful calibration")
        provenance["calibration_batch_id"] = calibration_manifest["batch_id"]
        provenance["calibration_config_hash"] = calibration_manifest["config_hash"]
        provenance[f"reserved_{split}_usd_cents"] = bundle_plan["logical_run_count"] * request_ceiling_cents
    if heldout:
        provenance.update(
            calibration_dataset_commit=calibration_commit,
            calibration_rendered_prompt_sha256=calibration_manifest["rendered_prompt_sha256"],
            conditions_omitted=["A"],
            relationship_and_evidence_metrics_interpretable=prompt_v2,
        )
    runner_commit = check_output(
        ["git", "-C", str(module_root), "rev-parse", "HEAD"], text=True,
    ).strip()
    manifest = draft_manifest(
        {**bundle_plan, **provenance}, batch_id=batch_id, git_commit=runner_commit,
        dataset_version=dataset["dataset_version"], dataset_hash=dataset["dataset_hash"],
        seed=plan["execution"]["schedule_seed"], max_provider_retries=0,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    manifest.update(provenance, mode=mode)
    destination.mkdir()
    agent_name = _AGENT_NAME
    if reportable:
        agent_name = f"revenuescope-adr0005-{split}"
    elif adr_0005:
        suffix = "-json" if json_calibration else ""
        agent_name = f"revenuescope-helix-calibration{suffix}"
    if prompt_v2:
        agent_name += "-v2"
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
        if reportable:
            prefix = task_id.replace("_", "-")
        elif adr_0005:
            prefix = "helix-t02-json-calibration" if json_calibration else "helix-t02-calibration"
            if prompt_v2:
                prefix += "-v2"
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
            "base_url": base_url, "manifest": manifest,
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
    parser.add_argument("--prompt-v2", action="store_true")
    parser.add_argument(
        "--base-url", default=None,
        help=f"OpenAI-compatible model base URL (default: ${PROVIDER_BASE_URL_ENV})",
    )
    calibration = parser.add_mutually_exclusive_group()
    calibration.add_argument("--calibration", action="store_true")
    calibration.add_argument("--json-calibration", action="store_true")
    calibration.add_argument("--pilot-after-calibration", type=Path)
    calibration.add_argument("--heldout-after-calibration", type=Path)
    args = parser.parse_args()
    split = "heldout" if args.heldout_after_calibration is not None else "pilot"
    plan = preview_plan(args.config, split=split, condition_list="B,C")
    build_bundle(
        plan, root=args.dataset_root, destination=args.output, dataset_commit=args.dataset_commit,
        batch_id=args.batch_id, request_ceiling_cents=args.request_ceiling_cents,
        calibration=args.calibration, json_calibration=args.json_calibration,
        pilot_after_calibration=args.pilot_after_calibration,
        heldout_after_calibration=args.heldout_after_calibration,
        prompt_v2=args.prompt_v2, base_url=args.base_url,
    )
    count = plan["logical_run_count"] if args.pilot_after_calibration or args.heldout_after_calibration else 2
    print(f"Prepared {count} local cells at {args.output}. No files were uploaded.")


if __name__ == "__main__":
    main()
