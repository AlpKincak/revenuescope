"""The managed bundle's model endpoint is configuration, and calibration continuations keep their recorded endpoint."""

import json
import os
import re
import sys
from pathlib import Path

import pytest

from revenuescope.runner import managed_agent, managed_bundle
from revenuescope.runner.managed_bundle import PROVIDER_BASE_URL_ENV, build_bundle, resolve_base_url
from revenuescope.runner.managed_collect import collect_pair
from revenuescope.runner.mock import ProviderResponse
from revenuescope.runner.plan import preview_plan

ENDPOINT_A = "https://endpoint-a.example/v1"
ENDPOINT_B = "https://endpoint-b.example/v1"


def test_no_endpoint_is_built_into_the_runner():
    source = Path(managed_bundle.__file__).read_text(encoding="utf-8")
    assert "modal.direct" not in source
    assert not re.search(r"https://[A-Za-z0-9]", source), "an endpoint URL is hard-coded"


def test_endpoint_is_required():
    with pytest.raises(ValueError, match=PROVIDER_BASE_URL_ENV):
        resolve_base_url(environ={})
    with pytest.raises(ValueError, match=PROVIDER_BASE_URL_ENV):
        resolve_base_url(environ={PROVIDER_BASE_URL_ENV: "  "})


def test_argument_overrides_environment_and_trailing_slash_is_dropped():
    env = {PROVIDER_BASE_URL_ENV: ENDPOINT_B}
    assert resolve_base_url(environ=env) == ENDPOINT_B
    assert resolve_base_url(ENDPOINT_A + "/", environ=env) == ENDPOINT_A


@pytest.mark.parametrize("url", [
    "http://endpoint.example/v1", "https://user:secret@endpoint.example/v1", "https://endpoint.example/v1?key=x",
    "https://endpoint.example/v1#frag", "ftp://endpoint.example/v1", "https:///v1",
])
def test_unsafe_endpoints_are_rejected(url):
    with pytest.raises(ValueError, match="https:// URL without credentials"):
        resolve_base_url(url, environ={})


def test_cli_passes_base_url(monkeypatch, tmp_path):
    seen = {}
    monkeypatch.setattr(managed_bundle, "preview_plan", lambda *a, **k: {"logical_run_count": 2})
    monkeypatch.setattr(managed_bundle, "build_bundle", lambda plan, **kwargs: seen.update(kwargs) or {})
    monkeypatch.setattr(sys, "argv", [
        "managed_bundle", "--config", "c.json", "--dataset-root", str(tmp_path), "--dataset-commit", "0" * 40,
        "--output", str(tmp_path / "out"), "--batch-id", "b", "--request-ceiling-cents", "2",
        "--calibration", "--base-url", ENDPOINT_A,
    ])
    managed_bundle.main()
    assert seen["base_url"] == ENDPOINT_A


def test_bundle_records_the_configured_endpoint_and_continuations_must_match_it(tmp_path, monkeypatch):
    export = os.environ.get("REVENUESCOPE_EXPORT_ROOT")
    if not export:
        pytest.skip("Requires Alp's pinned export")
    pytest.importorskip("revenuescope.data.io")
    from subprocess import check_output

    monkeypatch.delenv(PROVIDER_BASE_URL_ENV, raising=False)
    root = Path(export)
    pin = check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    config = Path(__file__).resolve().parents[2] / "configs/helix.adr-0005-calibration.json"
    plan = preview_plan(config, split="pilot", condition_list="B,C")
    common = {"root": root, "dataset_commit": pin, "request_ceiling_cents": 2}
    with pytest.raises(ValueError, match=PROVIDER_BASE_URL_ENV):
        build_bundle(plan, destination=tmp_path / "unconfigured", batch_id="t-none", calibration=True, **common)

    bundle = tmp_path / "calibration"
    manifest = build_bundle(plan, destination=bundle, batch_id="t-cal", calibration=True, base_url=ENDPOINT_A, **common)
    assert manifest["provider_endpoint"] == ENDPOINT_A + "/chat/completions"
    cells = sorted(bundle.glob("dataset/*/environment/smoke-cell.json"))
    assert {json.loads(c.read_text(encoding="utf-8"))["base_url"] for c in cells} == {ENDPOINT_A}

    class FakeProvider:
        def __init__(self, **kwargs):
            assert kwargs["base_url"] == ENDPOINT_A

        def run(self, prompt):
            return ProviderResponse(
                '{"included_record_ids":[],"total_usd_cents":0,"evidence_record_ids":[],'
                '"task_relevant_relationships":[]}', finish_reason="stop", elapsed_ms=1,
            )

    monkeypatch.setattr(managed_agent, "ChatCompletionsProvider", FakeProvider)
    monkeypatch.setattr(managed_agent, "HISTORICAL_EXECUTION_ENABLED", True)   # legacy re-check only (A10)
    for path in cells:
        cell = json.loads(path.read_text(encoding="utf-8"))
        managed_agent.run_cell(cell, model_id=plan["model_ids"][0], api_key="fake", output=tmp_path / cell["condition"])
    collect_pair(manifest=bundle / "manifest.json", b_artifacts=tmp_path / "B", c_artifacts=tmp_path / "C",
                 destination=tmp_path / "handoff")

    pilot_plan = preview_plan(config.with_name("pilot.proposed.json"), split="pilot", condition_list="B,C")
    after = {**common, "pilot_after_calibration": tmp_path / "handoff"}
    with pytest.raises(ValueError, match="settings do not match"):
        build_bundle(pilot_plan, destination=tmp_path / "other-endpoint", batch_id="t-p1", base_url=ENDPOINT_B, **after)
    promoted = build_bundle(pilot_plan, destination=tmp_path / "pilot", batch_id="t-p2", base_url=ENDPOINT_A, **after)
    assert promoted["provider_endpoint"] == ENDPOINT_A + "/chat/completions"


def test_recorded_historical_endpoints_remain_valid_configuration():
    # Continuing from a stored calibration means configuring the endpoint its manifest recorded; every unredacted
    # endpoint in the stored manifests must be accepted and reproduce the recorded value exactly.
    results = Path(__file__).resolve().parents[2] / "results"
    recorded = set()
    for path in results.glob("*/raw/manifest.json"):
        endpoint = json.loads(path.read_text(encoding="utf-8")).get("provider_endpoint", "")
        if endpoint.startswith("https://") and endpoint.endswith("/chat/completions"):
            recorded.add(endpoint)
    assert recorded
    for endpoint in recorded:
        assert resolve_base_url(endpoint.removesuffix("/chat/completions"), environ={}) + "/chat/completions" == endpoint
