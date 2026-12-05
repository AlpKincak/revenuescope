"""DATA-03 held-out world — Family I (commercial), contracting-party vs end-customer attribution.
PRIVATE: contains hand answers.

Kestrel Hospitality Group owns Kestrel Hotels UK Ltd and Kestrel Procurement Services LLC. Procurement Services
buys on behalf of group hotels AND of Brightwater Inns, an independent franchisee Kestrel does NOT own. Halcyon
Distribution resells to Kestrel Hotels UK. Kestrel Air Charter is unrelated. One closed-lost distractor.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_kestrel_001", "split": "heldout", "family": "commercial",
    "output_dir": "data/heldout/heldout_kestrel_001",
    "title": "Kestrel Hospitality (held-out, commercial)",
    "description": "Contracting-party vs end-customer attribution, procurement subsidiary buying for a non-owned "
                   "franchisee, distributor, similar-name distractor.",
}

ENTITIES = [
    ("E001", "Kestrel Hospitality Group plc", "company"),
    ("E002", "Kestrel Hotels UK Ltd", "company"),
    ("E003", "Kestrel Procurement Services LLC", "company"),
    ("E004", "Brightwater Inns Ltd", "company"),
    ("E005", "Halcyon Distribution Ltd", "company"),
    ("E006", "Kestrel Air Charter Ltd", "company"),
    ("E007", "Kestrel Resorts Spain SL", "company"),
]


def _opp(i, ec, cp, cents, created, status="open"):
    return dict(id=i, record_type="opportunity", end_customer_id=ec, contracting_party_id=cp,
                value_usd_cents=cents, status=status, created_date=created)


RECORDS = [
    _opp("D001", "E002", "E002", 7000000, "2026-04-14"),   # direct, hotel signs itself
    _opp("D002", "E002", "E003", 5500000, "2026-05-20"),   # procurement buys for group hotel
    _opp("D003", "E004", "E003", 4000000, "2026-06-09"),   # procurement buys for non-owned franchisee
    _opp("D004", "E002", "E005", 6000000, "2026-07-01"),   # distributor resale to group hotel
    _opp("D005", "E006", "E006", 9000000, "2026-05-02"),   # unrelated similar name
    _opp("D006", "E004", "E004", 2500000, "2026-08-18"),   # franchisee buys directly
    _opp("D007", "E007", "E003", 3000000, "2026-09-03"),   # procurement buys for group resort (multi-hop)
    _opp("D008", "E004", "E003", 1800000, "2026-03-01", status="closed_lost"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", None, None),
    ("E002", "owns", "E007", None, None),
    ("E005", "reseller_for", "E002", None, None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_khg", "account", "Kestrel Hospitality Group", "2025-02-01T09:00:00Z", "Hotel group, London.",
      account_name="Kestrel Hospitality Group", account_type="customer", parent_account=None, owner="Amara Osei"),
    V("crm:acct_khu", "account", "Kestrel Hotels UK", "2025-02-01T09:05:00Z", "UK hotel operating company.",
      account_name="Kestrel Hotels UK", account_type="customer", parent_account="crm:acct_khg", owner="Amara Osei"),
    V("crm:acct_kps", "account", "Kestrel Procurement", "2025-06-10T09:00:00Z",
      "Central purchasing entity. Buys for group hotels and for franchise partners.",
      account_name="Kestrel Procurement", account_type="customer", parent_account=None, owner="Amara Osei"),
    V("crm:acct_bwi", "account", "Brightwater Inns", "2025-09-15T09:00:00Z", "Kestrel-branded franchise hotels, Cornwall.",
      account_name="Brightwater Inns", account_type="customer", parent_account=None, owner="Felix Grant"),
    V("crm:acct_hal", "account", "Halcyon Distribution", "2025-01-10T09:00:00Z", "Hospitality tech distributor.",
      account_name="Halcyon Distribution", account_type="partner", parent_account=None, owner="Felix Grant"),
    V("crm:acct_kac", "account", "Kestrel Air Charter", "2026-04-28T09:00:00Z", "Private aviation, Farnborough.",
      account_name="Kestrel Air Charter", account_type="customer", parent_account=None, owner="Felix Grant"),
    V("crm:acct_krs", "account", "Kestrel Resorts Spain", "2026-02-02T09:00:00Z", "Resort operator, Marbella.",
      account_name="Kestrel Resorts Spain", account_type="customer", parent_account=None, owner="Amara Osei"),
    V("crm:opp_k01", "opportunity", "Kestrel Hotels UK - Revenue Management Suite", "2026-04-14T13:00:00Z",
      "Kestrel Hotels UK will sign and be billed directly; deployment across its UK hotels.", account="crm:acct_khu", status="open", stage="Proposal", acv_usd_cents=7000000),
    V("crm:opp_k02", "opportunity", "Kestrel Procurement - Housekeeping Analytics (UK hotels)", "2026-05-20T10:30:00Z",
      "Ordered by Kestrel Procurement for the UK hotel estate.", account="crm:acct_kps", status="open",
      stage="Negotiation", acv_usd_cents=5500000),
    V("crm:opp_k03", "opportunity", "Kestrel Procurement - Guest Wi-Fi Insights (Brightwater)", "2026-06-09T15:10:00Z",
      "Ordered by Kestrel Procurement; deployment at Brightwater Inns properties.", account="crm:acct_kps",
      status="open", stage="Proposal", acv_usd_cents=4000000),
    V("crm:opp_k04", "opportunity", "Halcyon - Energy Monitoring (resale)", "2026-07-01T11:45:00Z",
      "Distributor deal, Halcyon places the order.", account="crm:acct_hal", status="open", stage="Proposal",
      acv_usd_cents=6000000),
    V("crm:opp_k05", "opportunity", "Kestrel Air Charter - Fleet Utilisation BI", "2026-05-02T09:20:00Z",
      account="crm:acct_kac", status="open", stage="Discovery", acv_usd_cents=9000000),
    V("crm:opp_k06", "opportunity", "Brightwater Inns - Booking Engine Analytics", "2026-08-18T14:00:00Z",
      "Brightwater will sign and pay for this one directly.", account="crm:acct_bwi", status="open", stage="Discovery",
      acv_usd_cents=2500000),
    V("crm:opp_k07", "opportunity", "Kestrel Procurement - Spa Scheduling (Spain)", "2026-09-03T10:00:00Z",
      "Ordered by Kestrel Procurement for the Marbella resort.", account="crm:acct_kps", status="open",
      stage="Proposal", acv_usd_cents=3000000),
    V("crm:opp_k08", "opportunity", "Kestrel Procurement - Minibar IoT (Brightwater)", "2026-03-01T10:00:00Z",
      "Lost; franchisee chose an incumbent.", account="crm:acct_kps", status="closed_lost", stage="Closed Lost",
      acv_usd_cents=1800000),
    V("slack:msg_k1", "message", "#hospitality", "2026-06-10T09:00:00Z",
      "Clarifying crm:opp_k03: Kestrel Procurement is the buyer and gets the invoice, but the Wi-Fi insights go "
      "live at Brightwater Inns. Brightwater is a franchisee: it flies the Kestrel brand but Kestrel does not "
      "own it.", channel="#hospitality", author="Amara Osei", references=["crm:opp_k03"]),
    V("slack:msg_k2", "message", "#hospitality", "2026-07-02T08:30:00Z",
      "Halcyon is the authorised reseller for Kestrel Hotels UK. crm:opp_k04 is energy monitoring for the UK hotels.",
      channel="#hospitality", author="Felix Grant", references=["crm:opp_k04"]),
    V("slack:msg_k3", "message", "#hospitality", "2026-05-03T12:00:00Z",
      "Kestrel Air Charter has nothing to do with Kestrel Hospitality, it's a private aviation firm.",
      channel="#hospitality", author="Felix Grant", references=["crm:acct_kac"]),
    V("slack:msg_k4", "message", "#hospitality", "2026-09-04T16:00:00Z",
      "Marbella spa scheduling (crm:opp_k07) is for Kestrel Resorts Spain, which sits under Kestrel Hotels UK.",
      channel="#hospitality", author="Amara Osei", references=["crm:opp_k07"]),
    V("finance:ent_k1", "legal_entity", "Kestrel Hospitality Group plc", "2025-02-02T09:00:00Z",
      legal_name="Kestrel Hospitality Group plc", crm_account="crm:acct_khg"),
    V("finance:ent_k2", "legal_entity", "Kestrel Hotels UK Ltd", "2025-02-02T09:00:00Z",
      legal_name="Kestrel Hotels UK Ltd", crm_account="crm:acct_khu"),
    V("finance:ent_k3", "legal_entity", "Kestrel Procurement Services LLC", "2025-06-11T09:00:00Z",
      legal_name="Kestrel Procurement Services LLC", crm_account="crm:acct_kps"),
    V("finance:ent_k4", "legal_entity", "Brightwater Inns Ltd", "2025-09-16T09:00:00Z",
      legal_name="Brightwater Inns Ltd", crm_account="crm:acct_bwi"),
    V("finance:ent_k5", "legal_entity", "Halcyon Distribution Ltd", "2025-01-11T09:00:00Z",
      legal_name="Halcyon Distribution Ltd", crm_account="crm:acct_hal"),
    V("finance:ent_k6", "legal_entity", "Kestrel Air Charter Ltd", "2026-04-29T09:00:00Z",
      legal_name="Kestrel Air Charter Ltd", crm_account="crm:acct_kac"),
    V("finance:ent_k7", "legal_entity", "Kestrel Resorts Spain SL", "2026-02-03T09:00:00Z",
      legal_name="Kestrel Resorts Spain SL", crm_account="crm:acct_krs"),
    V("finance:own_k1", "ownership_register", "Kestrel Hospitality Group plc - group structure", "2026-02-03T10:00:00Z",
      "Kestrel Hospitality Group plc (finance:ent_k1) owns 100% of Kestrel Hotels UK Ltd (finance:ent_k2) and 100% "
      "of Kestrel Procurement Services LLC (finance:ent_k3). Kestrel Hotels UK Ltd owns 100% of Kestrel Resorts "
      "Spain SL (finance:ent_k7). Franchisees, including Brightwater Inns Ltd (finance:ent_k4), are independently "
      "owned and are not group companies.",
      holdings=[{"parent": "finance:ent_k1", "subsidiary": "finance:ent_k2"},
                {"parent": "finance:ent_k1", "subsidiary": "finance:ent_k3"},
                {"parent": "finance:ent_k2", "subsidiary": "finance:ent_k7"}],
      references=["finance:ent_k1", "finance:ent_k2", "finance:ent_k3", "finance:ent_k7", "finance:ent_k4"]),
    V("finance:rsl_k1", "reseller_agreement", "Halcyon Distribution - authorised reseller", "2025-01-11T10:00:00Z",
      "Halcyon Distribution Ltd (finance:ent_k5) is an authorised reseller to Kestrel Hotels UK Ltd (finance:ent_k2).",
      reseller="finance:ent_k5", registered_end_customers=["finance:ent_k2"], references=["finance:ent_k5", "finance:ent_k2"]),
    V("finance:po_k02", "purchase_order_draft", "PO draft - Housekeeping Analytics", "2026-05-22T09:00:00Z",
      "Draft PO for crm:opp_k02.", pipeline_ref="crm:opp_k02", bill_to="finance:ent_k3", deploy_at="finance:ent_k2",
      acv_usd_cents=5500000, references=["crm:opp_k02"]),
    V("finance:po_k03", "purchase_order_draft", "PO draft - Guest Wi-Fi Insights", "2026-06-11T09:00:00Z",
      "Draft PO for crm:opp_k03.", pipeline_ref="crm:opp_k03", bill_to="finance:ent_k3", deploy_at="finance:ent_k4",
      acv_usd_cents=4000000, references=["crm:opp_k03"]),
    V("finance:po_k04", "purchase_order_draft", "PO draft - Energy Monitoring", "2026-07-03T09:00:00Z",
      "Draft PO for crm:opp_k04.", pipeline_ref="crm:opp_k04", bill_to="finance:ent_k5", deploy_at="finance:ent_k2",
      acv_usd_cents=6000000, references=["crm:opp_k04"]),
    V("finance:po_k07", "purchase_order_draft", "PO draft - Spa Scheduling", "2026-09-05T09:00:00Z",
      "Draft PO for crm:opp_k07.", pipeline_ref="crm:opp_k07", bill_to="finance:ent_k3", deploy_at="finance:ent_k7",
      acv_usd_cents=3000000, references=["crm:opp_k07"]),
]

ID_MAP = {
    "crm:acct_khg": "E001", "crm:acct_khu": "E002", "crm:acct_kps": "E003", "crm:acct_bwi": "E004",
    "crm:acct_hal": "E005", "crm:acct_kac": "E006", "crm:acct_krs": "E007",
    **{f"finance:ent_k{i}": f"E00{i}" for i in range(1, 8)},
    **{f"crm:opp_k0{i}": f"D00{i}" for i in range(1, 9)},
    "finance:po_k02": "D002", "finance:po_k03": "D003", "finance:po_k04": "D004", "finance:po_k07": "D007",
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: "
           "ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Kestrel group' means "
           "Kestrel Hospitality Group plc and every company it owns directly or indirectly on the reporting date; "
           "franchisees are group companies only if owned. The contracting party is the company that signs and is "
           "billed; the end customer is the company where the product is deployed.")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_CP = {"in_scope": {"anchor": "E001", "role": "contracting_party", "as_of": "reporting_date"}}
_EC = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}

R_KPS = {"requirement_id": "R1", "description": "Kestrel owns Kestrel Procurement Services",
         "alternatives": [[("E001", "owns", "E003", None, None)]]}
R_KHU = {"requirement_id": "R2", "description": "Kestrel owns Kestrel Hotels UK",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_KRS = {"requirement_id": "R3", "description": "Kestrel Resorts Spain is in the group (via Hotels UK)",
         "alternatives": [[("E002", "owns", "E007", None, None)], [("E001", "owns", "E007", None, None)]]}
R_D003 = {"requirement_id": "R4", "description": "Procurement contracts the Wi-Fi deal for franchisee Brightwater",
          "alternatives": [[("E003", "contracting_party_of", "D003", None, None), ("E004", "end_customer_of", "D003", None, None)]]}
R_D004 = {"requirement_id": "R5", "description": "Halcyon contracts the energy deal for Kestrel Hotels UK",
          "alternatives": [[("E005", "contracting_party_of", "D004", None, None), ("E002", "end_customer_of", "D004", None, None)]]}
R_D002 = {"requirement_id": "R6", "description": "Procurement contracts housekeeping analytics for Kestrel Hotels UK",
          "alternatives": [[("E003", "contracting_party_of", "D002", None, None), ("E002", "end_customer_of", "D002", None, None)]]}
R_D007 = {"requirement_id": "R7", "description": "Procurement contracts spa scheduling for Kestrel Resorts Spain",
          "alternatives": [[("E003", "contracting_party_of", "D007", None, None), ("E007", "end_customer_of", "D007", None, None)]]}

_OPPS = [f"crm:opp_k0{i}" for i in range(1, 9)]
EV_FIN = _OPPS + ["finance:own_k1", "finance:po_k02", "finance:po_k03", "finance:po_k04", "finance:po_k07"]
EV_SLACK = _OPPS + ["finance:own_k1", "slack:msg_k1", "slack:msg_k2", "slack:msg_k4"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Kestrel group CONTRACTING-PARTY open pipeline (billing exposure): every open opportunity "
                   "whose contracting party is a Kestrel group company, regardless of where it is deployed (including "
                   "purchases made on behalf of companies outside the group). " + _COMMON,
         rule_spec={**_BASE, "predicate": _CP},
         hand_expected=["D001", "D002", "D003", "D007"], hand_total_usd_cents=19500000,
         required_relationship_groups=[R_KPS, R_KHU, R_D003],
         optional_relationships=[("E002", "owns", "E007", None, None)],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK],
         rationale="Kestrel Hotels UK signs D001; Kestrel Procurement (owned) signs D002, D003 and D007. D004 is billed "
                   "to Halcyon (outside), D006 to Brightwater (not owned), D005 is unrelated, D008 closed-lost."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Kestrel group END-CUSTOMER open pipeline: every open opportunity deployed at a Kestrel group "
                   "company, whoever the contracting party is (the company itself, Kestrel Procurement, or an outside "
                   "distributor). " + _COMMON,
         rule_spec={**_BASE, "predicate": _EC},
         hand_expected=["D001", "D002", "D004", "D007"], hand_total_usd_cents=21500000,
         required_relationship_groups=[R_KHU, R_KRS, R_D002, R_D004, R_D007, R_D003],
         sufficient_evidence_sets=[EV_FIN],
         rationale="D003 exits: deployed at Brightwater, a non-owned franchisee. D004 enters: Halcyon resale deployed at "
                   "Kestrel Hotels UK. D007 deploys at Kestrel Resorts Spain (owned via Hotels UK)."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Kestrel group ON-BEHALF-OF open pipeline: open opportunities whose contracting party is a "
                   "Kestrel group company but whose end customer is NOT a Kestrel group company. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_CP, {"not": _EC}]}},
         hand_expected=["D003"], hand_total_usd_cents=4000000,
         required_relationship_groups=[R_KPS, R_D003],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK],
         rationale="Only the Brightwater Wi-Fi deal is bought by a group company (Kestrel Procurement) for a non-group "
                   "company. D007 deploys at an owned resort, so it is not on-behalf-of."),
]
