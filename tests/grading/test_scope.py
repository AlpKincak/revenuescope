import copy
import json

import pytest

from revenuescope.grading.scorer import ArtifactError, grade


def test_correct_and_equal_total_trap(run, score, submit):
    good = score(run)
    assert (good["exact_scope"], good["strict_success"], good["f1"], good["gross_scope_error_cents"]) == (True, True, 1, 0)
    bad = score(submit(run, included_record_ids=["crm:opp_003", "crm:opp_004"]))
    assert bad["numerical_correct"] is True
    assert bad["exact_scope"] is False and bad["strict_success"] is False
    assert (bad["f1"], bad["gross_scope_error_cents"], bad["normalized_scope_error"]) == (0, 24000000, 0.75)
    assert bad["missing_ids"] == ["D001"] and bad["extra_ids"] == ["D003", "D004"]


def test_wrong_total_keeps_scope(run, score, submit):
    result = score(submit(run, total_usd_cents=11999999))
    assert result["exact_scope"] is True
    assert result["numerical_correct"] is False and result["strict_success"] is False


@pytest.mark.parametrize("ids,amount,f1,error", [
    (["crm:opp_001", "crm:opp_002"], 20000000, 2 / 3, 8000000),
    ([], 0, 0, 12000000),
    (["crm:opp_002"], 8000000, 0, 20000000),
])
def test_missing_extra_and_empty(ids, amount, f1, error, run, score, submit):
    result = score(submit(run, included_record_ids=ids, total_usd_cents=amount))
    assert result["exact_scope"] is False
    assert result["f1"] == f1 and result["gross_scope_error_cents"] == error
    if not ids:
        assert result["precision"] == 1 and result["recall"] == 0


@pytest.mark.parametrize("unknown", ["crm:opp_999", "D001", "CRM:opp_001", "slack:msg_028", "crm:acct_us"])
def test_reject_unknown_hidden_source_and_entity_as_financial(unknown, run, score, submit):
    result = score(submit(run, included_record_ids=[unknown]))
    assert result["exact_scope"] is False and result["strict_success"] is False
    assert result["invalid_ids"] == [unknown]
    assert result["included_canonical_ids"] is None
    assert result["f1"] is None and result["gross_scope_error_cents"] is None


def test_aliases_reorder_dedup_and_overcount(run, score, submit, bundle):
    assert score(submit(run, included_record_ids=["finance:contract_007"]))["strict_success"] is True
    repeated = submit(run, included_record_ids=["crm:opp_001", "finance:contract_007", "crm:opp_001"])
    result = score(repeated)
    assert result["exact_scope"] is True and result["strict_success"] is True
    assert result["duplicate_ids"] == ["finance:contract_007", "crm:opp_001"]
    assert score(submit(repeated, total_usd_cents=36000000))["strict_success"] is False
    first = copy.deepcopy(run)
    first["task_id"] = "dev_atlas_001_t01"
    for ids in (["crm:opp_001", "crm:opp_002"], ["finance:contract_008", "finance:contract_007"]):
        assert score(submit(first, included_record_ids=ids, total_usd_cents=20000000), key=bundle["keys"][0])["strict_success"] is True


@pytest.mark.parametrize("amount", [True, False, 12000000.0, "12000000", -1, None])
def test_money_requires_nonnegative_integer(amount, run, score, submit):
    result = score(submit(run, total_usd_cents=amount))
    assert result["schema_valid"] is False
    assert result["exact_scope"] is False and result["strict_success"] is False
    assert result["numerical_correct"] is False


@pytest.mark.parametrize("field,value", [
    ("included_record_ids", "crm:opp_001"), ("included_record_ids", [1]),
    ("evidence_record_ids", None), ("task_relevant_relationships", {}), ("extra", "unexpected"),
])
def test_wrong_output_shape(field, value, run, score, submit):
    result = score(submit(run, **{field: value}))
    assert result["schema_valid"] is False and result["strict_success"] is False


@pytest.mark.parametrize("missing", ["included_record_ids", "total_usd_cents", "evidence_record_ids", "task_relevant_relationships"])
def test_missing_field(missing, run, score):
    del run["submission_parsed"][missing]
    run["submission_raw"] = json.dumps(run["submission_parsed"])
    result = score(run)
    assert result["schema_valid"] is False and result["exact_scope"] is False


def test_true_empty_scope_and_zero_denominator(run, score, submit, bundle):
    key = copy.deepcopy(bundle["keys"][1])
    key.update(included_canonical_ids=[], total_usd_cents=0)
    empty = submit(run, included_record_ids=[], total_usd_cents=0, evidence_record_ids=[])
    result = score(empty, key=key)
    assert (result["exact_scope"], result["strict_success"], result["precision"], result["recall"], result["f1"]) == (True, True, 1, 1, 1)
    nonempty = score(run, key=key)
    assert (nonempty["precision"], nonempty["recall"], nonempty["f1"]) == (0, 1, 0)
    graph = copy.deepcopy(bundle["graph"])
    for record in graph["financial_records"]:
        record["value_usd_cents"] = 0
    key["eligible_universe_usd_cents"] = 0
    assert score(empty, key=key, graph=graph)["normalized_scope_error"] is None


def test_canonical_ids_only_when_explicitly_visible(run, score, submit, bundle):
    run["condition"] = "C"
    visibility = copy.deepcopy(bundle["visibility"]["B"])
    visibility["object_ids"].append("D001")
    visibility["financial_record_ids"].append("D001")
    key = copy.deepcopy(bundle["keys"][1])
    key["oracle_sufficient_evidence_sets"] = key["sufficient_evidence_sets"]
    result = score(submit(run, included_record_ids=["D001"]), visibility=visibility, key=key)
    assert result["exact_scope"] is True


@pytest.mark.parametrize("change", ["key_total", "eligible_total", "alias_conflict", "join", "raw_disagrees", "version"])
def test_bad_pipeline_input_raises_not_model_failure(change, run, bundle):
    key = bundle["keys"][1]
    if change == "key_total": key["total_usd_cents"] = 1
    if change == "eligible_total": key["eligible_universe_usd_cents"] = 1
    if change == "alias_conflict": bundle["id_map"].append(bundle["id_map"][0])
    if change == "join": run["task_id"] = "wrong"
    if change == "raw_disagrees": run["submission_raw"] = "{}"
    if change == "version": run["schema_version"] = "2.0.0"
    with pytest.raises(ArtifactError):
        grade(run, key, bundle["id_map"], bundle["graph"], bundle["visibility"]["B"], reporting_date="2026-10-01")


def test_immutable_deterministic_replay(run, bundle, score):
    before = copy.deepcopy((run, bundle))
    first, second = score(run), score(run)
    assert first == second
    assert len(first["score_hash"]) == 64
    assert (run, bundle) == before
