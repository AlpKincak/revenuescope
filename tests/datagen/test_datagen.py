"""The v0.2 generator (ADR-0007): determinism, the committed development worlds, the validation suite and isolation."""

import dataclasses
import json
import re
from pathlib import Path

import pytest

from revenuescope.data import io
from revenuescope.datagen import checks
from revenuescope.datagen.build import build_world, load_core
from revenuescope.datagen.core import Company, Core, Opp, Owns, Task
from revenuescope.datagen.rng import Rng
from revenuescope.diagnostics.reachability import acceptance_v2

ROOT = Path(__file__).resolve().parents[2]
V02 = ROOT / "datasets" / "v0.2"
PLAN = json.loads((V02 / "dev-worlds.json").read_text())
WORLDS = sorted((V02 / "data" / "dev").iterdir())
PINNED = ("ovvsiw", 891, [4, 0, 1, 3, 2, 5])   # SHA-256 based; must not change across Python versions
PINNED_FORK = 399081


def test_rng_is_pinned_across_python_versions():
    r = Rng("pin")
    assert (r.token(), r.below(1000), r.shuffle(list(range(6)))) == PINNED
    assert Rng("pin").fork("a").below(10**6) == PINNED_FORK


def test_committed_dev_worlds_are_exactly_what_the_plan_builds(tmp_path):
    for entry in PLAN["worlds"]:
        out = build_world(entry, V02, tmp_path)
        committed = V02 / "data" / "dev" / out.name
        files = sorted(p.relative_to(out) for p in out.rglob("*") if p.is_file())
        assert files == sorted(p.relative_to(committed) for p in committed.rglob("*") if p.is_file())
        for rel in files:
            assert (out / rel).read_bytes() == (committed / rel).read_bytes(), f"{out.name}/{rel} drifted"


def test_dev_worlds_pass_the_validation_suite_and_reachability():
    report = checks.check_root(V02)
    assert report["summary"]["worlds_passed"] == 4 and report["summary"]["auc_threshold_met"]
    assert report["summary"]["non_control_tasks_with_equal_dollar_trap"] == "10/10"
    reach = acceptance_v2(V02, cap_splits=("dev",))
    assert reach["passed"] and reach["rule_value"] == 40 and reach["longest_focused_route"] <= 25


def test_sizes_families_and_difficulty():
    index = json.loads((V02 / "index.json").read_text())
    sizes = {e["environment_id"]: e["visible_records"] for e in index["environments"]}
    assert sorted(e["family_label"] for e in index["environments"]) == ["F1", "F3", "F4", "F5"]
    assert sum(n < 300 for n in sizes.values()) == 2 and sum(n > 900 for n in sizes.values()) == 2
    for e in index["environments"]:
        assert min(e["difficulties"].values()) <= 2 and sorted(e["difficulties"].values())[1:] >= [3, 3]


def test_model_visible_files_carry_no_generation_labels_or_canonical_ids():
    for world in WORLDS:
        visible = "".join((world / "visible" / f"{app}.jsonl").read_text() for app in io.APPS)
        visible += "".join(p.read_text() for p in (world / "visible" / "tasks").glob("*.json"))
        assert not re.search(r"\b[DE]\d{3}\b", visible)
        for forbidden in ('"core"', '"background"', '"origin":', '"provenance":', '"rule_spec"', '"hand_check"',
                          '"core_keys"', '"key_to_canonical"'):
            assert forbidden not in visible
        assert (world / "private" / "generation.json").is_file()
        manifest = json.loads((world / "manifest.json").read_text())
        assert manifest["dataset_version"] == "0.2" and set(manifest["generator"]) == {
            "version", "core_sha256", "seed_sha256", "family_label", "background_records"}


def test_background_never_touches_the_core_network():
    for world in WORLDS:
        gen = json.loads((world / "private" / "generation.json").read_text())
        core = {gen["key_to_canonical"][k] for k in gen["core_keys"]}
        doc = io.load_world(world)
        for e in doc["relationships"]:
            if e["relation_type"] in ("owns", "reseller_for", "end_customer_of", "contracting_party_of"):
                if e["relation_type"] in ("owns", "reseller_for"):
                    assert (e["source_id"] in core) == (e["target_id"] in core), e
        for r in doc["financial_records"]:
            assert (r["end_customer_id"] in core) == (r["contracting_party_id"] in core) == (r["id"] in core), r


