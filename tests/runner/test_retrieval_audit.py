from revenuescope.runner.retrieval_audit import SearchStep, audit_route, probe_public_coverage


RECORDS = [
    {"app": "crm", "record_id": "crm:001", "title": "Atlas open"},
    {"app": "crm", "record_id": "crm:002", "title": "Atlas open"},
    {"app": "finance", "record_id": "finance:001", "title": "Atlas owner"},
]
ROUTE = [SearchStep("crm", "Atlas", pages=2), SearchStep("finance", "Atlas")]


def test_retrieval_audit_accepts_complete_alternative_and_records_calls():
    audit = audit_route(
        RECORDS, ROUTE, [["crm:002", "finance:001"], ["crm:001", "slack:001"]],
        max_tool_calls=3, page_size=1,
    )
    assert audit.complete and audit.tool_calls == 3
    assert audit.missing_by_alternative == ((), ("slack:001",))
    assert audit.tool_error is None


def test_retrieval_audit_reports_missing_evidence_when_budget_exhausts():
    audit = audit_route(
        RECORDS, ROUTE, [["crm:002", "finance:001"]], max_tool_calls=2, page_size=1,
    )
    assert not audit.complete and audit.tool_calls == 2
    assert audit.missing_by_alternative == (("finance:001",),)
    assert audit.tool_error == "tool_budget_exhausted"


def test_probe_expands_only_from_already_returned_records():
    records = [
        {"app": "crm", "record_id": "crm:001", "title": "Atlas",
         "fields": {"supplier": "Unicorn"}},
        {"app": "finance", "record_id": "finance:001", "title": "Unicorn"},
    ]
    report = probe_public_coverage(records, "Atlas", max_search_calls=6)
    assert report.complete and report.observed_ids == ("crm:001", "finance:001")
    partial = probe_public_coverage(records, "Atlas", max_search_calls=3)
    assert partial.missing_by_alternative == (("finance:001",),)
