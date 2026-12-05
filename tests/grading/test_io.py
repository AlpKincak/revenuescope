import copy
import json
import subprocess
import sys

import pytest

from revenuescope.grading.io import grade_rows, read_jsonl, select_attempts, write_jsonl
from revenuescope.grading.scorer import ArtifactError, strict_loads
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.records import run_mock_attempt


def test_layla_mock_rows_direct_ingestion(bundle):
    output = subprocess.run([sys.executable, "-m", "revenuescope.runner", "--mock"],
                            capture_output=True, text=True, check=True)
    rows = [json.loads(line) for line in output.stdout.splitlines()]
    good, bad, malformed, provider = grade_rows(rows, bundle)
    assert good["exact_scope"] is True and good["strict_success"] is True
    assert bad["numerical_correct"] is True and bad["exact_scope"] is False
    assert bad["normalized_scope_error"] == 0.75
    assert malformed["exact_scope"] is False and malformed["f1"] is None
    assert provider["exact_scope"] is None
    assert provider["operational_category"] == "infrastructure_missing"


@pytest.mark.parametrize("status,attempted", [
    ("invalid_output", True), ("timeout", True), ("budget_exhausted", True),
    ("provider_error", False), ("harness_error", False),
])
def test_missingness(status, attempted, run, score):
    run.update(status=status, submission_parsed=None)
    result = score(run)
    assert result["exact_scope"] is (False if attempted else None)
    assert result["f1"] is None and result["gross_scope_error_cents"] is None


def test_retry_selection_is_explicit(run):
    retry = copy.deepcopy(run)
    retry["attempt_index"] = 1
    with pytest.raises(ArtifactError, match="Multiple attempts"):
        select_attempts([run, retry])
    assert select_attempts([run, retry], {run["run_id"]: 1}) == [retry]
    with pytest.raises(ArtifactError, match="Duplicate immutable"):
        select_attempts([run, run])
    with pytest.raises(ArtifactError):
        select_attempts([run], {run["run_id"]: True})


@pytest.mark.parametrize("raw", ['{"x":1,"x":2}', '{"x":NaN}', '{"x":Infinity}', '{'])
def test_strict_json_parser(raw):
    with pytest.raises(ValueError):
        strict_loads(raw)


def test_cli_exclusive_output_and_replay(tmp_path, bundle):
    runs, context, scores = (tmp_path / name for name in ("raw.jsonl", "context.json", "scores.jsonl"))
    rows = [run_mock_attempt(MockProvider(case), batch_id="test", case=case) for case in MockProvider.CASES]
    write_jsonl(runs, rows)
    before = runs.read_bytes()
    context.write_text(json.dumps(bundle))
    command = [sys.executable, "-m", "revenuescope.grading", "--runs", str(runs),
               "--context", str(context), "--output", str(scores)]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert read_jsonl(scores) == grade_rows(rows, bundle)
    original_scores = scores.read_bytes()
    repeat = subprocess.run(command, capture_output=True, text=True)
    assert repeat.returncode == 2
    assert scores.read_bytes() == original_scores and runs.read_bytes() == before
    command[-1] = str(runs)
    assert subprocess.run(command, capture_output=True).returncode == 2
    assert runs.read_bytes() == before
