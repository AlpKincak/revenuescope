"""Stage a budgeted GPT-5 mini smoke or held-out B batch for Valkyrie."""

import argparse
import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from subprocess import check_output

from .chat_provider import VERCEL_GATEWAY_URL
from .managed_bundle import _AGENT_NAME, _BUNDLE_MODULES, _CONTRACT, _TASK
from .managed_collect import _read_cell
from .schedule import draft_manifest


_MODEL = "openai/gpt-5-mini"
_ROUTE = "openai"
_OUTPUT_TOKENS = 8192
_BUDGET_USD_MICROS = 1_000_000
_INPUT_USD_PER_MILLION = 0.25
_OUTPUT_USD_PER_MILLION = 2
_SANDBOX_RESERVE_USD_MICROS = 10_000


def _reserve(prompt: str) -> int:
    # UTF-8 bytes plus framing overhead conservatively estimate input tokens.
    input_tokens = len(prompt.encode("utf-8")) + 512
    return (input_tokens + 3) // 4 + 2 * _OUTPUT_TOKENS + _SANDBOX_RESERVE_USD_MICROS


def stage_bundle(source: Path, destination: Path, *, smoke: Path | None = None) -> dict:
    parent = json.loads((source / "manifest.json").read_bytes())
    smoke_only = smoke is None
    is_smoke_source = parent.get("mode") == "valkyrie-adr0005-calibration"
    if parent.get("prompt_version") != "v2" or is_smoke_source != smoke_only:
        raise ValueError("Use the pinned v2 Helix bundle for smoke or the pinned v2 held-out bundle for evaluation")
    cells = {}
    for path in sorted((source / "dataset").glob("*-b/environment/smoke-cell.json")):
        cell = json.loads(path.read_bytes())
        task = cell["task"]["task_id"]
        prompt_hash = hashlib.sha256(cell["prompt"].encode()).hexdigest()
        if (
            cell["manifest"] != parent or cell["condition"] != "B"
            or prompt_hash != parent["rendered_prompt_sha256"]["B" if smoke_only else f"{task}/B"]
            or task in cells
        ):
            raise ValueError("Source cell does not match the pinned B prompt")
        cells[task] = (path, cell, prompt_hash)
    if set(cells) != (set([_TASK]) if smoke_only else set(parent["task_ids"])) or len(cells) != (1 if smoke_only else 24):
        raise ValueError("Unexpected number or identity of source cells")

    reserve = sum(_reserve(cell["prompt"]) for _, cell, _ in cells.values())
    timeout = parent["limits"]["timeout_seconds"]
    batch_id = "vercel-gpt5mini-helix-smoke" if smoke_only else "vercel-gpt5mini-heldout-b"
    if smoke is not None:
        smoke_manifest = json.loads((smoke / "manifest.json").read_bytes())
        raw, receipt = _read_cell(smoke_manifest, _TASK, "B", smoke)
        if (
            smoke_manifest["batch_id"] != "vercel-gpt5mini-helix-smoke"
            or smoke_manifest["gateway_route"] != _ROUTE
            or smoke_manifest["provider_endpoint"] != VERCEL_GATEWAY_URL + "/chat/completions"
            or smoke_manifest["model_ids"] != [_MODEL]
            or smoke_manifest["prompt_version"] != parent["prompt_version"]
            or smoke_manifest["limits"]["max_output_tokens"] != _OUTPUT_TOKENS
            or smoke_manifest["limits"]["timeout_seconds"] != timeout
            or smoke_manifest["pricing_usd_per_million"] != {"input": _INPUT_USD_PER_MILLION, "output": _OUTPUT_USD_PER_MILLION}
            or receipt["status"] != "completed" or receipt["finish_reason"] != "stop"
            or any(json.loads(raw)["usage"].get(key) is None for key in ("input_tokens", "output_tokens"))
            or json.loads(raw)["usage"]["output_tokens"] > _OUTPUT_TOKENS
        ):
            raise ValueError("A successful, metered smoke request with matching settings is required")
        reserve += smoke_manifest["reserved_usd_micros"]
    if reserve > _BUDGET_USD_MICROS:
        raise ValueError("Smoke and proposed evaluation exceed the $1 reservation")

    provenance = {
        "mode": "valkyrie-adr0005-calibration" if smoke_only else "valkyrie-adr0005-heldout",
        "submission_policy": "adr-0005",
        "excluded_from_results": smoke_only,
        "response_format": None,
        "gateway_route": _ROUTE,
        "provider_endpoint": VERCEL_GATEWAY_URL + "/chat/completions",
        "prompt_version": parent["prompt_version"],
        "prompt_v2_instructions": parent["prompt_v2_instructions"],
        "adr_0003_date_instruction": parent["adr_0003_date_instruction"],
        "adr_0005_prompt_instruction": parent["adr_0005_prompt_instruction"],
        "prompt_template_sha256": {"B": parent["prompt_template_sha256"]["B"]},
        "rendered_prompt_sha256": {f"{task}/B": value[2] for task, value in cells.items()},
        "dataset_commit": parent["dataset_commit"],
        "execution": {**parent["execution"], "temperature": None},
        "conditions_omitted": ["A", "C"],
        "pricing_usd_per_million": {"input": _INPUT_USD_PER_MILLION, "output": _OUTPUT_USD_PER_MILLION},
        "reserved_usd_micros": reserve,
        "budget_usd_micros": _BUDGET_USD_MICROS,
    }
    module_root = Path(__file__).resolve().parent
    agent_files = (*_BUNDLE_MODULES, "managed_agent.py")
    code_hash = hashlib.sha256()
    for name in agent_files:
        code_hash.update(name.encode() + b"\0" + (module_root / name).read_bytes())
    provenance["runner_source_sha256"] = code_hash.hexdigest()
    plan = {
        **provenance, "split": parent["split"], "task_ids": list(cells), "model_ids": [_MODEL],
        "conditions": ["B"],
        "limits": {"max_output_tokens": _OUTPUT_TOKENS, "max_tool_calls": 0,
                   "timeout_seconds": timeout, "budget_usd_cents": 100},
    }
    manifest = draft_manifest(
        plan, batch_id=batch_id,
        git_commit=check_output(["git", "-C", str(module_root), "rev-parse", "HEAD"], text=True).strip(),
        dataset_version=parent["dataset_version"], dataset_hash=parent["dataset_hash"],
        seed=parent["seed"], max_provider_retries=0, created_at=datetime.now(timezone.utc).isoformat(),
    )
    manifest.update(provenance)

    destination.mkdir()
    agent_name = batch_id
    agent = destination / agent_name
    package = agent / "revenuescope/runner"
    package.mkdir(parents=True)
    (package.parent / "__init__.py").touch()
    for name in _BUNDLE_MODULES:
        shutil.copy2(module_root / name, package / name)
    shutil.copy2(module_root / "managed_agent.py", agent / "run_agent.py")
    (agent / "contract.yaml").write_text(
        _CONTRACT.replace(_AGENT_NAME, agent_name).replace("modal-model-key", "vercel-ai-gateway-key"),
        encoding="utf-8",
    )
    data = destination / "dataset"
    data.mkdir()
    for name in ("harbor.yaml", "metric.py", "score_types.json"):
        shutil.copy2(source / "dataset" / name, data / name)
    shutil.copytree(source / "dataset/samples", data / "samples")
    for path, cell, _ in cells.values():
        task_dir = data / path.parents[1].name
        shutil.copytree(path.parents[1], task_dir)
        staged = {**cell, "base_url": VERCEL_GATEWAY_URL, "manifest": manifest}
        (task_dir / path.relative_to(path.parents[1])).write_text(json.dumps(staged) + "\n", encoding="utf-8")
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verified-smoke-cell", type=Path)
    args = parser.parse_args()
    manifest = stage_bundle(args.source, args.output, smoke=args.verified_smoke_cell)
    print(f"Staged {len(manifest['planned_cells'])} cells; reserved ${manifest['reserved_usd_micros'] / 1e6:.4f}.")


if __name__ == "__main__":
    main()
