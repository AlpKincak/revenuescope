"""Build local Valkyrie bundles for a matched A/B/C plan (ADR-0006). Nothing is uploaded and no model is called.

Layout::

    <destination>/manifest.json                      the matched manifest (protocol, profiles, schedule, hashes)
    <destination>/agent/<agent-name>/                 contract.yaml, run_agent.py and the bundled runner modules
    <destination>/datasets/<model-slug>/<cell>/       one Harbor task per cell (task × condition × repetition)

There is one dataset per model, because a Valkyrie run uses one model. Each cell's ``environment/cell.json`` holds the
prompt and, for Condition A only, that world's visible records. No answer key, oracle file (except through C's prompt)
or credential is written. The model key is a Valkyrie secret, named in the contract.

    python -m revenuescope.runner.matched_bundle --plan plan.json --dataset-root . --dataset-commit <sha> \\
        --batch-id <id> --output <dir> --secret <valkyrie-secret-name>
"""

import argparse
import hashlib
import json
import re
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from subprocess import check_output

from .agent_loop import sha256_text
from .matched import MatchedPlan, load_plan, matched_manifest, prepare_inputs, schedule
from .matched_agent import CELL_SCHEMA
from .package import MATCHED_ENTRY, PACKAGE_ROOT, closure, runner_identity

PINNED_IMAGE = "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
# ADR-0007 A9: the runtime closure of the managed entry point, computed from its imports (package.py); the earlier
# hand-written list missed ``encoding`` and ``spend``.
BUNDLE_FILES = tuple(closure(MATCHED_ENTRY))
BUNDLE_MODULES = tuple(Path(rel).name for rel in BUNDLE_FILES if rel.startswith("revenuescope/runner/"))
_VERIFIER_DETAILS = '{"status":"success","scores":{"transport_only":{"value":0}}}'


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def cell_name(task_id: str, model_id: str, condition: str, repeat: int) -> str:
    return f"{slug(task_id)}-{slug(model_id)}-{condition.lower()}-r{repeat}"


