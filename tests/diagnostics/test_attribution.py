"""Observable failure attribution on real runs graded by the frozen grader (ADR-0006, D11)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from revenuescope.diagnostics.attribution import attribute_batch, summary
from revenuescope.runner.agent_loop import run_condition_a
from revenuescope.runner.conditions import build_condition_a, build_condition_b
from revenuescope.runner.inputs import load_public_task, load_visible_records
from revenuescope.runner.mock import ProviderError
from revenuescope.runner.records import run_condition_attempt
from revenuescope.runner.scripted import ScriptedClient, Step
from revenuescope.runner.tool_client import SingleTurnProvider
from revenuescope.runner.tools import environment_card

ROOT = Path(__file__).resolve().parents[2]
ENV = ROOT / "data/heldout/heldout_cobalt_001"
RECORDS = load_visible_records(ENV)
R3 = {"source_id": "crm:acct_cih", "relation_type": "owns", "target_id": "crm:acct_nic", "valid_from": None,
      "valid_to": "2026-05-01", "supporting_record_ids": ["finance:reg_c2026"]}


def answer(ids, total, evidence=(), relationships=()):
    return {"included_record_ids": list(ids), "total_usd_cents": total, "evidence_record_ids": list(evidence),
            "task_relevant_relationships": list(relationships)}


def run_a(task, steps, batch="attr"):
    prompt = build_condition_a(load_public_task(ENV, f"heldout_cobalt_001_{task}"), policy="adr-0005", prompt_v2=True,
                               environment_card=environment_card())
    client = steps if not isinstance(steps, list) else ScriptedClient(steps)
    row, _ = run_condition_a(prompt, RECORDS, client, batch_id=batch, model_id=f"case-{len(CASES)}")
    return row


def submit(a):
    return Step(calls=(("submit_answer", {"answer": a}),))


def get(*ids):
    return Step(calls=tuple(("get_record", {"app": i.split(":")[0], "record_id": i}) for i in ids))


EVERYTHING_T03 = get("finance:reg_c2026", "crm:opp_c02", "crm:opp_c03", "crm:acct_cih", "crm:acct_nic")
CASES = {}


def case(name, row):
    CASES[name] = row


class Down:
    def complete(self, messages, tools):
        raise ProviderError("down")


@pytest.fixture(scope="module")
def diagnostics(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("attr")
    case("success", run_a("t03", [EVERYTHING_T03, submit(answer(["crm:opp_c02"], 4500000, ["finance:reg_c2026"], [R3]))]))
    case("retrieval", run_a("t02", [get("crm:opp_c02"), submit(answer(["crm:opp_c02"], 4500000))]))
    case("entity", run_a("t03", [Step(calls=(("search_crm", {"query": "Cobalt"}),)), EVERYTHING_T03,
                                 submit(answer(["crm:opp_c02", "crm:opp_c07"], 11500000))]))
    case("scope", run_a("t03", [EVERYTHING_T03, submit(answer(["crm:opp_c02", "crm:opp_c03"], 7000000,
                                                              ["finance:reg_c2026"], [R3]))]))
    case("indeterminate", run_a("t03", [EVERYTHING_T03, submit(answer(["crm:opp_c02", "crm:opp_c03"], 7000000))]))
    case("multiple", run_a("t02", [get("crm:opp_c02", "crm:opp_c07"), submit(answer(["crm:opp_c02", "crm:opp_c07"], 11500000))]))
    case("arithmetic", run_a("t03", [EVERYTHING_T03, submit(answer(["crm:opp_c02"], 4500001, ["finance:reg_c2026"], [R3]))]))
    case("citation", run_a("t03", [EVERYTHING_T03, submit(answer(["crm:opp_c02"], 4500000, ["crm:opp_c09"], [R3]))]))
    case("invalid_id", run_a("t03", [submit(answer(["crm:opp_zzz"], 1))]))
    case("no_submission", run_a("t03", [Step(content="I think D002."), Step(content="Done.")]))
    case("over_budget_then_success", run_a("t03", [EVERYTHING_T03,
                                                   Step(calls=tuple(("search_crm", {"query": "Cobalt"}) for _ in range(31))),
                                                   submit(answer(["crm:opp_c02"], 4500000, ["crm:opp_c02"], [R3]))]))
    case("infrastructure", run_a("t03", Down()))
    b_task = load_public_task(ENV, "heldout_cobalt_001_t03")
    b = run_condition_attempt(SingleTurnProvider(ScriptedClient([Step(content=json.dumps(answer(["crm:opp_c02", "crm:opp_c07"], 11500000)))])),
                              build_condition_b(b_task, RECORDS), batch_id="attr", model_id="case-b")
    case("b_entity", b)
    runs = tmp / "runs.jsonl"
    runs.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in CASES.values()))
    proc = subprocess.run([sys.executable, "-m", "revenuescope.grading", "--runs", str(runs), "--environment", str(ENV),
                           "--output", str(tmp / "scores.jsonl")], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    by_model = {d["model_id"]: d for d in attribute_batch(runs, tmp / "scores.jsonl", ROOT)}
    return {name: by_model[row["model_id"]] for name, row in CASES.items()}


def test_every_category_is_reached(diagnostics):
    expected = {
        "success": "success", "retrieval": "retrieval", "entity": "entity_relationship_reasoning",
        "scope": "task_dependent_scope", "indeterminate": "indeterminate_or_multiple",
        "multiple": "indeterminate_or_multiple", "arithmetic": "arithmetic", "citation": "protocol_or_formatting",
        "invalid_id": "protocol_or_formatting", "no_submission": "protocol_or_formatting",
        "over_budget_then_success": "success", "infrastructure": "infrastructure_missing",
        "b_entity": "entity_relationship_reasoning",
    }
    assert {name: d["category"] for name, d in diagnostics.items()} == expected


def test_categories_rest_on_observable_facts(diagnostics):
    assert diagnostics["retrieval"]["missing"] == [{"id": i, "retrieved": False} for i in ("D001", "D005", "D008")]
    assert diagnostics["entity"]["extra"] == [{"id": "D007", "retrieved": True, "unrelated_distractor": True}]
    assert "look-alike distractors included: ['D007']" in diagnostics["entity"]["observations"]
    assert diagnostics["multiple"]["components"] == ["retrieval", "entity_relationship_reasoning",
                                                     "selection_among_retrieved_records"]
    assert any("no relationships reported" in o for o in diagnostics["indeterminate"]["observations"])
    assert diagnostics["citation"]["subtype"] == "evidence_citation"
    assert diagnostics["invalid_id"]["subtype"] == "invalid_ids" and diagnostics["no_submission"]["subtype"] == "invalid_output"
    assert diagnostics["arithmetic"]["subtype"] == "total"


def test_retrieval_metrics_measure_selectivity_without_penalising_breadth(diagnostics):
    success, broad = diagnostics["success"]["retrieval"], diagnostics["over_budget_then_success"]["retrieval"]
    assert success["retrieval_calls"] == 5 and success["in_scope_retrieval"] == 1.0
    assert broad["retrieval_calls"] == 30 and broad["over_budget_calls"] == 6 and diagnostics["over_budget_then_success"]["category"] == "success"
    assert broad["world_fraction_retrieved"] > success["world_fraction_retrieved"]
    assert "crm:opp_c07" in broad["unrelated_retrieved"] and broad["unrelated_share_of_retrieved"] > 0
    # Fetched by ID without having seen the ID: 4 of 5. crm:acct_nic was named by the opportunities fetched before it.
    assert success["unreferenced_fetches"] == 4
    assert diagnostics["b_entity"]["retrieval"] is None    # B supplies every record; no retrieval to measure


def test_summary_counts_by_condition(diagnostics):
    counts = summary(list(diagnostics.values()))
    assert counts["B"] == {"entity_relationship_reasoning": 1}
    assert sum(counts["A"].values()) == 12
