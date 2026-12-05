"""DATA-03 held-out world — Family I (commercial), captive distributor. PRIVATE: contains hand answers.

Harbor Foods Group owns Harbor Foods Retail (which owns Harbor Kitchens, multi-hop) and Harbor Trading Co., a
captive distributor. Harbor Trading contracts one deal for Harbor Foods Retail (direct, because the contracting
party is a group company even though it is a distributor) and resells to Seaside Grocers, an outside customer
(not Harbor end-customer pipeline). Northwind Distributors is an outside authorised distributor for Harbor Kitchens.
Harborview Capital is unrelated.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_harbor_001", "split": "heldout", "family": "commercial",
    "output_dir": "data/heldout/heldout_harbor_001",
    "title": "Harbor Foods (held-out, commercial)",
    "description": "Captive (group-owned) distributor vs outside distributor; captive distributor resale to an external "
                   "customer; multi-hop; similar-name distractor.",
}

ENTITIES = [
    ("E001", "Harbor Foods Group plc", "company"),
    ("E002", "Harbor Foods Retail Ltd", "company"),
    ("E003", "Harbor Trading Co. Ltd", "company"),
    ("E004", "Seaside Grocers Inc.", "company"),
    ("E005", "Northwind Distributors Ltd", "company"),
    ("E006", "Harbor Kitchens Ltd", "company"),
    ("E007", "Harborview Capital LLP", "company"),
]


def _opp(i, ec, cp, cents, created, status="open"):
    return dict(id=i, record_type="opportunity", end_customer_id=ec, contracting_party_id=cp,
                value_usd_cents=cents, status=status, created_date=created)


RECORDS = [
    _opp("D001", "E002", "E002", 8000000, "2026-05-04"),
    _opp("D002", "E006", "E005", 4500000, "2026-06-18"),
    _opp("D003", "E004", "E003", 6000000, "2026-07-07"),
    _opp("D004", "E002", "E003", 3000000, "2026-07-29"),
    _opp("D005", "E005", "E005", 2500000, "2026-08-14"),
    _opp("D006", "E007", "E007", 7000000, "2026-06-02"),
    _opp("D007", "E006", "E006", 1500000, "2026-02-09", status="closed_lost"),
    _opp("D008", "E001", "E001", 5000000, "2026-09-01"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", None, None),
    ("E002", "owns", "E006", None, None),
    ("E003", "reseller_for", "E004", None, None),
    ("E005", "reseller_for", "E006", None, None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_hfg", "account", "Harbor Foods Group", "2025-03-10T09:00:00Z", "Food group, Bristol.",
      account_name="Harbor Foods Group", account_type="customer", parent_account=None, owner="Nina Clarke"),
    V("crm:acct_hfr", "account", "Harbor Foods Retail", "2025-03-10T09:05:00Z", "Grocery retail arm.",
      account_name="Harbor Foods Retail", account_type="customer", parent_account="crm:acct_hfg", owner="Nina Clarke"),
    V("crm:acct_htc", "account", "Harbor Trading", "2025-03-10T09:10:00Z", "Distribution partner.",
      account_name="Harbor Trading", account_type="partner", parent_account=None, owner="Tariq Aziz"),
    V("crm:acct_hk", "account", "Harbor Kitchens", "2025-11-03T09:00:00Z", "Prepared-meals kitchens.",
      account_name="Harbor Kitchens", account_type="customer", parent_account=None, owner="Nina Clarke"),
    V("crm:acct_ssg", "account", "Seaside Grocers", "2026-06-25T09:00:00Z", "Independent grocer chain, Cornwall.",
      account_name="Seaside Grocers", account_type="customer", parent_account=None, owner="Tariq Aziz"),
    V("crm:acct_nwd", "account", "Northwind Distributors", "2025-01-20T09:00:00Z", "Foodservice tech distributor.",
      account_name="Northwind Distributors", account_type="partner", parent_account=None, owner="Tariq Aziz"),
    V("crm:acct_hvc", "account", "Harborview Capital", "2026-05-28T09:00:00Z", "Investment firm, London.",
      account_name="Harborview Capital", account_type="customer", parent_account=None, owner="Nina Clarke"),
    V("crm:opp_h01", "opportunity", "Harbor Foods Retail - Store Replenishment AI", "2026-05-04T14:00:00Z",
      "Harbor Foods Retail signs and is billed directly; deployment at its own stores.", account="crm:acct_hfr", status="open", stage="Proposal", acv_usd_cents=8000000),
    V("crm:opp_h02", "opportunity", "Northwind - Kitchen Yield Analytics (resale)", "2026-06-18T10:00:00Z",
      "Partner deal for Harbor Kitchens; Northwind places the order.", account="crm:acct_nwd", status="open",
      stage="Negotiation", acv_usd_cents=4500000),
    V("crm:opp_h03", "opportunity", "Harbor Trading - Seaside Shelf Analytics (resale)", "2026-07-07T11:30:00Z",
      "Harbor Trading reselling to Seaside Grocers.", account="crm:acct_htc", status="open", stage="Proposal",
      acv_usd_cents=6000000),
    V("crm:opp_h04", "opportunity", "Harbor Trading - Retail Pricing Engine", "2026-07-29T15:00:00Z",
      "Ordered through Harbor Trading for deployment at Harbor Foods Retail.", account="crm:acct_htc", status="open",
      stage="Proposal", acv_usd_cents=3000000),
    V("crm:opp_h05", "opportunity", "Northwind - Internal CRM Analytics", "2026-08-14T09:00:00Z",
      "Northwind's own use.", account="crm:acct_nwd", status="open", stage="Discovery", acv_usd_cents=2500000),
    V("crm:opp_h06", "opportunity", "Harborview Capital - Portfolio Dashboards", "2026-06-02T13:00:00Z",
      account="crm:acct_hvc", status="open", stage="Discovery", acv_usd_cents=7000000),
    V("crm:opp_h07", "opportunity", "Harbor Kitchens - Food Safety Logs", "2026-02-09T10:00:00Z",
      account="crm:acct_hk", status="closed_lost", stage="Closed Lost", acv_usd_cents=1500000),
    V("crm:opp_h08", "opportunity", "Harbor Foods Group - Group Finance Planning", "2026-09-01T16:00:00Z",
      "Harbor Foods Group plc signs and is billed directly; used by group finance.", account="crm:acct_hfg", status="open", stage="Proposal", acv_usd_cents=5000000),
    V("slack:msg_h1", "message", "#food-accounts", "2026-07-30T09:00:00Z",
      "Note on crm:opp_h04: Harbor Trading is Harbor Foods Group's own trading/distribution company. They're "
      "placing the pricing engine order for Harbor Foods Retail.", channel="#food-accounts", author="Tariq Aziz",
      references=["crm:opp_h04"]),
    V("slack:msg_h2", "message", "#food-accounts", "2026-07-08T09:00:00Z",
      "crm:opp_h03 is Harbor Trading reselling shelf analytics to Seaside Grocers, an independent chain. Seaside is "
      "not part of Harbor.", channel="#food-accounts", author="Tariq Aziz", references=["crm:opp_h03"]),
    V("slack:msg_h3", "message", "#food-accounts", "2026-06-19T10:00:00Z",
      "Northwind is the authorised distributor for Harbor Kitchens; crm:opp_h02 deploys at the Harbor Kitchens sites.",
      channel="#food-accounts", author="Nina Clarke", references=["crm:opp_h02"]),
    V("slack:msg_h4", "message", "#food-accounts", "2026-06-03T12:00:00Z",
      "Harborview Capital is an investment firm with no link to Harbor Foods.", channel="#food-accounts",
      author="Nina Clarke", references=["crm:acct_hvc"]),
    V("finance:le_h1", "legal_entity", "Harbor Foods Group plc", "2025-03-11T09:00:00Z",
      legal_name="Harbor Foods Group plc", crm_account="crm:acct_hfg"),
    V("finance:le_h2", "legal_entity", "Harbor Foods Retail Ltd", "2025-03-11T09:00:00Z",
      legal_name="Harbor Foods Retail Ltd", crm_account="crm:acct_hfr"),
    V("finance:le_h3", "legal_entity", "Harbor Trading Co. Ltd", "2025-03-11T09:00:00Z",
      legal_name="Harbor Trading Co. Ltd", crm_account="crm:acct_htc"),
    V("finance:le_h4", "legal_entity", "Seaside Grocers Inc.", "2026-06-26T09:00:00Z",
      legal_name="Seaside Grocers Inc.", crm_account="crm:acct_ssg"),
    V("finance:le_h5", "legal_entity", "Northwind Distributors Ltd", "2025-01-21T09:00:00Z",
      legal_name="Northwind Distributors Ltd", crm_account="crm:acct_nwd"),
    V("finance:le_h6", "legal_entity", "Harbor Kitchens Ltd", "2025-11-04T09:00:00Z",
      legal_name="Harbor Kitchens Ltd", crm_account="crm:acct_hk"),
    V("finance:le_h7", "legal_entity", "Harborview Capital LLP", "2026-05-29T09:00:00Z",
      legal_name="Harborview Capital LLP", crm_account="crm:acct_hvc"),
    V("finance:own_h1", "ownership_register", "Harbor Foods Group plc - group structure", "2026-01-04T09:00:00Z",
      "Harbor Foods Group plc (finance:le_h1) owns 100% of Harbor Foods Retail Ltd (finance:le_h2) and 100% of Harbor "
      "Trading Co. Ltd (finance:le_h3). Harbor Foods Retail Ltd owns 100% of Harbor Kitchens Ltd (finance:le_h6).",
      holdings=[{"parent": "finance:le_h1", "subsidiary": "finance:le_h2"},
                {"parent": "finance:le_h1", "subsidiary": "finance:le_h3"},
                {"parent": "finance:le_h2", "subsidiary": "finance:le_h6"}],
      references=["finance:le_h1", "finance:le_h2", "finance:le_h3", "finance:le_h6"]),
    V("finance:rsl_h1", "reseller_agreement", "Authorised resellers register", "2026-01-04T10:00:00Z",
      "Northwind Distributors Ltd (finance:le_h5) is authorised to resell to Harbor Kitchens Ltd (finance:le_h6). "
      "Harbor Trading Co. Ltd (finance:le_h3) is authorised to resell to Seaside Grocers Inc. (finance:le_h4).",
      authorisations=[{"reseller": "finance:le_h5", "end_customer": "finance:le_h6"},
                      {"reseller": "finance:le_h3", "end_customer": "finance:le_h4"}],
      references=["finance:le_h5", "finance:le_h6", "finance:le_h3", "finance:le_h4"]),
    V("finance:bk_h02", "booking_draft", "BK-H02 Kitchen Yield Analytics", "2026-06-20T09:00:00Z",
      "Booking draft for crm:opp_h02.", pipeline_ref="crm:opp_h02", bill_to="finance:le_h5", deploy_at="finance:le_h6",
      acv_usd_cents=4500000, references=["crm:opp_h02"]),
    V("finance:bk_h03", "booking_draft", "BK-H03 Seaside Shelf Analytics", "2026-07-09T09:00:00Z",
      "Booking draft for crm:opp_h03.", pipeline_ref="crm:opp_h03", bill_to="finance:le_h3", deploy_at="finance:le_h4",
      acv_usd_cents=6000000, references=["crm:opp_h03"]),
    V("finance:bk_h04", "booking_draft", "BK-H04 Retail Pricing Engine", "2026-07-31T09:00:00Z",
      "Booking draft for crm:opp_h04.", pipeline_ref="crm:opp_h04", bill_to="finance:le_h3", deploy_at="finance:le_h2",
      acv_usd_cents=3000000, references=["crm:opp_h04"]),
    V("finance:bk_h05", "booking_draft", "BK-H05 Internal CRM Analytics", "2026-08-15T09:00:00Z",
      "Booking draft for crm:opp_h05.", pipeline_ref="crm:opp_h05", bill_to="finance:le_h5", deploy_at="finance:le_h5",
      acv_usd_cents=2500000, references=["crm:opp_h05"]),
]

ID_MAP = {
    "crm:acct_hfg": "E001", "crm:acct_hfr": "E002", "crm:acct_htc": "E003", "crm:acct_ssg": "E004",
    "crm:acct_nwd": "E005", "crm:acct_hk": "E006", "crm:acct_hvc": "E007",
    **{f"finance:le_h{i}": f"E00{i}" for i in range(1, 8)},
    **{f"crm:opp_h0{i}": f"D00{i}" for i in range(1, 9)},
    "finance:bk_h02": "D002", "finance:bk_h03": "D003", "finance:bk_h04": "D004", "finance:bk_h05": "D005",
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV "
           "of open pipeline in USD cents. Count each underlying opportunity once. 'Harbor group' means Harbor Foods "
           "Group plc and every company it owns directly or indirectly on the reporting date. The end customer is the "
           "company where the product is deployed; the contracting party is the company billed. Direct sale: the "
           "contracting party is a Harbor group company, INCLUDING a group-owned distributor. Indirect sale: the "
           "contracting party is an outside (non-group) distributor authorised to resell to that end customer.")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}

R_HFR = {"requirement_id": "R1", "description": "Harbor Foods Group owns Harbor Foods Retail",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_HK = {"requirement_id": "R2", "description": "Harbor Kitchens is in the group (via Retail)",
        "alternatives": [[("E002", "owns", "E006", None, None)], [("E001", "owns", "E006", None, None)]]}
R_HTC = {"requirement_id": "R3", "description": "Harbor Trading is a group company and contracts the pricing engine for Retail",
         "alternatives": [[("E001", "owns", "E003", None, None), ("E003", "contracting_party_of", "D004", None, None),
                           ("E002", "end_customer_of", "D004", None, None)]]}
R_D003 = {"requirement_id": "R4", "description": "Seaside (outside the group) is end customer of the Harbor Trading resale",
          "alternatives": [[("E004", "end_customer_of", "D003", None, None)]]}
R_D002 = {"requirement_id": "R5", "description": "Harbor Kitchens is end customer and Northwind contracting party of the yield deal",
          "alternatives": [[("E006", "end_customer_of", "D002", None, None), ("E005", "contracting_party_of", "D002", None, None)]]}
R_RSL = {"requirement_id": "R6", "description": "Northwind resells to Harbor Kitchens",
         "alternatives": [[("E005", "reseller_for", "E006", None, None)]]}

_OPPS = [f"crm:opp_h0{i}" for i in range(1, 9)]
EV_FIN = _OPPS + ["finance:own_h1", "finance:rsl_h1", "finance:bk_h02", "finance:bk_h03", "finance:bk_h04",
                  "finance:bk_h05"]
EV_SLACK = _OPPS + ["finance:own_h1", "slack:msg_h1", "slack:msg_h2", "slack:msg_h3", "finance:bk_h05"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Harbor group END-CUSTOMER open pipeline: every open opportunity deployed at a Harbor group "
                   "company, whoever the contracting party is. " + _COMMON,
         rule_spec={**_BASE, "predicate": _SCOPE},
         hand_expected=["D001", "D002", "D004", "D008"], hand_total_usd_cents=20500000,
         required_relationship_groups=[R_HFR, R_HK, R_HTC, R_D003, R_D002],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK],
         rationale="Retail (direct and via Harbor Trading), Harbor Kitchens via Northwind, and the group finance deal. "
                   "The Harbor Trading resale to Seaside deploys outside the group; Northwind's internal deal and "
                   "Harborview are excluded; the Kitchens food-safety deal is closed-lost."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Harbor group DIRECT-SALES open pipeline: open opportunities deployed at a Harbor group "
                   "company whose contracting party is also a Harbor group company. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D001", "D004", "D008"], hand_total_usd_cents=16000000,
         required_relationship_groups=[R_HFR, R_HTC, R_D002],
         sufficient_evidence_sets=[EV_FIN],
         rationale="The Harbor Trading pricing-engine deal stays in: Harbor Trading is group-owned, so it is direct even "
                   "though Harbor Trading is a distributor. Northwind's Kitchens deal exits."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Harbor group INDIRECT-SALES open pipeline: open opportunities deployed at a Harbor group "
                   "company whose contracting party is an outside distributor authorised to resell to that end customer. "
                   + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D002"], hand_total_usd_cents=4500000,
         required_relationship_groups=[R_HK, R_D002, R_RSL, R_HTC],
         sufficient_evidence_sets=[EV_FIN],
         rationale="Only Northwind's Kitchens deal. Harbor Trading deals are not indirect (group-owned contracting party), "
                   "and its Seaside resale is not Harbor end-customer pipeline at all."),
]
