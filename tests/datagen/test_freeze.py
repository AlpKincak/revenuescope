"""The v0.2 freeze record (datasets/v0.2/freeze.json): the protocol and the development set cannot change silently."""

import hashlib
import json
from pathlib import Path

from revenuescope.runner.protocols import load_protocol

V02 = Path(__file__).resolve().parents[2] / "datasets" / "v0.2"
FREEZE = json.loads((V02 / "freeze.json").read_text())


def test_the_live_protocol_is_the_frozen_one():
    protocol = load_protocol("v0.2")
    assert FREEZE["status"] == "frozen"
    assert protocol.sha256 == FREEZE["protocol_sha256"], "v0.2 protocol changed after the freeze: make a new version"
    assert (protocol.record_format, protocol.max_retrieval_calls, protocol.policy.policy_id) == \
        (FREEZE["record_format"], FREEZE["max_retrieval_calls"], FREEZE["search_policy"])


def test_the_development_set_is_the_frozen_one():
    index = json.loads((V02 / "index.json").read_text())
    assert index["dataset_hash"] == FREEZE["development_dataset_hash"]
    for env in index["environments"]:
        manifest = V02 / "data" / "dev" / env["environment_id"] / "manifest.json"
        assert hashlib.sha256(manifest.read_bytes()).hexdigest() == env["manifest_sha256"]


def test_the_public_commitment_names_the_frozen_hashes_and_the_provenance():
    text = (V02 / "COMMITMENT.md").read_text()
    assert FREEZE["confidential_index_sha256"] in text and FREEZE["confidential_dataset_hash"] in text
    assert FREEZE["protocol_sha256"] in text
    assert "written by Claude models" in text and "contamination cannot be ruled out" in text
    assert FREEZE["splits"] == {"heldout": {"worlds": 20, "tasks": 60}, "pilot": {"worlds": 4, "tasks": 12},
                                "dev": {"worlds": 4, "tasks": 12}}
    assert "expert-validated" not in json.dumps(FREEZE)