def test_ids_and_order_are_seeded_and_uncorrelated(tmp_path):
    entry = PLAN["worlds"][0]
    a = build_world(entry, V02, tmp_path / "a")
    b = build_world({**entry, "seed": entry["seed"] + "-other"}, V02, tmp_path / "b")
    ids_a = {r["record_id"] for r in io.read_jsonl(a / "visible" / "crm.jsonl")}
    ids_b = {r["record_id"] for r in io.read_jsonl(b / "visible" / "crm.jsonl")}
    assert not ids_a & ids_b
    assert json.loads((a / "private/keys/dev_brookline_001_t02.json").read_text())["total_usd_cents"] == \
        json.loads((b / "private/keys/dev_brookline_001_t02.json").read_text())["total_usd_cents"]


def _tiny_core(expected=("o1",)) -> Core:
    return Core(
        name="tiny", family="F1", title="Tiny", description="Tiny", reporting_date="2026-10-01",
        companies=(Company("p", "Tiny Parent Inc."), Company("s", "Tiny Sub LLC"), Company("x", "Other Co.")),
        owns=(Owns("p", "s"),),
        records=(Opp("o1", "s", 1000, "2026-05-01"), Opp("o2", "x", 2000, "2026-05-02"),
                 Opp("o3", "p", 3000, "2026-05-03", status="closed_lost")),
        tasks=tuple(Task(f"t0{i}", d, "Report the Tiny group's open pipeline by end customer on the reporting date.",
                         {"record_types": ["opportunity"], "status_in": s, "predicate": {
                             "in_scope": {"anchor": "p", "role": "end_customer", "as_of": "reporting_date"}}},
                         e, "r") for i, (d, s, e) in enumerate(
            [(1, ["open"], expected), (3, ["open", "closed_lost"], ("o1", "o3")), (3, ["closed_lost"], ("o3",))], 1)),
        background_records=40, brand_tokens=("Tiny",))


def test_build_refuses_a_hand_answer_the_solver_disagrees_with(tmp_path, monkeypatch):
    import revenuescope.datagen.build as build
    monkeypatch.setattr(build, "load_core", lambda path: (_tiny_core(expected=("o1", "o2")), "0" * 64))
    with pytest.raises(SystemExit, match="solver"):
        build.build_world({"core": "tiny.py", "seed": "s", "split": "dev"}, tmp_path, tmp_path)
    monkeypatch.setattr(build, "load_core", lambda path: (_tiny_core(), "0" * 64))
    out = build.build_world({"core": "tiny.py", "seed": "s", "split": "dev"}, tmp_path, tmp_path)
    assert io.load_keys(out)["dev_tiny_001_t01"]["included_canonical_ids"]


def test_core_checks_reject_unsupported_semantics():
    bad = dataclasses.replace(_tiny_core(), owns=(Owns("p", "s", percent=40),))
    assert any("more than 50%" in e for e in bad.check())
    bad = dataclasses.replace(_tiny_core(), owns=(Owns("p", "nobody"),))
    assert any("unknown company" in e for e in bad.check())
    assert dataclasses.replace(_tiny_core(), tasks=_tiny_core().tasks[:2]).check() == ["a world has exactly three objectives"]


def test_the_suite_detects_defects(tmp_path):
    world = WORLDS[0]
    key = io.load_keys(world)["dev_brookline_001_t02"]
    gen = io.read_json(world / "private/generation.json")
    doc = io.load_world(world)
    assert checks.sufficiency(doc, key, gen["provenance"], "2026-10-01") == []
    registers = {r["record_id"] for r in io.read_jsonl(world / "visible/finance.jsonl")
                 if r["record_type"] == "ownership_register"}
    broken = {**key, "sufficient_evidence_sets": [[r for r in key["sufficient_evidence_sets"][0] if r not in registers]]}
    assert checks.sufficiency(doc, broken, gen["provenance"], "2026-10-01")
    assert checks.equal_dollar([100000, 50000, 50000], 100000) == 1
    variants = checks.rule_variants(key["rule_spec"])
    assert {"role_swap", "as_of_swap", "traverse_toggle", "status_widen"} <= set(variants)
    assert checks.auc([1, 2, 3, 4], [True, True, False, False]) == 0.0
