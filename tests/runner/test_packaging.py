"""ADR-0007 A9 (H1): the generated Valkyrie entry point runs in an environment that cannot import the checkout.

The bundle is built by the real builder, copied away from the repository, and executed the way the contract's run
command does (``python3 run_agent.py``), with ``-E -s`` (no PYTHON* variables, no user site), from a fresh virtual
environment holding only the pinned third-party dependency. ``-I`` is not used: since Python 3.11 it also drops the
script's own folder from ``sys.path``, which the sandbox command does not. A simulated provider (an endpoint under the reserved
``.invalid`` domain, scripted responses) exercises startup, execution, an interruption and artifact generation; the
collector then verifies the artifacts against the manifest, runner identity included."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.runner.matched import load_plan
from revenuescope.runner.matched_bundle import BUNDLE_FILES, build_matched_bundle
from revenuescope.runner.matched_collect import collect_matched
from revenuescope.runner.package import closure
from tests.runner.test_matched import ANSWER, ROOT, plan_data

JSONSCHEMA = "jsonschema==4.26.0"          # the version the task Dockerfile pins


@pytest.fixture(scope="module")
def isolated_python(tmp_path_factory):
    """A virtual environment with jsonschema only (never revenuescope), built offline from the uv cache when possible."""
    uv = shutil.which("uv")
    if uv is None:
        pytest.skip("uv is needed to build the isolated environment")
    venv = tmp_path_factory.mktemp("venv") / "env"
    subprocess.run([uv, "venv", "--quiet", "--python", f"{sys.version_info.major}.{sys.version_info.minor}", str(venv)],
                   check=True, capture_output=True)
    python = venv / "bin" / "python"
    for extra in (["--offline"], []):
        done = subprocess.run([uv, "pip", "install", "--quiet", "--python", str(python), *extra, JSONSCHEMA],
                              capture_output=True, text=True)
        if done.returncode == 0:
            break
    else:
        pytest.fail(f"Could not build the isolated environment: {done.stderr[-500:]}")
    probe = subprocess.run([str(python), "-I", "-c", "import revenuescope"], capture_output=True, text=True,
                           cwd=venv.parent)
    assert probe.returncode != 0, "the isolated environment must not see the checkout"
    return python


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("bundle")
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    plan = load_plan(plan_data(task_ids=["dev_atlas_001_t01"], conditions=["A", "B"], repetitions=1))
    manifest = build_matched_bundle(plan, ROOT, tmp / "bundle", batch_id="pack", dataset_commit=commit,
                                    secret_name="sim-secret")
    away = tmp / "elsewhere"                            # a copy outside the repository tree
    shutil.copytree(tmp / "bundle", away)
    return {"tmp": tmp, "dir": away, "manifest": manifest}


def agent_dir(bundle):
    return bundle["dir"] / "agent" / bundle["manifest"]["agent_name"]


def cell_file(bundle, condition):
    for run_id, spec in bundle["manifest"]["cells"].items():
        if f"/{condition}/" in run_id:
            return run_id, spec, bundle["dir"] / "datasets" / spec["dataset"] / spec["cell"] / "environment/cell.json"
    raise AssertionError(condition)


def run_entry(python, bundle, cell_path, responses, output, tmp):
    script = tmp / f"responses-{output.name}.json"
    script.write_text(json.dumps(responses))
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTHON", "VIRTUAL_ENV", "UV_"))}
    env.update(REVENUESCOPE_CELL_PATH=str(cell_path), REVENUESCOPE_OUTPUT_DIR=str(output),
               REVENUESCOPE_SIMULATED_RESPONSES=str(script))
    cell = json.loads(cell_path.read_text())
    return subprocess.run([str(python), "-E", "-s", "run_agent.py", "problem.md", "--model", cell["model_id"]],
                          cwd=agent_dir(bundle), env=env, capture_output=True, text=True)


def reply(message, finish="stop"):
    return {"id": "sim", "choices": [{"message": message, "finish_reason": finish}],
            "usage": {"prompt_tokens": 40, "completion_tokens": 6}}


def test_the_bundle_carries_the_computed_runtime_closure(bundle):
    agent = agent_dir(bundle)
    assert set(BUNDLE_FILES) == set(closure("revenuescope.runner.matched_agent"))
    for rel in BUNDLE_FILES:
        assert (agent / rel).is_file(), rel
    for module in ("encoding.py", "spend.py", "package.py", "lineage.py"):     # the audit's missing modules, and A9's
        assert (agent / "revenuescope/runner" / module).is_file()


def test_the_entry_point_imports_only_from_the_bundle(isolated_python, bundle):
    done = subprocess.run([str(isolated_python), "-E", "-s", "-c",
                           "import revenuescope, revenuescope.runner.matched_agent as m; print(revenuescope.__file__)"],
                          cwd=agent_dir(bundle), capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert Path(done.stdout.strip()).resolve().is_relative_to(agent_dir(bundle).resolve())


def test_packaged_startup_execution_interruption_and_artifacts(isolated_python, bundle):
    tmp = bundle["tmp"]
    download = tmp / "download"
    a_id, a_spec, a_cell = cell_file(bundle, "A")
    b_id, b_spec, b_cell = cell_file(bundle, "B")
    search = reply({"role": "assistant", "content": None, "tool_calls": [
        {"id": "c1", "type": "function", "function": {"name": "search_crm", "arguments": '{"query": "Atlas"}'}}]},
        "tool_calls")
    submit = reply({"role": "assistant", "content": None, "tool_calls": [
        {"id": "c2", "type": "function", "function": {"name": "submit_answer",
                                                      "arguments": json.dumps({"answer": ANSWER})}}]}, "tool_calls")
    done = run_entry(isolated_python, bundle, a_cell, [search, submit], download / a_spec["cell"] / "scope", tmp)
    assert done.returncode == 0, done.stderr
    interrupted = run_entry(isolated_python, bundle, b_cell, [], download / b_spec["cell"] / "scope", tmp)
    assert interrupted.returncode == 0, interrupted.stderr      # the provider failed: an infrastructure row, not a crash
    a_row = json.loads((download / a_spec["cell"] / "scope/raw.jsonl").read_text())
    b_row = json.loads((download / b_spec["cell"] / "scope/raw.jsonl").read_text())
    assert a_row["status"] == "completed" and len(a_row["tool_trace"]) == 2
    assert b_row["status"] == "provider_error" and b_row["error"] == "Simulated provider has no further responses"
    for spec in (a_spec, b_spec):
        scope = download / spec["cell"] / "scope"
        assert {p.name for p in scope.iterdir()} >= {"raw.jsonl", "transcript.json", "cell-sha256.txt"}
    receipt = collect_matched(manifest=bundle["dir"] / "manifest.json", downloaded=download, root=ROOT,
                              destination=tmp / "collected", require_complete=True)
    assert receipt["batch_complete"] and receipt["statuses"] == {"completed": 1, "provider_error": 1}
    transcript = json.loads((download / a_spec["cell"] / "scope/transcript.json").read_text())
    assert transcript["runner_source_sha256"] == bundle["manifest"]["runner_source_sha256"]


def test_the_packaged_entry_point_refuses_a_real_provider_before_any_request(isolated_python, bundle, tmp_path):
    _, _, b_cell = cell_file(bundle, "B")
    cell = json.loads(b_cell.read_text())
    cell["profile"]["base_url"] = "https://api.example.com/v1"
    real = tmp_path / "cell.json"
    real.write_text(json.dumps(cell))
    done = run_entry(isolated_python, bundle, real, [], tmp_path / "out", tmp_path)
    assert done.returncode == 2 and "disabled" in done.stderr
    assert not (tmp_path / "out").exists()
