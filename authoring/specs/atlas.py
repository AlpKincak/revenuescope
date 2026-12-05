"""DATA-00 shared Atlas development fixture (playbook section 8).

Deliberately simple integration contract. NEVER include in final results.
PRIVATE: this file contains hand-derived answers.
"""

ENV = {
    "environment_id": "dev_atlas_001",
    "split": "dev",
    "family": "commercial",
    "output_dir": "fixtures/atlas",
    "title": "Atlas Group (shared development fixture)",
    "description": "Atlas Group owns Atlas US and Atlas Europe; Meridian distributes to Atlas Europe; "
                   "Atlas Consulting is unrelated despite the similar name.",
}

ENTITIES = [
    ("E001", "Atlas Group", "company"),
    ("E002", "Atlas US Inc.", "company"),
    ("E003", "Atlas Europe Ltd.", "company"),
    ("E004", "Meridian Distribution", "company"),
    ("E005", "Atlas Consulting LLC", "company"),
]

RECORDS = [
    dict(id="D001", record_type="opportunity", end_customer_id="E002", contracting_party_id="E002",
         value_usd_cents=12000000, status="open", created_date="2026-07-14"),
    dict(id="D002", record_type="opportunity", end_customer_id="E003", contracting_party_id="E004",
         value_usd_cents=8000000, status="open", created_date="2026-08-03"),
    dict(id="D003", record_type="opportunity", end_customer_id="E004", contracting_party_id="E004",
         value_usd_cents=5000000, status="open", created_date="2026-08-19"),
    dict(id="D004", record_type="opportunity", end_customer_id="E005", contracting_party_id="E005",
         value_usd_cents=7000000, status="open", created_date="2026-09-02"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", None, None),
    ("E004", "reseller_for", "E003", None, None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    # ---------------- CRM accounts
    dict(record_id="crm:acct_group", record_type="account", title="Atlas Group",
         text="Global parent account for the Atlas family of companies.",
         fields={"account_name": "Atlas Group", "account_type": "customer", "industry": "Industrial equipment",
                 "parent_account": None, "owner": "Dana Whitfield"}, created_at="2025-11-02T15:10:00Z"),
    dict(record_id="crm:acct_us", record_type="account", title="Atlas US",
         text="North American operating company.",
         fields={"account_name": "Atlas US", "account_type": "customer", "parent_account": "crm:acct_group",
                 "owner": "Dana Whitfield"}, created_at="2025-11-02T15:12:00Z"),
    dict(record_id="crm:acct_eu", record_type="account", title="Atlas EU",
         text="European entity. Legal name on contracts may differ.",
         fields={"account_name": "Atlas EU", "account_type": "customer", "parent_account": None,
                 "owner": "Priya Raman"}, created_at="2026-02-11T09:40:00Z"),
    dict(record_id="crm:acct_mer", record_type="account", title="Meridian",
         text="Channel partner (distributor) for EMEA.",
         fields={"account_name": "Meridian", "account_type": "partner", "parent_account": None,
                 "owner": "Priya Raman"}, created_at="2025-06-20T10:00:00Z"),
    dict(record_id="crm:acct_cons", record_type="account", title="Atlas Consulting",
         text="Management consultancy based in Chicago.",
         fields={"account_name": "Atlas Consulting", "account_type": "customer", "parent_account": None,
                 "owner": "Marcus Lee"}, created_at="2026-03-05T14:22:00Z"),
    # ---------------- CRM opportunities
    dict(record_id="crm:opp_001", record_type="opportunity", title="Atlas US - Fleet Analytics Platform",
         text="Annual subscription for fleet analytics across US plants.",
         fields={"account": "crm:acct_us", "stage": "Proposal", "status": "open", "acv_usd_cents": 12000000,
                 "close_date_target": "2026-11-30", "owner": "Dana Whitfield"}, created_at="2026-07-14T16:00:00Z"),
    dict(record_id="crm:opp_002", record_type="opportunity", title="Meridian - EMEA Analytics Rollout",
         text="Partner-sourced deal. Meridian is placing the order.",
         fields={"account": "crm:acct_mer", "stage": "Negotiation", "status": "open", "acv_usd_cents": 8000000,
                 "close_date_target": "2026-12-15", "owner": "Priya Raman"}, created_at="2026-08-03T11:30:00Z"),
    dict(record_id="crm:opp_003", record_type="opportunity", title="Meridian - Internal Ops Licenses",
         text="Meridian buying seats for its own operations team.",
         fields={"account": "crm:acct_mer", "stage": "Discovery", "status": "open", "acv_usd_cents": 5000000,
                 "close_date_target": "2027-01-31", "owner": "Priya Raman"}, created_at="2026-08-19T13:05:00Z"),
    dict(record_id="crm:opp_004", record_type="opportunity", title="Atlas Consulting - Advisory Dashboards",
         text="Dashboards for consulting engagements.",
         fields={"account": "crm:acct_cons", "stage": "Proposal", "status": "open", "acv_usd_cents": 7000000,
                 "close_date_target": "2026-12-01", "owner": "Marcus Lee"}, created_at="2026-09-02T17:45:00Z"),
    # ---------------- Slack
    dict(record_id="slack:msg_027", record_type="message", title="#emea-deals",
         text="Heads up: the Meridian EMEA rollout (crm:opp_002) is really the deployment for Atlas EU. "
              "Meridian is just the paper on this one.",
         fields={"channel": "#emea-deals", "author": "Priya Raman", "references": ["crm:opp_002"]},
         created_at="2026-08-04T08:12:00Z"),
    dict(record_id="slack:msg_028", record_type="message", title="#emea-deals",
         text="To clarify for finance: 'Atlas EU' in CRM is Atlas Europe Ltd., the European subsidiary of "
              "Atlas Group. Meridian is the authorised reseller that sells to Atlas Europe Ltd.",
         fields={"channel": "#emea-deals", "author": "Owen Brandt", "references": ["crm:acct_eu", "crm:acct_mer"]},
         created_at="2026-08-04T09:30:00Z"),
    dict(record_id="slack:msg_029", record_type="message", title="#emea-deals",
         text="Separate thing: crm:opp_003 is Meridian's own internal purchase for their ops team, not a "
              "customer deployment.",
         fields={"channel": "#emea-deals", "author": "Priya Raman", "references": ["crm:opp_003"]},
         created_at="2026-08-20T10:02:00Z"),
    # ---------------- Finance accounts and ownership
    dict(record_id="finance:acct_001", record_type="legal_entity", title="Atlas Group Holdings",
         text="", fields={"legal_name": "Atlas Group", "registration_country": "US", "crm_account": "crm:acct_group"},
         created_at="2025-11-03T12:00:00Z"),
    dict(record_id="finance:acct_002", record_type="legal_entity", title="Atlas US Inc.",
         text="", fields={"legal_name": "Atlas US Inc.", "registration_country": "US", "crm_account": "crm:acct_us"},
         created_at="2025-11-03T12:00:00Z"),
    dict(record_id="finance:acct_003", record_type="legal_entity", title="Atlas Europe Ltd.",
         text="", fields={"legal_name": "Atlas Europe Ltd.", "registration_country": "IE", "crm_account": None},
         created_at="2026-02-12T12:00:00Z"),
    dict(record_id="finance:acct_004", record_type="legal_entity", title="Meridian Distribution",
         text="", fields={"legal_name": "Meridian Distribution B.V.", "registration_country": "NL",
                          "crm_account": "crm:acct_mer"}, created_at="2025-06-21T12:00:00Z"),
    dict(record_id="finance:acct_005", record_type="legal_entity", title="Atlas Consulting LLC",
         text="", fields={"legal_name": "Atlas Consulting LLC", "registration_country": "US",
                          "crm_account": "crm:acct_cons"}, created_at="2026-03-06T12:00:00Z"),
    dict(record_id="finance:ownership_001", record_type="ownership_register", title="Atlas Group ownership register",
         text="Atlas Group holds 100% of Atlas US Inc. (finance:acct_002) and 100% of Atlas Europe Ltd. "
              "(finance:acct_003). Atlas Consulting LLC is not a group company.",
         fields={"parent": "finance:acct_001", "subsidiaries": ["finance:acct_002", "finance:acct_003"],
                 "references": ["finance:acct_001", "finance:acct_002", "finance:acct_003"]},
         created_at="2026-02-12T12:30:00Z"),
    # ---------------- Finance contract references (aliases of the same pipeline opportunities)
    dict(record_id="finance:contract_007", record_type="order_form_draft", title="OF-7 Atlas US",
         text="Draft order form for pipeline deal crm:opp_001.",
         fields={"pipeline_ref": "crm:opp_001", "end_customer": "finance:acct_002", "contracting_party": "finance:acct_002",
                 "acv_usd_cents": 12000000, "references": ["crm:opp_001"]}, created_at="2026-07-20T12:00:00Z"),
    dict(record_id="finance:contract_008", record_type="order_form_draft", title="OF-8 Meridian / Atlas Europe",
         text="Draft order form for pipeline deal crm:opp_002. Contracting party Meridian; deployment customer "
              "Atlas Europe Ltd.",
         fields={"pipeline_ref": "crm:opp_002", "end_customer": "finance:acct_003", "contracting_party": "finance:acct_004",
                 "acv_usd_cents": 8000000, "references": ["crm:opp_002"]}, created_at="2026-08-05T12:00:00Z"),
    dict(record_id="finance:contract_009", record_type="order_form_draft", title="OF-9 Meridian internal",
         text="Draft order form for pipeline deal crm:opp_003.",
         fields={"pipeline_ref": "crm:opp_003", "end_customer": "finance:acct_004", "contracting_party": "finance:acct_004",
                 "acv_usd_cents": 5000000, "references": ["crm:opp_003"]}, created_at="2026-08-21T12:00:00Z"),
    dict(record_id="finance:contract_010", record_type="order_form_draft", title="OF-10 Atlas Consulting",
         text="Draft order form for pipeline deal crm:opp_004.",
         fields={"pipeline_ref": "crm:opp_004", "end_customer": "finance:acct_005", "contracting_party": "finance:acct_005",
                 "acv_usd_cents": 7000000, "references": ["crm:opp_004"]}, created_at="2026-09-03T12:00:00Z"),
]

ID_MAP = {
    "crm:acct_group": "E001", "crm:acct_us": "E002", "crm:acct_eu": "E003", "crm:acct_mer": "E004",
    "crm:acct_cons": "E005",
    "finance:acct_001": "E001", "finance:acct_002": "E002", "finance:acct_003": "E003",
    "finance:acct_004": "E004", "finance:acct_005": "E005",
    "crm:opp_001": "D001", "crm:opp_002": "D002", "crm:opp_003": "D003", "crm:opp_004": "D004",
    "finance:contract_007": "D001", "finance:contract_008": "D002", "finance:contract_009": "D003",
    "finance:contract_010": "D004",
}

_REPORTING = "2026-10-01"
_COMMON = ("Use the open sales pipeline as of 2026-10-01 (reporting date). Metric: annual contract value "
           "(ACV) of open opportunities, in USD cents; ACV is pipeline value, not recognized revenue. Count each "
           "underlying opportunity once even if it appears in several systems. Atlas Group means Atlas Group and "
           "every company it owns on the reporting date.")
_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}

_OWNS_EU = {"requirement_id": "R1", "description": "Atlas Group owns Atlas Europe",
            "alternatives": [[("E001", "owns", "E003", None, None)]]}
_OWNS_US = {"requirement_id": "R2", "description": "Atlas Group owns Atlas US",
            "alternatives": [[("E001", "owns", "E002", None, None)]]}
_D002_ROLES = {"requirement_id": "R3", "description": "Atlas Europe is end customer and Meridian contracting party of the Meridian EMEA deal",
               "alternatives": [[("E003", "end_customer_of", "D002", None, None),
                                 ("E004", "contracting_party_of", "D002", None, None)]]}
_RESELLER = {"requirement_id": "R4", "description": "Meridian resells to Atlas Europe",
             "alternatives": [[("E004", "reseller_for", "E003", None, None)]]}

_FULL_EVIDENCE = ["crm:opp_001", "crm:opp_002", "crm:opp_003", "crm:opp_004", "finance:ownership_001",
                  "finance:contract_007", "finance:contract_008", "finance:contract_009", "finance:contract_010",
                  "slack:msg_028"]

TASKS = [
    dict(suffix="t01", difficulty=1, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Atlas Group's end-customer open pipeline: include every open opportunity whose end "
                   "customer (the company deploying the product) is an Atlas Group company, whether sold directly "
                   "or through a distributor. Exclude opportunities whose end customer is outside Atlas Group. "
                   + _COMMON,
         rule_spec={"record_types": ["opportunity"], "status_in": ["open"], "predicate": _SCOPE},
         hand_expected=["D001", "D002"], hand_total_usd_cents=20000000,
         required_relationship_groups=[_OWNS_US, _OWNS_EU, _D002_ROLES],
         optional_relationships=[("E004", "reseller_for", "E003", None, None)],
         sufficient_evidence_sets=[_FULL_EVIDENCE,
                                   ["crm:opp_001", "crm:opp_002", "crm:opp_003", "crm:opp_004", "crm:acct_us",
                                    "finance:ownership_001", "finance:contract_008", "finance:contract_009",
                                    "finance:contract_010", "slack:msg_028"]],
         rationale="D001 (Atlas US) and D002 (Atlas Europe via Meridian) have Atlas Group end customers. D003 is "
                   "Meridian's own purchase; D004 is Atlas Consulting, unrelated despite its name."),
    dict(suffix="t02", difficulty=2, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Atlas Group's direct-sales open pipeline: include only open opportunities whose end "
                   "customer is an Atlas Group company AND whose contracting party (the company signing and paying) "
                   "is also an Atlas Group company. Exclude distributor-mediated deals and deals for companies "
                   "outside Atlas Group. " + _COMMON,
         rule_spec={"record_types": ["opportunity"], "status_in": ["open"],
                    "predicate": {"all": [_SCOPE, {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D001"], hand_total_usd_cents=12000000,
         required_relationship_groups=[_OWNS_US, _OWNS_EU, _D002_ROLES],
         sufficient_evidence_sets=[_FULL_EVIDENCE],
         rationale="Only D001 is signed by an Atlas company for an Atlas end customer. D002 exits because Meridian, "
                   "an outside distributor, is its contracting party."),
    dict(suffix="t03", difficulty=2, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Atlas Group's indirect-sales open pipeline: include only open opportunities whose end "
                   "customer is an Atlas Group company, whose contracting party is an outside distributor (not an "
                   "Atlas Group company), and where that distributor has a reseller relationship with the end "
                   "customer. " + _COMMON,
         rule_spec={"record_types": ["opportunity"], "status_in": ["open"],
                    "predicate": {"all": [_SCOPE, {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D002"], hand_total_usd_cents=8000000,
         required_relationship_groups=[_OWNS_EU, _D002_ROLES, _RESELLER],
         sufficient_evidence_sets=[_FULL_EVIDENCE],
         rationale="D002 is the only Atlas end-customer deal contracted through Meridian, which resells to Atlas "
                   "Europe. D001 exits (direct)."),
]
