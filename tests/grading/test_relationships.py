import copy

import pytest

from revenuescope.grading.scorer import ArtifactError


def test_required_groups_need_complete_alternative(run, score, submit, ownership):
    result = score(submit(run, task_relevant_relationships=[ownership]))
    assert result["required_relationship_recall"] == 0.5
    assert result["factual_relationship_precision"] == 1
    assert result["evidence_supported_relationship_accuracy"] == 1
    assert result["strict_success"] is True  # Relationship recall remains diagnostic.


@pytest.mark.parametrize("edit", [
    {"source_id": "crm:acct_us", "target_id": "crm:acct_group"},
    {"relation_type": "reseller_for"},
    {"valid_from": "2026-07-01"},
    {"valid_to": "2026-10-01"},
])
def test_wrong_direction_type_or_qualifier(edit, run, score, submit, ownership):
    ownership.update(edit)
    result = score(submit(run, task_relevant_relationships=[ownership]))
    assert result["factual_relationship_precision"] == 0
    assert result["required_relationship_recall"] == 0
    assert result["false_relationship_rate"] == 1


@pytest.mark.parametrize("edit", [
    {"source_id": "crm:acct_unknown"}, {"relation_type": "similar_name"},
    {"valid_from": "2026-02-30"},
    {"valid_from": "2026-07-01", "valid_to": "2026-07-01"},
    {"valid_from": "2026-08-01", "valid_to": "2026-07-01"},
])
def test_invalid_assertions_count_in_precision(edit, run, score, submit, ownership):
    ownership.update(edit)
    result = score(submit(run, task_relevant_relationships=[ownership]))
    assert result["invalid_assertion_count"] == 1
    assert result["factual_relationship_precision"] == 0


def test_true_irrelevant_edge_is_not_false(run, score, submit, ownership):
    ownership.update(source_id="crm:acct_mer", relation_type="end_customer_of", target_id="crm:opp_003")
    result = score(submit(run, task_relevant_relationships=[ownership]))
    assert result["factual_relationship_precision"] == 1
    assert result["irrelevant_assertion_count"] == 1
    assert result["required_relationship_recall"] == 0


def test_complete_approved_alternative_and_distinct_edges(run, score, submit, bundle, ownership):
    key = copy.deepcopy(bundle["keys"][1])
    # Synthetic grouping tests the generic alternative-set operator, not a new Atlas rule.
    key["required_relationship_groups"][0]["alternatives"].append([
        bundle["graph"]["relationships"][3], bundle["graph"]["relationships"][4]
    ])
    first = dict(source_id="crm:acct_us", relation_type="end_customer_of", target_id="crm:opp_001",
                 valid_from=None, valid_to=None, supporting_record_ids=["finance:contract_007"])
    second = dict(first, relation_type="contracting_party_of")
    partial = score(submit(run, task_relevant_relationships=[first]), key=key)
    assert partial["required_relationship_recall"] == 0
    complete = score(submit(run, task_relevant_relationships=[first, second, first]), key=key)
    assert complete["required_relationship_recall"] == 1
    assert complete["distinct_assertion_count"] == 2
    assert complete["factual_relationship_precision"] == 1


def test_empty_relationship_conventions(run, score, bundle):
    result = score(run)
    assert result["required_relationship_recall"] == 0
    assert result["factual_relationship_precision"] == 1
    key = copy.deepcopy(bundle["keys"][1])
    key["required_relationship_groups"] = []
    assert score(run, key=key)["required_relationship_recall"] == 1


def test_retrieved_versus_cited_and_unsupported(run, score, submit, ownership, bundle):
    run["condition"] = "A"
    run["tool_trace"] = [dict(tool_name="get_record", result_record_ids=["crm:opp_001"], error=None)]
    own = score(submit(run, task_relevant_relationships=[ownership]))
    assert own["evidence_valid"] is False
    assert own["unretrieved_evidence_ids"] == ["finance:ownership_001"]
    assert own["evidence_complete"] is False
    assert own["evidence_partial_coverage"] == 0.1
    assert own["exact_scope"] is True and own["strict_success"] is False
    ownership["supporting_record_ids"] = ["crm:opp_001"]  # Exists/retrieved but does not support ownership.
    unsupported = score(submit(run, task_relevant_relationships=[ownership]))
    assert unsupported["evidence_valid"] is True
    assert unsupported["factual_relationship_precision"] == 1
    assert unsupported["evidence_supported_relationship_accuracy"] == 0
    assert len(unsupported["unsupported_assertions"]) == 1
    assert unsupported["strict_success"] is True  # validity-only draft policy
    run["tool_trace"][0]["result_record_ids"] = bundle["visibility"]["B"]["source_ids"]
    covered = score(submit(run, evidence_record_ids=[], task_relevant_relationships=[]))
    assert covered["evidence_complete"] is True  # retrieval, not citation count
    assert covered["cited_evidence_ids"] == []


