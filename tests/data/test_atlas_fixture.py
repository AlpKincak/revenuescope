"""DATA-00: Atlas fixture checks against the playbook section 8 hand values."""

from pathlib import Path

from revenuescope.data import io
from revenuescope.data.validate import validate_env

ATLAS = io.REPO_ROOT / "fixtures" / "atlas"

# Hand-written from playbook 8.1/8.4; not derived from code under test.
EXPECTED = {
    "dev_atlas_001_t01": (["D001", "D002"], 20000000),
    "dev_atlas_001_t02": (["D001"], 12000000),
    "dev_atlas_001_t03": (["D002"], 8000000),
}


def test_atlas_validates():
    assert validate_env(ATLAS) == []


def test_atlas_keys_match_playbook():
    keys = io.load_keys(ATLAS)
    assert set(keys) == set(EXPECTED)
    for tid, (ids, total) in EXPECTED.items():
        assert keys[tid]["included_canonical_ids"] == ids
        assert keys[tid]["total_usd_cents"] == total
        assert keys[tid]["eligible_universe_usd_cents"] == 32000000


def test_atlas_local_mappings():
    m = {x["local_id"]: x["canonical_id"] for x in io.load_id_map(ATLAS)["mappings"]}
    assert [m[f"crm:opp_00{i}"] for i in range(1, 5)] == ["D001", "D002", "D003", "D004"]
    assert [m[f"finance:contract_0{i:02d}"] for i in range(7, 11)] == ["D001", "D002", "D003", "D004"]
    assert [m[f"finance:acct_00{i}"] for i in range(1, 6)] == ["E001", "E002", "E003", "E004", "E005"]
    assert m["finance:contract_007"] == "D001"  # valid alias fixture for Luc


def test_equal_dollar_trap_values():
    world = io.load_world(ATLAS)
    v = {r["id"]: r["value_usd_cents"] for r in world["financial_records"]}
    assert v["D003"] + v["D004"] == v["D001"] == 12000000


def test_public_artifacts_hide_answers():
    for p in list((ATLAS / "visible").rglob("*")) + [ATLAS / "oracle" / "oracle_facts.json"]:
        if p.is_file():
            text = p.read_text()
            for forbidden in ("included_canonical_ids", "total_usd_cents", "rule_spec", "hand_expected"):
                assert forbidden not in text, (p, forbidden)


def test_oracle_value_tampering_is_detected(tmp_path):
    """Layla's review: a changed oracle ACV must fail validation, not just a changed count."""
    import json
    import shutil

    env = tmp_path / "atlas"
    shutil.copytree(ATLAS, env)
    oracle_path = env / "oracle" / "oracle_facts.json"
    oracle = json.loads(oracle_path.read_text())
    oracle["financial_records"][0]["value_usd_cents"] += 1
    oracle_path.write_text(json.dumps(oracle))
    errors = validate_env(env)
    assert any("oracle financial_records values differ" in e for e in errors)
