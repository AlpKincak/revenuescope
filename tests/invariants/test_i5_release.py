"""Invariant I5 (ADR-0007 A11): public release fails closed. The core cases are in tests/analysis/test_release.py
(duplicate keys, escapes, canonical bytes, non-standard constants, the disabled official label) and
tests/analysis/test_official.py (publication disabled). These cover the release command line and the Stage 1 file."""

import json

import pytest

from revenuescope.analysis import release
from revenuescope.analysis.release import check_release, public_bytes, public_report, public_stage1


def test_the_release_command_writes_only_canonical_unlabelled_projections(tmp_path):
    source = tmp_path / "report.json"
    source.write_text(json.dumps({"label": "v0.2 evaluation results", "lineage": {"plan_sha256": "a" * 64},
                                  "resamples": 2000, "seed": 0}))
    out = tmp_path / "public.json"
    assert release.main(["--report", str(source), "--output", str(out)]) == 0
    assert out.read_bytes() == public_bytes(public_report({"resamples": 2000, "seed": 0}))
    assert json.loads(out.read_text())["label"] == "not evaluation results"


def test_the_release_command_refuses_an_official_label_whatever_accompanies_it(tmp_path, capsys):
    forged = tmp_path / "forged.json"
    forged.write_bytes(public_bytes({**public_report({}), "label": "v0.2 evaluation results"}))
    with pytest.raises(SystemExit):
        release.main(["--check", str(forged)])
    assert "official publication is disabled" in capsys.readouterr().err


def test_a_stage1_public_file_is_strict_and_canonical_too(tmp_path):
    artifact = public_stage1({"credits_before": {"balance": "20.00"}, "models": []})
    path = tmp_path / "stage1.json"
    path.write_bytes(public_bytes(artifact))
    check_release(path, kind="stage1")
    path.write_bytes(public_bytes(artifact).replace(b'"balance": "20.00"', b'"balance": "dev_x", "balance": "20.00"'))
    with pytest.raises(ValueError, match="duplicate JSON key"):
        check_release(path, kind="stage1")
    path.write_bytes(json.dumps(artifact).encode())
    with pytest.raises(ValueError, match="canonical serialization"):
        check_release(path, kind="stage1")