def test_alternative_evidence_routes(run, score, submit, bundle):
    run["condition"] = "A"
    key = copy.deepcopy(bundle["keys"][1])
    key["sufficient_evidence_sets"] = [["finance:ownership_001", "finance:contract_007"], ["crm:opp_001"]]
    run["tool_trace"] = [dict(tool_name="search_crm", result_record_ids=["crm:opp_001"], error=None)]
    assert score(run, key=key)["evidence_complete"] is True
    run["tool_trace"][0]["error"] = "tool failure"
    assert score(run, key=key)["evidence_complete"] is False
    run["tool_trace"][0].update(error=None, tool_name="submit_answer")
    assert score(run, key=key)["evidence_complete"] is False


def test_unknown_citation_including_supporting_ids(run, score, submit, ownership):
    ownership["supporting_record_ids"] = ["finance:unknown"]
    result = score(submit(run, task_relevant_relationships=[ownership]))
    assert result["invalid_evidence_ids"] == ["finance:unknown"]
    assert result["exact_scope"] is False and result["evidence_valid"] is False


def test_temporal_qualifier_boundary_exactness(run, score, submit, bundle, ownership):
    graph, key = copy.deepcopy(bundle["graph"]), copy.deepcopy(bundle["keys"][1])
    graph["relationships"][0]["valid_from"] = "2026-06-15"
    graph["relationship_support"] = []
    key["required_relationship_groups"][0]["alternatives"][0][0]["valid_from"] = "2026-06-15"
    ownership["valid_from"] = "2026-06-15"
    exact = score(submit(run, task_relevant_relationships=[ownership]), key=key, graph=graph)
    assert exact["required_relationship_recall"] == 0.5
    ownership["valid_from"] = "2026-06-14"
    wrong = score(submit(run, task_relevant_relationships=[ownership]), key=key, graph=graph)
    assert wrong["required_relationship_recall"] == 0
    assert wrong["factual_relationship_precision"] == 0


def test_relationship_diagnostics_can_be_skipped(run, score, bundle):
    key = copy.deepcopy(bundle["keys"][1])
    key["required_relationship_groups"][0]["alternatives"][0][0]["valid_from"] = "2026-06-15"
    result = score(run, key=key, score_relationships=False)
    assert result["exact_scope"] is True and result["strict_success"] is True
    assert result["required_relationship_recall"] is None
    assert result["factual_relationship_precision"] is None
    assert result["relationship_metrics_status"] == "scope_only"


def test_reporting_date_is_required_and_hashes_the_scoring_input(run, score):
    for missing_or_invalid in (None, "2026-02-30", "20261001"):
        with pytest.raises(ArtifactError, match="public task reporting_date"):
            score(run, reporting_date=missing_or_invalid)
    assert score(run, reporting_date="2026-09-30")["input_hash"] != score(run)["input_hash"]


def test_undated_and_dated_claims_use_different_date_rules(run, score, submit, bundle, ownership):
    graph = copy.deepcopy(bundle["graph"])
    graph["relationship_support"] = []
    direct = graph["relationships"][0]
    direct.update(valid_from="2026-03-15", valid_to="2026-10-01")
    key = copy.deepcopy(bundle["keys"][1])
    key["required_relationship_groups"][0]["alternatives"] = [[dict(direct, valid_from=None)]]

    def evaluate(date, **qualifiers):
        answer = submit(run, task_relevant_relationships=[dict(ownership, **qualifiers)])
        return score(answer, graph=graph, key=key, reporting_date=date)

    assert evaluate("2026-03-14")["factual_relationship_precision"] == 0
    before_end = evaluate("2026-03-15")
    assert before_end["factual_relationship_precision"] == 1
    assert before_end["required_relationship_recall"] == 0  # Undated cannot establish the end boundary.
    assert evaluate("2026-10-01")["factual_relationship_precision"] == 0
    start_only = evaluate("2026-10-01", valid_from="2026-03-15")
    assert start_only["factual_relationship_precision"] == 1
    assert start_only["required_relationship_recall"] == 0
    end_only = evaluate("2026-10-01", valid_to="2026-10-01")
    assert end_only["factual_relationship_precision"] == 1
    assert end_only["required_relationship_recall"] == 0.5


