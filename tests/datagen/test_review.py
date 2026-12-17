"""Independent-review materials (docs/v02/REVIEW.md): seeded stratified sample and blind packets."""

import json
from pathlib import Path

from revenuescope.data import io
from revenuescope.datagen.review import FEATURES, candidates, draw_sample, write_packet
from revenuescope.runner.encoding import decode_records

ROOT = Path(__file__).resolve().parents[2]
V02 = ROOT / "datasets" / "v0.2"


def test_features_are_derived_deterministically_from_rules_and_evidence():
    pool = candidates(V02, "dev")
    assert len(pool) == 12 and pool == candidates(V02, "dev")
    assert all(set(c["features"]) <= set(FEATURES) for c in pool)
    tags = {c["task_id"]: set(c["features"]) for c in pool}
    assert "contracting_party" in tags["dev_brookline_001_t03"] and "amendment" in tags["dev_pinemoor_001_t01"]


def test_the_seeded_draw_is_reproducible_and_meets_the_constraints():
    pool = [{"task_id": f"heldout_w{w}_001_t0{t}", "world": f"w{w}", "family": f"F{w % 5 + 1}", "difficulty": t,
             "features": [FEATURES[(w + t) % 7]]} for w in range(20) for t in (1, 2, 3, 4)]
    first, tries = draw_sample(pool, 11)
    assert (first, tries) == draw_sample(pool, 11)
    assert len(first) == 15 and len({c["world"] for c in first}) == 15
    assert {c["difficulty"] for c in first} == {1, 2, 3, 4}
    assert {f for c in pool for f in c["features"]} <= {f for c in first for f in c["features"]}


def test_a_packet_holds_the_task_the_records_and_a_sealed_key(tmp_path):
    env = V02 / "data/dev/dev_pinemoor_001"
    write_packet(V02, "dev_pinemoor_001_t02", tmp_path)
    packet = tmp_path / "dev_pinemoor_001_t02"
    task = next(t for t in io.load_public_tasks(env) if t["task_id"] == "dev_pinemoor_001_t02")
    key = io.load_keys(env)["dev_pinemoor_001_t02"]
    assert task["objective"] in (packet / "TASK.md").read_text()
    records = decode_records(json.loads((packet / "records/records.json").read_text()))
    assert {r["record_id"] for r in records} == {r["record_id"] for a in io.APPS for r in io.load_visible(env)[a]}
    assert f"{key['total_usd_cents']} cents" in (packet / "sealed/KEY.md").read_text()
    unsealed = "".join(p.read_text() for p in packet.rglob("*") if p.is_file() and "sealed" not in p.parts)
    assert str(key["total_usd_cents"]) not in (packet / "TASK.md").read_text() + (packet / "ANSWER_FORM.md").read_text()
    assert key["hand_check"]["author"] not in unsealed and str(key["rationale"])[:60] not in unsealed
    assert str(key["rationale"])[:60] in (packet / "sealed/KEY.md").read_text()