def runner_source_sha256() -> str:
    """The runner identity (A9): a hash over the bundled closure's paths and bytes."""
    return runner_identity(MATCHED_ENTRY)


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _check_pin(root: Path, plan: MatchedPlan, dataset_commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", dataset_commit):
        raise ValueError("Specify the full dataset commit")
    if check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() != dataset_commit:
        raise ValueError("Dataset checkout does not match the dataset commit")
    names = {t.rsplit("_t", 1)[0] for t in plan.task_ids}
    worlds = {("fixtures/atlas" if name == "dev_atlas_001" else f"data/{plan.split}/{name}") for name in names}
    index = "data/manifest.json" if plan.protocol.dataset == "v0.1.1" else "index.json"   # v0.2: the dataset index
    paths = [index] + [f"{w}/{part}" for w in sorted(worlds) for part in ("visible", "oracle")]
    if check_output(["git", "-C", str(root), "status", "--porcelain", "--", *paths], text=True):
        raise ValueError("Model inputs differ from the pinned dataset commit")


def write_agent(destination: Path, agent_name: str, secret_name: str) -> Path:
    module_root = Path(__file__).resolve().parent
    agent = destination / "agent" / agent_name
    _write(agent / "contract.yaml", f"""name: {agent_name}
install_cmd: ""
run_cmd: python3 /bundle/{agent_name}/run_agent.py "{{problem_statement_path}}" --model "{{model}}"
final_output: /logs/revenuescope-matched
output_artifacts:
  - {{path: scope/raw.jsonl, source: /logs/revenuescope-matched/raw.jsonl, required: true}}
  - {{path: scope/transcript.json, source: /logs/revenuescope-matched/transcript.json, required: true}}
  - {{path: scope/cell-sha256.txt, source: /logs/revenuescope-matched/cell-sha256.txt, required: true}}
secrets:
  OPENAI_API_KEY: {secret_name}
defaults:
  model: {{type: str, required: true}}
""")
    _write(agent / "run_agent.py", (module_root / "matched_agent.py").read_text(encoding="utf-8"))
    for rel in BUNDLE_FILES:
        _write(agent / rel, (PACKAGE_ROOT / rel).read_text(encoding="utf-8"))
    return agent


def write_task(task: Path, name: str, cell: dict, timeout_seconds: int) -> None:
    """One Harbor task folder for one cell."""
    _write(task / "instruction.md", "Run the prepared RevenueScope matched cell at `/workspace/cell.json`.\n")
    _write(task / "task.toml", f"""schema_version = "1.3"

[task]
name = "team16/{name}"

[metadata.valkyrie]
verifier_result_file = "details.json"

[agent]
timeout_sec = {float(timeout_seconds)}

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
    _write(task / "environment/Dockerfile", f"FROM {PINNED_IMAGE}\nRUN pip install --no-cache-dir jsonschema==4.26.0\n"
                                            "WORKDIR /workspace\nCOPY cell.json /workspace/cell.json\n")
    _write(task / "environment/cell.json", json.dumps(cell, ensure_ascii=False, sort_keys=True) + "\n")
    _write(task / "tests/Dockerfile", f"FROM {PINNED_IMAGE}\nCOPY test.sh /tests/test.sh\n")
    _write(task / "tests/test.sh", "#!/bin/sh\nset -eu\nmkdir -p /logs/verifier\n"
                                   "# Neutral transport result, not a benchmark score: rows are graded offline.\n"
                                   f"printf '%s\\n' '{_VERIFIER_DETAILS}' > /logs/verifier/details.json\n"
                                   "printf '%s\\n' '{\"reward\":0,\"transport_only\":0}' > /logs/verifier/reward.json\n")
    (task / "tests/test.sh").chmod(0o755)


def write_dataset_files(data: Path) -> None:
    _write(data / "score_types.json", json.dumps({"transport_only": {
        "unit": "count", "description": "Placeholder; the raw rows are graded offline by the frozen grader"}}) + "\n")
    _write(data / "metric.py", "import argparse\nfrom pathlib import Path\n\nparser = argparse.ArgumentParser()\n"
                               "parser.add_argument(\"-i\", required=True)\nparser.add_argument(\"-o\", type=Path, required=True)\n"
                               "args = parser.parse_args()\nargs.o.write_text('{\"transport_only\":0}', encoding=\"utf-8\")\n")
    _write(data / "harbor.yaml", "datasets:\n  - path: .\nmetrics:\n  - type: uv-script\n    kwargs:\n      script_path: metric.py\n")
    _write(data / "samples/details.json", _VERIFIER_DETAILS + "\n")
    _write(data / "samples/reward.json", '{"reward":0,"transport_only":0}\n')


def cell_timeout(cell: dict) -> int:
    profile = cell["profile"]
    return profile["run_timeout_seconds"] + 60 if cell["condition"] == "A" else profile["request_timeout_seconds"] + 60


def build_matched_bundle(plan: MatchedPlan, root: Path, destination: Path, *, batch_id: str, dataset_commit: str,
                         secret_name: str, created_at: str | None = None) -> dict:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", secret_name):
        raise ValueError("Name the Valkyrie secret that holds the model key (lowercase letters, digits, hyphens)")
    real = [p.profile_id for p in plan.profiles if not p.simulated]
    if real:     # A10: paid managed execution is disabled; no bundle is built for a real provider
        raise ValueError(f"Managed execution against a real provider is disabled (ADR-0007 A10): {real}")
    _check_pin(root, plan, dataset_commit)
    if destination.exists():
        raise ValueError("The bundle destination must not exist yet")
    prepared = prepare_inputs(plan, root)
    module_root = Path(__file__).resolve().parent
    git_commit = check_output(["git", "-C", str(module_root), "rev-parse", "HEAD"], text=True).strip()
    manifest = matched_manifest(plan, prepared, batch_id=batch_id, root=root, git_commit=git_commit,
                                created_at=created_at or datetime.now(timezone.utc).isoformat())
    manifest.update(dataset_commit=dataset_commit, runner_source_sha256=runner_source_sha256(),
                    model_secret_name=secret_name, cells={})
    agent_name = f"revenuescope-matched-{slug(batch_id)}"[:63]
    manifest["agent_name"] = agent_name
    write_agent(destination, agent_name, secret_name)
    for run in schedule(plan, batch_id):
        item, records = prepared[run.task_id, run.condition]
        profile = plan.profile(run.model_id)
        name = cell_name(run.task_id, run.model_id, run.condition, run.repeat_index)
        cell = {
            "schema": CELL_SCHEMA, "batch_id": batch_id, "run_id": run.run_id, "task": asdict(item.task),
            "model_id": run.model_id, "condition": run.condition, "repeat_index": run.repeat_index,
            "attempt_index": 0, "prompt": item.prompt, "prompt_sha256": sha256_text(item.prompt),
            "profile": profile.to_dict(), "profile_sha256": profile.sha256, "limits": dict(plan.protocol.limits),
            "search_policy_sha256": plan.protocol.policy.sha256, "protocol": plan.protocol.config(),
            "visible_records": records if run.condition == "A" else None,
        }
        manifest["cells"][run.run_id] = {"dataset": slug(run.model_id), "cell": name, "attempt_index": 0,
                                         "cell_sha256": sha256_text(json.dumps(cell, sort_keys=True))}
        write_task(destination / "datasets" / slug(run.model_id) / name, name, cell, cell_timeout(cell))
    for model in plan.model_ids:
        write_dataset_files(destination / "datasets" / slug(model))
    _write(destination / "manifest.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--dataset-root", type=Path, required=True)
    parser.add_argument("--dataset-commit", required=True)
    parser.add_argument("--batch-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--secret", required=True, help="Valkyrie secret holding the model API key")
    args = parser.parse_args()
    manifest = build_matched_bundle(load_plan(args.plan), args.dataset_root, args.output, batch_id=args.batch_id,
                                    dataset_commit=args.dataset_commit, secret_name=args.secret)
    print(f"Prepared {len(manifest['cells'])} local cells at {args.output}. Nothing was uploaded; no model was called.")


if __name__ == "__main__":
    main()
