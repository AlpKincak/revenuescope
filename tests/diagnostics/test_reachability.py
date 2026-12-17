"""Deterministic evidence reachability on every task (ADR-0006, D2/D5), separate from any model performance."""

import json
from pathlib import Path

import pytest

from revenuescope.diagnostics.reachability import Step, acceptance, derivability_errors, execute
from revenuescope.diagnostics.worlds import World, requires_positive_membership, world_dirs
from revenuescope.runner.tools import ToolEnvironment

ROOT = Path(__file__).resolve().parents[2]
COBALT = World.load(ROOT / "data/heldout/heldout_cobalt_001")


@pytest.fixture(scope="module")
def report():
    return acceptance(ROOT)


def test_every_task_has_derivable_routes_within_half_the_cap(report):
    assert report["passed"], report["failures"]
    assert report["tasks_checked"] == 36                      # Atlas dev (3) + pilot (9) + held-out (24)
    assert report["cap"] == 30 and report["rule_value"] == 30
    assert report["longest_routes"] == {"targeted_relevant": 10, "targeted_complete": 13, "shortest_complete": 6}
    for task in report["tasks"]:
        for name in ("targeted_relevant", "targeted_complete", "shortest_complete"):
            assert task[name] is not None and task[name]["calls"] >= 1


def test_routes_are_executed_through_the_production_tools(report):
    ridgeway = next(t for t in report["tasks"] if t["task_id"] == "heldout_ridgeway_001_t01")
    world = World.load(ROOT / "data/heldout/heldout_ridgeway_001")
    route = [Step(**s) for s in ridgeway["targeted_complete"]["steps"]]
    calls, retrieved = execute(list(world.records.values()), route)
    assert calls == ridgeway["targeted_complete"]["calls"] == 13
    assert any(set(s) <= retrieved for s in world.keys["heldout_ridgeway_001_t01"]["sufficient_evidence_sets"])


def test_derivability_checker_rejects_hidden_knowledge():
    records = list(COBALT.records.values())
    objective = COBALT.tasks["heldout_cobalt_001_t03"]["objective"]
    assert derivability_errors(objective, records, [Step("search", "crm", "Cobalt")]) == []
    assert derivability_errors(objective, records, [Step("search", "crm", "Bayview")])      # not yet visible
    assert derivability_errors(objective, records, [Step("get", "crm", "crm:opp_c07")])     # ID never seen
    assert derivability_errors(objective, records, [Step("search", "crm", "Cobalt"),
                                                    Step("get", "crm", "crm:acct_cih")]) == []  # seen in results


def test_entity_discovery_across_applications():
    """Bayview MRI has no 'Cobalt' token: an agent finds it through finance's ownership register or by following
    Cobalt Imaging's CRM ID, then finds its deals through Bayview's own ID."""
    env = ToolEnvironment(list(COBALT.records.values()))
    assert "cobalt" not in json.dumps(COBALT.records["crm:acct_bay"]).lower()
    imaging = env.call("search_crm", {"query": "Cobalt Imaging"})
    assert "crm:acct_bay" not in [r["record_id"] for r in imaging["records"]]
    finance = env.call("search_finance", {"query": "Cobalt"})
    register = next(r for r in finance["records"] if r["record_type"] == "ownership_register")
    assert "Bayview" in json.dumps(register)                                   # named in another application
    children = env.call("search_crm", {"query": "acct_cih"})
    assert "crm:acct_bay" in [r["record_id"] for r in children["records"]]   # or reached by ID reference
    deals = env.call("search_crm", {"query": "acct_bay"})
    assert "crm:opp_c01" in [r["record_id"] for r in deals["records"]]       # an answer record of t02
    assert {"crm", "finance"} == {e["tool_name"].split("_")[1] for e in env.trace}


def test_look_alike_decoys_are_never_in_scope():
    found = {}
    for path in world_dirs(ROOT):
        world = World.load(path)
        for task_id, key in world.keys.items():
            assert requires_positive_membership(key["rule_spec"]["predicate"]), task_id
            unrelated = world.unrelated_records(task_id)
            assert not unrelated & set(key["included_canonical_ids"]), task_id
            classes = world.classify(task_id)
            for record_id in min(key["sufficient_evidence_sets"], key=len):
                if classes[record_id] == "unrelated":
                    found[world.environment_id, record_id] = world.records[record_id]["title"]
    assert len(found) == 15                                   # 13 in pilot and held-out, 2 in the Atlas dev world
    assert sum(env != "dev_atlas_001" for env, _ in found) == 13
    assert found["heldout_cobalt_001", "crm:opp_c07"].startswith("Cobalt Medical Supply")
    assert found["heldout_ridgeway_001", "finance:fd_fb_v1"] == "MSA-FB-12 Order Form"


def test_reachability_cli(tmp_path):
    import subprocess
    import sys
    out = subprocess.run([sys.executable, "-m", "revenuescope.diagnostics.reachability", "--root", str(ROOT),
                          "--output", str(tmp_path / "r.json")], capture_output=True, text=True)
    assert out.returncode == 0 and "budget rule gives 30 (cap 30)" in out.stdout
    assert json.loads((tmp_path / "r.json").read_text())["passed"] is True
