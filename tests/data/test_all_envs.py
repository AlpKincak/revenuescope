"""Every built environment passes shape + semantic validation and solver agreement."""

import pytest

from revenuescope.data import io
from revenuescope.data.validate import validate_env

ENV_DIRS = io.discover_env_dirs()


@pytest.mark.parametrize("env_dir", ENV_DIRS, ids=[p.name for p in ENV_DIRS])
def test_env_valid(env_dir):
    assert validate_env(env_dir) == []


def test_splits_disjoint():
    seen = {}
    for env_dir in ENV_DIRS:
        m = io.read_json(env_dir / "manifest.json")
        assert m["environment_id"] not in seen
        seen[m["environment_id"]] = m["split"]
        assert m["environment_id"].startswith(m["split"] + "_")


def _copy_env(tmp_path, rel):
    import shutil
    from revenuescope.data import io
    dst = tmp_path / rel.replace("/", "_")
    shutil.copytree(io.REPO_ROOT / rel, dst)
    return dst


def test_adr0004_insufficient_oracle_evidence_is_detected(tmp_path):
    """Codex REVIEW-01 F2: dropping Ridgeway t03's replacement edge must make the set insufficient."""
    import json
    from revenuescope.data.validate import validate_env
    env = _copy_env(tmp_path, "data/heldout/heldout_ridgeway_001")
    p = env / "private" / "keys" / "heldout_ridgeway_001_t03.json"
    key = json.loads(p.read_text())
    key["oracle_sufficient_evidence_sets"] = [[i for i in s if "supersedes" not in i] for s in key["oracle_sufficient_evidence_sets"]]
    p.write_text(json.dumps(key))
    assert any("heldout_ridgeway_001_t03: oracle evidence set is not sufficient" in e for e in validate_env(env))


def test_adr0004_untested_required_fact_is_detected(tmp_path):
    """Codex REVIEW-01 F1: a billing fact may not be REQUIRED by an end-customer objective."""
    import json
    from revenuescope.data import io
    from revenuescope.data.validate import validate_env
    env = _copy_env(tmp_path, "fixtures/atlas")
    rec = {r["id"]: r for r in io.load_world(env)["financial_records"]}["D002"]
    p = env / "private" / "keys" / "dev_atlas_001_t01.json"
    key = json.loads(p.read_text())
    key["required_relationship_groups"][0]["alternatives"][0].append(
        {"source_id": rec["contracting_party_id"], "relation_type": "contracting_party_of", "target_id": "D002",
         "valid_from": None, "valid_to": None})
    p.write_text(json.dumps(key))
    assert any("not tested by the objective" in e for e in validate_env(env))


def test_adr0004_owns_outside_anchor_branch_is_not_required(tmp_path):
    """Codex REVIEW-01 (v0.1.1): Cobalt t03 asks about the Imaging branch; Labs->Northside is a sibling-branch fact."""
    import json
    from revenuescope.data.validate import validate_env
    env = _copy_env(tmp_path, "data/heldout/heldout_cobalt_001")
    p = env / "private" / "keys" / "heldout_cobalt_001_t03.json"
    key = json.loads(p.read_text())
    key["required_relationship_groups"].append({"requirement_id": "RX", "description": "re-added sibling-branch fact",
        "alternatives": [[{"source_id": "E003", "relation_type": "owns", "target_id": "E004",
                           "valid_from": "2026-05-01", "valid_to": None}]]})
    p.write_text(json.dumps(key))
    assert any("heldout_cobalt_001_t03 RX: required assertion not tested by the objective" in e for e in validate_env(env))
