import json
import subprocess
import sys
from pathlib import Path

from revenuescope.grading.io import grade_rows, write_jsonl
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.records import run_mock_attempt


def test_report_cli_preserves_scores_and_labels_mock(tmp_path):
    bundle = json.loads((Path(__file__).resolve().parents[2] / "fixtures/grading/atlas-draft.json").read_text())
    rows = [run_mock_attempt(MockProvider(case), batch_id="test", case=case) for case in MockProvider.CASES]
    scores = tmp_path / "scores.jsonl"
    write_jsonl(scores, grade_rows(rows, bundle))
    before = scores.read_bytes()
    output = tmp_path / "report"
    command = [sys.executable, "-m", "revenuescope.analysis", "--scores", str(scores),
               "--output-dir", str(output), "--label", "MOCK compatibility only"]
    result = subprocess.run(command, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    report = json.loads((output / "report.json").read_text())
    assert report["label"] == "MOCK compatibility only"
    assert len(report["environments"]) == 4
    assert (output / "environment-metrics.csv").is_file()
    assert len((output / "failure-examples.jsonl").read_text().splitlines()) == 2
    assert scores.read_bytes() == before
    assert subprocess.run(command, capture_output=True).returncode == 2
