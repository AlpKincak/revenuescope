import copy
import json
from pathlib import Path

import pytest

from revenuescope.grading.scorer import grade
from revenuescope.runner.mock import MockProvider
from revenuescope.runner.records import run_mock_attempt


@pytest.fixture
def bundle():
    return json.loads((Path(__file__).resolve().parents[2] / "fixtures/grading/atlas-draft.json").read_text())


@pytest.fixture
def run():
    return run_mock_attempt(MockProvider("correct"), batch_id="grader-test", case="correct")


@pytest.fixture
def submit():
    def replace(run, **fields):
        run = copy.deepcopy(run)
        run["submission_parsed"].update(fields)
        run["submission_raw"] = json.dumps(run["submission_parsed"])
        return run
    return replace


@pytest.fixture
def score(bundle):
    def evaluate(run, *, key=None, graph=None, visibility=None, reporting_date="2026-10-01", **kwargs):
        return grade(run, key or bundle["keys"][1], bundle["id_map"], graph or bundle["graph"],
                     visibility or bundle["visibility"]["B"], reporting_date=reporting_date, **kwargs)
    return evaluate


@pytest.fixture
def ownership():
    return dict(source_id="crm:acct_group", relation_type="owns", target_id="crm:acct_us",
                valid_from=None, valid_to=None, supporting_record_ids=["finance:ownership_001"])
