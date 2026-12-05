"""DATA-01 pilot world 1 — Family I (commercial). PRIVATE: contains hand answers.

Helix Holdings plc owns Helix Diagnostics Inc., which owns Helix Labs GmbH (multi-hop). Helix Holdings also
owns Brightpath Shared Services Ltd., the group's shared-service centre that signs software orders for group
companies. Northbridge Systems AG is an outside distributor reselling to Helix Labs and to Corvane Logistics.
Helix Health Partners LLC is unrelated despite its name. One Helix Diagnostics deal is closed-lost.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "pilot_helix_001", "split": "pilot", "family": "commercial",
    "output_dir": "data/pilot/pilot_helix_001",
    "title": "Helix Holdings (pilot, commercial)",
    "description": "Multi-hop ownership, group shared-service contracting, outside distributor, similar-name distractor.",
}

ENTITIES = [
    ("E001", "Helix Holdings plc", "company"),
    ("E002", "Helix Diagnostics Inc.", "company"),
    ("E003", "Helix Labs GmbH", "company"),
    ("E004", "Northbridge Systems AG", "company"),
    ("E005", "Helix Health Partners LLC", "company"),
    ("E006", "Corvane Logistics SE", "company"),
    ("E007", "Brightpath Shared Services Ltd.", "company"),
]

RECORDS = [
    dict(id="D001", record_type="opportunity", end_customer_id="E002", contracting_party_id="E002",
         value_usd_cents=15000000, status="open", created_date="2026-06-10"),
    dict(id="D002", record_type="opportunity", end_customer_id="E003", contracting_party_id="E004",
         value_usd_cents=9000000, status="open", created_date="2026-07-22"),
    dict(id="D003", record_type="opportunity", end_customer_id="E003", contracting_party_id="E007",
         value_usd_cents=4000000, status="open", created_date="2026-08-05"),
    dict(id="D004", record_type="opportunity", end_customer_id="E005", contracting_party_id="E005",
         value_usd_cents=11000000, status="open", created_date="2026-07-01"),
    dict(id="D005", record_type="opportunity", end_customer_id="E004", contracting_party_id="E004",
         value_usd_cents=6000000, status="open", created_date="2026-08-12"),
    dict(id="D006", record_type="opportunity", end_customer_id="E006", contracting_party_id="E004",
         value_usd_cents=7500000, status="open", created_date="2026-09-01"),
    dict(id="D007", record_type="opportunity", end_customer_id="E002", contracting_party_id="E002",
         value_usd_cents=5000000, status="closed_lost", created_date="2026-03-15"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E002", "owns", "E003", None, None),
    ("E001", "owns", "E007", None, None),
    ("E004", "reseller_for", "E003", None, None),
    ("E004", "reseller_for", "E006", None, None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    # CRM accounts (no CRM account exists for Helix Labs GmbH; Brightpath has no parent in CRM)
    V("crm:acct_hhd", "account", "Helix Holdings", "2025-09-01T10:00:00Z", "UK-listed parent company.",
      account_name="Helix Holdings", account_type="customer", parent_account=None, owner="Sofia Marchetti"),
    V("crm:acct_hdx", "account", "Helix Diagnostics", "2025-09-01T10:05:00Z", "US diagnostics business.",
      account_name="Helix Diagnostics", account_type="customer", parent_account="crm:acct_hhd", owner="Sofia Marchetti"),
    V("crm:acct_bss", "account", "Brightpath SSC", "2026-01-14T09:00:00Z", "Shared service centre, Leeds.",
      account_name="Brightpath SSC", account_type="customer", parent_account=None, owner="Tom Okafor"),
    V("crm:acct_nbs", "account", "Northbridge Systems", "2025-04-02T08:00:00Z", "DACH channel partner (distributor).",
      account_name="Northbridge Systems", account_type="partner", parent_account=None, owner="Lena Vogt"),
    V("crm:acct_hhp", "account", "Helix Health Partners", "2026-05-20T15:30:00Z", "Clinic network, Denver CO.",
      account_name="Helix Health Partners", account_type="customer", parent_account=None, owner="Ray Dominguez"),
    V("crm:acct_cvl", "account", "Corvane Logistics", "2026-06-03T11:00:00Z", "Logistics operator, Rotterdam.",
      account_name="Corvane Logistics", account_type="customer", parent_account=None, owner="Lena Vogt"),
    # CRM opportunities
    V("crm:opp_2101", "opportunity", "Helix Diagnostics - Assay QC Suite", "2026-06-10T14:00:00Z",
      "Enterprise QC analytics for US assay lines.", account="crm:acct_hdx", stage="Proposal", status="open",
      acv_usd_cents=15000000, owner="Sofia Marchetti"),
    V("crm:opp_2102", "opportunity", "Northbridge - DACH Lab Analytics", "2026-07-22T09:15:00Z",
      "Partner-registered deal. End user per partner registration: HLG.", account="crm:acct_nbs",
      stage="Negotiation", status="open", acv_usd_cents=9000000, owner="Lena Vogt"),
    V("crm:opp_2103", "opportunity", "Brightpath - Lab Automation Seats", "2026-08-05T13:40:00Z",
      "Seats for lab automation module. Ordered centrally by Brightpath.", account="crm:acct_bss",
      stage="Proposal", status="open", acv_usd_cents=4000000, owner="Tom Okafor"),
    V("crm:opp_2104", "opportunity", "Helix Health Partners - Clinic Scheduling", "2026-07-01T16:20:00Z",
      "Scheduling analytics for 14 clinics.", account="crm:acct_hhp", stage="Discovery", status="open",
      acv_usd_cents=11000000, owner="Ray Dominguez"),
    V("crm:opp_2105", "opportunity", "Northbridge - Internal Service Desk", "2026-08-12T10:10:00Z",
      "Northbridge's own service desk team.", account="crm:acct_nbs", stage="Discovery", status="open",
      acv_usd_cents=6000000, owner="Lena Vogt"),
    V("crm:opp_2106", "opportunity", "Northbridge - Warehouse Analytics (CVL)", "2026-09-01T08:45:00Z",
      "Partner-registered deal. End user per partner registration: CVL.", account="crm:acct_nbs",
      stage="Proposal", status="open", acv_usd_cents=7500000, owner="Lena Vogt"),
    V("crm:opp_2107", "opportunity", "Helix Diagnostics - Field Service Add-on", "2026-03-15T12:00:00Z",
      "Lost to competitor on price.", account="crm:acct_hdx", stage="Closed Lost", status="closed_lost",
      acv_usd_cents=5000000, owner="Sofia Marchetti"),
    # Slack
    V("slack:msg_301", "message", "#dach-partners", "2026-07-23T07:55:00Z",
      "Northbridge registered the DACH lab analytics deal (crm:opp_2102). HLG = Helix Labs GmbH, the "
      "Heidelberg lab. Northbridge is their authorised reseller, so the order comes through Northbridge.",
      channel="#dach-partners", author="Lena Vogt", references=["crm:opp_2102"]),
    V("slack:msg_302", "message", "#uk-accounts", "2026-08-06T09:12:00Z",
      "Context on crm:opp_2103: Brightpath is Helix's in-house shared service centre, they sign software orders "
      "on behalf of group companies. These lab automation seats are for the Heidelberg lab.",
      channel="#uk-accounts", author="Tom Okafor", references=["crm:opp_2103"]),
    V("slack:msg_303", "message", "#us-healthcare", "2026-07-02T18:01:00Z",
      "Helix Health Partners pinged again about scheduling. For the record: they are a Denver clinic network "
      "with no relation to Helix Holdings or Helix Diagnostics. Same word in the name, different company.",
      channel="#us-healthcare", author="Ray Dominguez", references=["crm:acct_hhp"]),
    V("slack:msg_304", "message", "#dach-partners", "2026-09-02T10:30:00Z",
      "CVL on crm:opp_2106 is Corvane Logistics in Rotterdam. Another Northbridge resale, nothing to do with Helix.",
      channel="#dach-partners", author="Lena Vogt", references=["crm:opp_2106"]),
    V("slack:msg_305", "message", "#dach-partners", "2026-08-12T11:00:00Z",
      "crm:opp_2105 is Northbridge buying service desk seats for their own staff, not a resale.",
      channel="#dach-partners", author="Lena Vogt", references=["crm:opp_2105"]),
    V("slack:msg_306", "message", "#us-healthcare", "2026-03-16T15:00:00Z",
      "Bad news, we lost the Helix Diagnostics field service add-on (crm:opp_2107). Marking closed lost.",
      channel="#us-healthcare", author="Sofia Marchetti", references=["crm:opp_2107"]),
    # Finance legal entities
    V("finance:le_01", "legal_entity", "Helix Holdings plc", "2025-09-02T09:00:00Z",
      legal_name="Helix Holdings plc", country="GB", crm_account="crm:acct_hhd"),
    V("finance:le_02", "legal_entity", "Helix Diagnostics Inc.", "2025-09-02T09:00:00Z",
      legal_name="Helix Diagnostics Inc.", country="US", crm_account="crm:acct_hdx"),
    V("finance:le_03", "legal_entity", "Helix Labs GmbH", "2026-07-24T09:00:00Z",
      legal_name="Helix Labs GmbH", country="DE", crm_account=None),
    V("finance:le_04", "legal_entity", "Northbridge Systems AG", "2025-04-03T09:00:00Z",
      legal_name="Northbridge Systems AG", country="CH", crm_account="crm:acct_nbs"),
    V("finance:le_05", "legal_entity", "Helix Health Partners LLC", "2026-05-21T09:00:00Z",
      legal_name="Helix Health Partners LLC", country="US", crm_account="crm:acct_hhp"),
    V("finance:le_06", "legal_entity", "Corvane Logistics SE", "2026-06-04T09:00:00Z",
      legal_name="Corvane Logistics SE", country="NL", crm_account="crm:acct_cvl"),
    V("finance:le_07", "legal_entity", "Brightpath Shared Services Ltd.", "2026-01-15T09:00:00Z",
      legal_name="Brightpath Shared Services Ltd.", country="GB", crm_account="crm:acct_bss"),
    # Ownership and reseller records
    V("finance:own_01", "ownership_register", "Helix Holdings plc - group register", "2026-01-15T10:00:00Z",
      "Direct subsidiaries of Helix Holdings plc (100%): Helix Diagnostics Inc. (finance:le_02) and Brightpath "
      "Shared Services Ltd. (finance:le_07). No other direct holdings.",
      parent="finance:le_01", subsidiaries=["finance:le_02", "finance:le_07"],
      references=["finance:le_01", "finance:le_02", "finance:le_07"]),
    V("finance:own_02", "ownership_register", "Helix Diagnostics Inc. - subsidiaries", "2026-01-15T10:05:00Z",
      "Helix Diagnostics Inc. (finance:le_02) holds 100% of Helix Labs GmbH (finance:le_03), Heidelberg.",
      parent="finance:le_02", subsidiaries=["finance:le_03"], references=["finance:le_02", "finance:le_03"]),
    V("finance:rsl_01", "reseller_agreement", "Northbridge Systems AG - authorised reseller", "2025-04-03T10:00:00Z",
      "Northbridge Systems AG (finance:le_04) is authorised to resell to registered end customers: Helix Labs GmbH "
      "(finance:le_03) and Corvane Logistics SE (finance:le_06).",
      reseller="finance:le_04", registered_end_customers=["finance:le_03", "finance:le_06"],
      references=["finance:le_04", "finance:le_03", "finance:le_06"]),
    # Finance draft quotes (aliases of the same pipeline opportunities, not new deals)
    V("finance:qte_11", "quote_draft", "Q-11 Assay QC Suite", "2026-06-12T09:00:00Z",
      "Draft quote for pipeline opportunity crm:opp_2101.", pipeline_ref="crm:opp_2101",
      bill_to="finance:le_02", deployment_entity="finance:le_02", acv_usd_cents=15000000, references=["crm:opp_2101"]),
    V("finance:qte_12", "quote_draft", "Q-12 DACH Lab Analytics", "2026-07-24T09:30:00Z",
      "Draft quote for pipeline opportunity crm:opp_2102. Billed to the reseller.", pipeline_ref="crm:opp_2102",
      bill_to="finance:le_04", deployment_entity="finance:le_03", acv_usd_cents=9000000, references=["crm:opp_2102"]),
    V("finance:qte_13", "quote_draft", "Q-13 Lab Automation Seats", "2026-08-06T09:30:00Z",
      "Draft quote for pipeline opportunity crm:opp_2103.", pipeline_ref="crm:opp_2103",
      bill_to="finance:le_07", deployment_entity="finance:le_03", acv_usd_cents=4000000, references=["crm:opp_2103"]),
    V("finance:qte_14", "quote_draft", "Q-14 Clinic Scheduling", "2026-07-03T09:30:00Z",
      "Draft quote for pipeline opportunity crm:opp_2104.", pipeline_ref="crm:opp_2104",
      bill_to="finance:le_05", deployment_entity="finance:le_05", acv_usd_cents=11000000, references=["crm:opp_2104"]),
    V("finance:qte_15", "quote_draft", "Q-15 Internal Service Desk", "2026-08-13T09:30:00Z",
      "Draft quote for pipeline opportunity crm:opp_2105.", pipeline_ref="crm:opp_2105",
      bill_to="finance:le_04", deployment_entity="finance:le_04", acv_usd_cents=6000000, references=["crm:opp_2105"]),
    V("finance:qte_16", "quote_draft", "Q-16 Warehouse Analytics", "2026-09-02T09:30:00Z",
      "Draft quote for pipeline opportunity crm:opp_2106. Billed to the reseller.", pipeline_ref="crm:opp_2106",
      bill_to="finance:le_04", deployment_entity="finance:le_06", acv_usd_cents=7500000, references=["crm:opp_2106"]),
]

ID_MAP = {
    "crm:acct_hhd": "E001", "crm:acct_hdx": "E002", "crm:acct_nbs": "E004", "crm:acct_hhp": "E005",
    "crm:acct_cvl": "E006", "crm:acct_bss": "E007",
    "finance:le_01": "E001", "finance:le_02": "E002", "finance:le_03": "E003", "finance:le_04": "E004",
    "finance:le_05": "E005", "finance:le_06": "E006", "finance:le_07": "E007",
    "crm:opp_2101": "D001", "crm:opp_2102": "D002", "crm:opp_2103": "D003", "crm:opp_2104": "D004",
    "crm:opp_2105": "D005", "crm:opp_2106": "D006", "crm:opp_2107": "D007",
    "finance:qte_11": "D001", "finance:qte_12": "D002", "finance:qte_13": "D003", "finance:qte_14": "D004",
    "finance:qte_15": "D005", "finance:qte_16": "D006",
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. "
           "Metric: annual contract value (ACV) of open pipeline in USD cents (pipeline value, not recognized "
           "revenue). Count each underlying opportunity once even if several systems reference it. 'Helix "
           "Holdings group' means Helix Holdings plc and every company it owns directly or indirectly on the "
           "reporting date. The end customer is the company that deploys the product; the contracting party is "
           "the company that signs and is billed.")
_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}

R_DX = {"requirement_id": "R1", "description": "Helix Holdings owns Helix Diagnostics",
        "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_LABS = {"requirement_id": "R2", "description": "Helix Labs is in the group (via Helix Diagnostics)",
          "alternatives": [[("E002", "owns", "E003", None, None)], [("E001", "owns", "E003", None, None)]]}
R_D002_EC = {"requirement_id": "R3", "description": "Helix Labs is end customer of the Northbridge DACH deal",
             "alternatives": [[("E003", "end_customer_of", "D002", None, None)]]}
R_D003_EC = {"requirement_id": "R4", "description": "Helix Labs is end customer of the Brightpath seats deal",
             "alternatives": [[("E003", "end_customer_of", "D003", None, None)]]}
R_BSS = {"requirement_id": "R5", "description": "Brightpath (group company) is contracting party of the seats deal",
         "alternatives": [[("E001", "owns", "E007", None, None), ("E007", "contracting_party_of", "D003", None, None)]]}
R_D002_CP = {"requirement_id": "R6", "description": "Northbridge (outside the group) is contracting party of the DACH deal",
             "alternatives": [[("E004", "contracting_party_of", "D002", None, None)]]}
R_RSL = {"requirement_id": "R7", "description": "Northbridge resells to Helix Labs",
         "alternatives": [[("E004", "reseller_for", "E003", None, None)]]}

_OPPS = [f"crm:opp_210{i}" for i in range(1, 8)]
EV_FIN = _OPPS + ["finance:own_01", "finance:own_02", "finance:qte_12", "finance:qte_13", "finance:qte_15", "finance:qte_16"]
EV_SLACK = _OPPS + ["finance:own_01", "finance:own_02", "slack:msg_301", "slack:msg_302", "slack:msg_304", "slack:msg_305"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Helix Holdings group end-customer open pipeline: include every open opportunity whose "
                   "end customer is a Helix Holdings group company, regardless of who the contracting party is "
                   "(direct, group shared-service centre, or outside distributor). Exclude opportunities whose end "
                   "customer is outside the group. " + _COMMON,
         rule_spec={**_BASE, "predicate": _SCOPE},
         hand_expected=["D001", "D002", "D003"], hand_total_usd_cents=28000000,
         required_relationship_groups=[R_DX, R_LABS, R_D002_EC, R_D003_EC],
         optional_relationships=[("E004", "reseller_for", "E003", None, None)],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK],
         rationale="D001 Helix Diagnostics; D002 and D003 deploy at Helix Labs GmbH (owned via Helix Diagnostics). "
                   "D004 Helix Health Partners is unrelated; D005/D006 are Northbridge's own and Corvane's deals; "
                   "D007 is closed-lost."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Helix Holdings group direct-sales open pipeline: include open opportunities whose end "
                   "customer is a Helix Holdings group company AND whose contracting party is also a Helix Holdings "
                   "group company (the same company or another group company, such as a group shared-service "
                   "centre). Exclude deals contracted through any outside distributor or reseller. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D001", "D003"], hand_total_usd_cents=19000000,
         required_relationship_groups=[R_DX, R_LABS, R_D003_EC, R_BSS, R_D002_CP],
         sufficient_evidence_sets=[EV_FIN],
         rationale="D003 stays in: Brightpath is a wholly owned group company (finance:own_01) even though CRM shows no "
                   "parent. D002 exits: contracted through outside distributor Northbridge."),
    dict(suffix="t03", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Helix Holdings group indirect-sales open pipeline: include only open opportunities "
                   "whose end customer is a Helix Holdings group company, whose contracting party is an outside "
                   "distributor or reseller (not a group company), and where that distributor is an authorised "
                   "reseller to that end customer. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D002"], hand_total_usd_cents=9000000,
         required_relationship_groups=[R_LABS, R_D002_EC, R_D002_CP, R_RSL],
         optional_relationships=[("E004", "reseller_for", "E006", None, None)],
         sufficient_evidence_sets=[EV_FIN + ["finance:rsl_01"], EV_SLACK],
         rationale="Only D002 is a Helix end-customer deal contracted via Northbridge, an authorised reseller to Helix "
                   "Labs. D003 exits (Brightpath is a group company, so direct). D006 is a Northbridge resale to Corvane."),
]
