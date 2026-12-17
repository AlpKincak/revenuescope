"""The ADR-0007 P-7 machinery: focused routes, the cap rule and answer-unaware baselines (run here on v0.1.1 data)."""

from pathlib import Path

from revenuescope.diagnostics.reachability import acceptance_v2, focused_route
from revenuescope.diagnostics.retrieval_baselines import baselines, crawler, sweep
from revenuescope.diagnostics.worlds import World, world_dirs
from revenuescope.runner.search import STRICT_AND_V2

ROOT = Path(__file__).resolve().parents[2]


def test_world_discovery_is_unchanged_for_the_legacy_root():
    names = [p.name for p in world_dirs(ROOT)]
    assert names[0] == "atlas" and len(names) == 12 and names[1].startswith("pilot_") and names[-1].startswith("heldout_")


def test_focused_routes_and_the_rule_on_legacy_data():
    report = acceptance_v2(ROOT)
    assert report["passed"], report["failures"]
    # On the tiny legacy worlds the focused finder's longest route is 16 calls, so the rule would give 35.
    assert report["longest_focused_route"] == 16 and report["rule_value"] == 35
    assert report["selectivity_margin"]["key_blind_sweep_completes_relevant_evidence"] == "33/33"


def test_answer_unaware_baselines_never_need_the_key():
    world = World.load(ROOT / "data/heldout/heldout_cobalt_001")
    records, objective = list(world.records.values()), world.tasks["heldout_cobalt_001_t01"]["objective"]
    assert sweep(records, objective, 30, STRICT_AND_V2) == sweep(records, objective, 30, STRICT_AND_V2)
    assert len(crawler(records, objective, 10, STRICT_AND_V2)) <= len(records)
    result = baselines(world, "heldout_cobalt_001_t01", 30, STRICT_AND_V2)
    assert set(result) == {"sweep", "crawler"} and result["sweep"]["relevant_complete"] is True
    calls, route = focused_route(world, "heldout_cobalt_001_t01", STRICT_AND_V2)
    assert calls is not None and route