def test_wildcard_key_requires_factual_assertion_and_all_non_null_endpoints(run, score, submit, bundle, ownership):
    graph = copy.deepcopy(bundle["graph"])
    graph["relationship_support"] = []
    fact = graph["relationships"][0]
    fact.update(valid_from="2026-03-15", valid_to="2026-11-01")
    key = copy.deepcopy(bundle["keys"][1])
    key["required_relationship_groups"][0]["alternatives"] = [[dict(fact, valid_to=None)]]

    def evaluate(**qualifiers):
        return score(submit(run, task_relevant_relationships=[dict(ownership, **qualifiers)]), graph=graph, key=key)

    good = evaluate(valid_from="2026-03-15", valid_to="2026-11-01")
    assert good["required_relationship_recall"] == 0.5 and good["factual_relationship_precision"] == 1
    overqualified = evaluate(valid_from="2026-03-15", valid_to="2026-11-02")
    assert overqualified["required_relationship_recall"] == 0 and overqualified["factual_relationship_precision"] == 0


def test_transitive_claim_requires_undated_ownership_and_active_path(run, score, submit, bundle, ownership):
    graph = copy.deepcopy(bundle["graph"])
    graph["relationship_support"] = []
    parent, child = graph["relationships"][:2]
    parent["valid_from"] = "2026-03-15"
    child.update(source_id="E002", valid_from="2026-05-01", valid_to="2026-08-01")
    key = copy.deepcopy(bundle["keys"][1])
    key["required_relationship_groups"][0]["alternatives"][0][0]["target_id"] = "E003"
    transitive = dict(ownership, target_id="crm:acct_eu")

    def evaluate(date, **qualifiers):
        answer = submit(run, task_relevant_relationships=[dict(transitive, **qualifiers)])
        return score(answer, graph=graph, key=key, reporting_date=date)

    valid = evaluate("2026-05-01")
    assert valid["factual_relationship_precision"] == 1 and valid["required_relationship_recall"] == 0.5
    dated = evaluate("2026-05-01", valid_from="2026-05-01", valid_to="2026-08-01")
    assert dated["factual_relationship_precision"] == 0 and dated["required_relationship_recall"] == 0

    # Remove the transitive key assertion so the task remains valid at these alternative dates.
    key["required_relationship_groups"].pop(0)
    assert evaluate("2026-08-01")["factual_relationship_precision"] == 0
    parent.update(valid_from=None, valid_to="2026-05-01")
    assert evaluate("2026-04-30")["factual_relationship_precision"] == 0
    assert evaluate("2026-05-01")["factual_relationship_precision"] == 0


def test_optional_relationship_is_relevant_but_does_not_satisfy_group(run, score, submit, bundle, ownership):
    graph = copy.deepcopy(bundle["graph"])
    optional = next(edge for edge in graph["relationships"] if edge["relation_type"] == "reseller_for")
    optional.update(valid_from="2026-01-01", valid_to="2026-11-01")
    key = copy.deepcopy(bundle["keys"][1])
    key["optional_relationships"] = [dict(optional, valid_from=None, valid_to=None)]
    claim = dict(ownership, source_id="crm:acct_mer", relation_type="reseller_for", target_id="crm:acct_eu",
                 valid_from="2026-01-01")
    answer = submit(run, task_relevant_relationships=[claim])
    result = score(answer, graph=graph, key=key)
    assert (result["factual_relationship_precision"], result["irrelevant_assertion_count"],
            result["required_relationship_recall"]) == (1, 0, 0)
    claim["valid_from"] = None
    result = score(submit(run, task_relevant_relationships=[claim]), graph=graph, key=key)
    assert result["factual_relationship_precision"] == 1
    key["optional_relationships"] = []
    assert score(submit(run, task_relevant_relationships=[claim]), graph=graph, key=key,
                 reporting_date="2026-11-01")["factual_relationship_precision"] == 0
