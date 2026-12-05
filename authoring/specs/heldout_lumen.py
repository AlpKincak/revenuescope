"""DATA-03 held-out world — Family III (contracts). PRIVATE: contains hand answers.

Lumen Retail Co. (owns Lumen Online LLC). Agreement MSA-L1 (stores): base order form, a replacement amendment
effective EXACTLY on the reporting date (inclusive), an incremental add-on, and an unsigned draft amendment.
Agreement MSA-L2 (online): an order form that expires EXACTLY on the reporting date (exclusive end) and its
successor order form starting that day; the renewal that produced it is closed-won. Lumina Retail Group is an
unrelated similarly named customer with its own contract and open renewal.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_lumen_001", "split": "heldout", "family": "contracts",
    "output_dir": "data/heldout/heldout_lumen_001",
    "title": "Lumen Retail (held-out, contracts)",
    "description": "Replacement amendment effective on the reporting date, expiring/successor order forms, draft "
                   "amendment, closed-won renewal, similar-name distractor.",
}

ENTITIES = [
    ("E001", "Lumen Retail Co.", "company"),
    ("E002", "Lumen Online LLC", "company"),
    ("E003", "MSA-L1 Stores (Lumen Retail Co.)", "agreement"),
    ("E004", "MSA-L2 Online (Lumen Online LLC)", "agreement"),
    ("E005", "Lumina Retail Group Inc.", "company"),
    ("E006", "MSA-LR7 (Lumina Retail Group Inc.)", "agreement"),
]

_S = dict(end_customer_id="E001", contracting_party_id="E001", agreement_id="E003")
_O = dict(end_customer_id="E002", contracting_party_id="E002", agreement_id="E004")
_X = dict(end_customer_id="E005", contracting_party_id="E005", agreement_id="E006")
RECORDS = [
    dict(id="D001", record_type="contract_version", **_S, value_usd_cents=30000000, status="signed",
         created_date="2025-09-15", valid_from="2025-10-01", valid_to="2027-10-01"),
    dict(id="D002", record_type="amendment", **_S, value_usd_cents=34000000, status="signed",
         created_date="2026-09-20", valid_from="2026-10-01", valid_to="2027-10-01"),
    dict(id="D003", record_type="amendment", **_S, value_usd_cents=4000000, status="signed",
         created_date="2026-04-01", valid_from="2026-04-15", valid_to="2027-10-01"),
    dict(id="D004", record_type="amendment", **_S, value_usd_cents=6000000, status="draft",
         created_date="2026-09-28", valid_from="2026-11-01", valid_to="2027-10-01"),
    dict(id="D005", record_type="contract_version", **_O, value_usd_cents=12000000, status="signed",
         created_date="2024-09-20", valid_from="2024-10-01", valid_to="2026-10-01"),
    dict(id="D006", record_type="contract_version", **_O, value_usd_cents=13500000, status="signed",
         created_date="2026-09-12", valid_from="2026-10-01", valid_to="2027-10-01"),
    dict(id="D007", record_type="renewal", **_S, value_usd_cents=36000000, status="open",
         created_date="2026-09-01", valid_from="2027-10-01", valid_to="2028-10-01"),
    dict(id="D008", record_type="renewal", **_O, value_usd_cents=13500000, status="closed_won",
         created_date="2026-06-01", valid_from="2026-10-01", valid_to="2027-10-01"),
    dict(id="D009", record_type="renewal", **_X, value_usd_cents=15000000, status="open",
         created_date="2026-08-01", valid_from="2027-03-01", valid_to="2028-03-01"),
    dict(id="D010", record_type="contract_version", **_X, value_usd_cents=14000000, status="signed",
         created_date="2025-02-10", valid_from="2025-03-01", valid_to="2027-03-01"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("D002", "supersedes", "D001", "2026-10-01", None),
]

ALLOWED_RECORD_TYPES = ["contract_version", "amendment", "renewal"]

VISIBLE = [
    V("crm:acct_lrc", "account", "Lumen Retail", "2025-08-01T09:00:00Z", "Department-store chain, Minneapolis.",
      account_name="Lumen Retail", parent_account=None, owner="Grace Kim"),
    V("crm:acct_lol", "account", "Lumen Online", "2024-09-01T09:00:00Z", "E-commerce business.",
      account_name="Lumen Online", parent_account=None, owner="Owen Patel"),
    V("crm:acct_lrg", "account", "Lumina Retail Group", "2025-01-20T09:00:00Z", "Specialty retailer, Phoenix AZ.",
      account_name="Lumina Retail Group", parent_account=None, owner="Grace Kim"),
    V("crm:opp_l101", "renewal_opportunity", "Lumen Stores - FY28 Renewal", "2026-09-01T10:00:00Z",
      "Renewal of the stores subscription from 2027-10-01.", account="crm:acct_lrc", status="open",
      acv_usd_cents=36000000, agreement_ref="finance:agr_l1", term_start="2027-10-01"),
    V("crm:opp_l102", "renewal_opportunity", "Lumen Online - Renewal Oct 2026", "2026-06-01T10:00:00Z",
      "Won. New order form signed (finance:of_l2_v2).", account="crm:acct_lol", status="closed_won",
      acv_usd_cents=13500000, agreement_ref="finance:agr_l2", term_start="2026-10-01",
      references=["finance:of_l2_v2"]),
    V("crm:opp_l103", "renewal_opportunity", "Lumina - Renewal Mar 2027", "2026-08-01T10:00:00Z",
      account="crm:acct_lrg", status="open", acv_usd_cents=15000000, agreement_ref="finance:agr_lr7",
      term_start="2027-03-01"),
    V("slack:msg_l1", "message", "#retail-deals", "2026-09-21T15:00:00Z",
      "Lumen signed Amendment 2 on the stores MSA. It restates the whole stores order form at the new price, "
      "effective October 1.", channel="#retail-deals", author="Grace Kim", references=["finance:am_l1_2"]),
    V("slack:msg_l2", "message", "#retail-deals", "2026-09-29T11:00:00Z",
      "Amendment 3 (extra regions) is still a draft. Legal hasn't sent it for signature.",
      channel="#retail-deals", author="Grace Kim", references=["finance:am_l1_3"]),
    V("slack:msg_l3", "message", "#retail-deals", "2026-09-13T09:30:00Z",
      "Lumen Online renewal is done, new order form starts Oct 1 when the old one ends. Lumen Online is "
      "Lumen Retail's e-commerce subsidiary.", channel="#retail-deals", author="Owen Patel",
      references=["finance:of_l2_v2", "finance:of_l2_v1"]),
    V("slack:msg_l4", "message", "#retail-deals", "2026-08-02T14:00:00Z",
      "Reminder: Lumina Retail Group is a different company from Lumen Retail. No corporate link.",
      channel="#retail-deals", author="Grace Kim", references=["crm:acct_lrg"]),
    V("finance:cust_lrc", "legal_entity", "Lumen Retail Co.", "2025-08-02T09:00:00Z",
      legal_name="Lumen Retail Co.", crm_account="crm:acct_lrc"),
    V("finance:cust_lol", "legal_entity", "Lumen Online LLC", "2024-09-02T09:00:00Z",
      legal_name="Lumen Online LLC", crm_account="crm:acct_lol"),
    V("finance:cust_lrg", "legal_entity", "Lumina Retail Group Inc.", "2025-01-21T09:00:00Z",
      legal_name="Lumina Retail Group Inc.", crm_account="crm:acct_lrg"),
    V("finance:own_lrc", "ownership_register", "Lumen Retail Co. - subsidiaries", "2025-08-02T10:00:00Z",
      "Lumen Online LLC (finance:cust_lol) is a wholly owned subsidiary of Lumen Retail Co. (finance:cust_lrc).",
      parent="finance:cust_lrc", subsidiaries=["finance:cust_lol"], references=["finance:cust_lrc", "finance:cust_lol"]),
    V("finance:agr_l1", "agreement", "MSA-L1 Stores", "2025-09-15T12:00:00Z",
      "Master subscription agreement for Lumen Retail stores.", customer="finance:cust_lrc"),
    V("finance:agr_l2", "agreement", "MSA-L2 Online", "2024-09-20T12:00:00Z",
      "Master subscription agreement for Lumen Online.", customer="finance:cust_lol"),
    V("finance:agr_lr7", "agreement", "MSA-LR7", "2025-02-10T12:00:00Z",
      "Master subscription agreement for Lumina Retail Group.", customer="finance:cust_lrg"),
    V("finance:of_l1_v1", "order_form", "MSA-L1 Stores Order Form", "2025-09-15T12:30:00Z", "Signed.",
      agreement="finance:agr_l1", customer="finance:cust_lrc", status="signed", annual_value_usd_cents=30000000,
      effective_from="2025-10-01", effective_to="2027-10-01"),
    V("finance:am_l1_1", "amendment", "MSA-L1 Amendment 1 - Loss Prevention Module", "2026-04-01T12:00:00Z",
      "Incremental add-on to the stores order form; all other terms unchanged. Signed.",
      agreement="finance:agr_l1", customer="finance:cust_lrc", status="signed", amendment_kind="incremental",
      replaces=None, annual_value_usd_cents=4000000, effective_from="2026-04-15", effective_to="2027-10-01"),
    V("finance:am_l1_2", "amendment", "MSA-L1 Amendment 2 - Restated Stores Order Form", "2026-09-20T12:00:00Z",
      "Replaces the stores order form (finance:of_l1_v1) in its entirety from the effective date. Does not "
      "affect Amendment 1. Signed.", agreement="finance:agr_l1", customer="finance:cust_lrc", status="signed",
      amendment_kind="replacement", replaces="finance:of_l1_v1", annual_value_usd_cents=34000000,
      effective_from="2026-10-01", effective_to="2027-10-01"),
    V("finance:am_l1_3", "amendment", "MSA-L1 Amendment 3 - Additional Regions (DRAFT)", "2026-09-28T12:00:00Z",
      "Draft, not signed.", agreement="finance:agr_l1", customer="finance:cust_lrc", status="draft",
      amendment_kind="incremental", replaces=None, annual_value_usd_cents=6000000, effective_from="2026-11-01",
      effective_to="2027-10-01"),
    V("finance:of_l2_v1", "order_form", "MSA-L2 Online Order Form 2024-26", "2024-09-20T12:30:00Z", "Signed.",
      agreement="finance:agr_l2", customer="finance:cust_lol", status="signed", annual_value_usd_cents=12000000,
      effective_from="2024-10-01", effective_to="2026-10-01"),
    V("finance:of_l2_v2", "order_form", "MSA-L2 Online Order Form 2026-27", "2026-09-12T12:30:00Z",
      "Signed renewal order form.", agreement="finance:agr_l2", customer="finance:cust_lol", status="signed",
      annual_value_usd_cents=13500000, effective_from="2026-10-01", effective_to="2027-10-01",
      references=["crm:opp_l102"]),
    V("finance:of_lr7_v1", "order_form", "MSA-LR7 Order Form", "2025-02-10T12:30:00Z", "Signed.",
      agreement="finance:agr_lr7", customer="finance:cust_lrg", status="signed", annual_value_usd_cents=14000000,
      effective_from="2025-03-01", effective_to="2027-03-01"),
]

ID_MAP = {
    "crm:acct_lrc": "E001", "crm:acct_lol": "E002", "crm:acct_lrg": "E005",
    "finance:cust_lrc": "E001", "finance:cust_lol": "E002", "finance:cust_lrg": "E005",
    "finance:agr_l1": "E003", "finance:agr_l2": "E004", "finance:agr_lr7": "E006",
    "finance:of_l1_v1": "D001", "finance:am_l1_2": "D002", "finance:am_l1_1": "D003", "finance:am_l1_3": "D004",
    "finance:of_l2_v1": "D005", "finance:of_l2_v2": "D006", "crm:opp_l101": "D007", "crm:opp_l102": "D008",
    "crm:opp_l103": "D009", "finance:of_lr7_v1": "D010",
}

_REPORTING = "2026-10-01"
_GROUP = ("'Lumen group' means Lumen Retail Co. and every company it owns on the reporting date. Count each "
          "underlying record once. Amounts in USD cents.")
_COMMITTED = ("Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting "
              "date 2026-10-01. A document is in effect when effective_from is on or before the reporting date and "
              "effective_to is after it (effective_to is exclusive). A replacement amendment replaces the document "
              "it names from and including its own effective date; an incremental amendment adds to it. Drafts and "
              "renewal opportunities are not committed ACV. ")
_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_COMMITTED_RULE = {"record_types": ["contract_version", "amendment"], "status_in": ["signed"],
                   "predicate": {"all": [_SCOPE, {"active_on": "reporting_date"},
                                         {"not": {"superseded_on": "reporting_date"}}]}}

R_OWN = {"requirement_id": "R1", "description": "Lumen Retail owns Lumen Online",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_SUP = {"requirement_id": "R2", "description": "Amendment 2 supersedes the stores order form from 2026-10-01",
         "alternatives": [[("D002", "supersedes", "D001", "2026-10-01", None)]]}
R_ONLINE = {"requirement_id": "R3", "description": "Successor online order form belongs to Lumen Online under MSA-L2",
            "alternatives": [[("E002", "end_customer_of", "D006", None, None)], [("D006", "covered_by", "E004", None, None)]]}
R_ONLINE_COV = {"requirement_id": "R3", "description": "Successor online order form is covered by MSA-L2",
                "alternatives": [[("D006", "covered_by", "E004", None, None)]]}
R_REN = {"requirement_id": "R4", "description": "The FY28 stores renewal belongs to Lumen Retail",
         "alternatives": [[("E001", "end_customer_of", "D007", None, None)], [("D007", "covered_by", "E003", None, None)]]}

_DOCS = ["finance:of_l1_v1", "finance:am_l1_1", "finance:am_l1_2", "finance:am_l1_3", "finance:of_l2_v1",
         "finance:of_l2_v2", "finance:of_lr7_v1"]
_RENS = ["crm:opp_l101", "crm:opp_l102", "crm:opp_l103"]

TASKS = [
    dict(suffix="t01", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Lumen group's committed ACV as of 2026-10-01 across all of its agreements. "
                   + _COMMITTED + _GROUP,
         rule_spec=_COMMITTED_RULE,
         hand_expected=["D002", "D003", "D006"], hand_total_usd_cents=51500000,
         required_relationship_groups=[R_OWN, R_SUP, R_ONLINE],
         sufficient_evidence_sets=[_DOCS + _RENS + ["finance:own_lrc"], _DOCS + _RENS + ["slack:msg_l3"]],
         rationale="Amendment 2 (34.0M) takes effect on the reporting date and replaces the 30.0M stores order "
                   "form; Amendment 1 adds 4.0M; Amendment 3 is a draft. The 2024-26 online order form ends on "
                   "2026-10-01 (exclusive) and the 13.5M successor starts that day. Lumina is unrelated."),
    dict(suffix="t02", difficulty=2, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Lumen group's open renewal pipeline as of 2026-10-01: the ACV of renewal "
                   "opportunities whose status is open. Renewals already won or lost are not open pipeline, and "
                   "signed order forms and amendments are excluded. " + _GROUP,
         rule_spec={"record_types": ["renewal"], "status_in": ["open"], "predicate": _SCOPE},
         hand_expected=["D007"], hand_total_usd_cents=36000000,
         required_relationship_groups=[R_REN],
         optional_relationships=[("E001", "owns", "E002", None, None)],
         sufficient_evidence_sets=[_RENS + ["finance:own_lrc"]],
         rationale="Only the FY28 stores renewal is open. The online renewal is closed-won; Lumina's renewal is "
                   "for an unrelated company."),
    dict(suffix="t03", difficulty=3, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report committed ACV as of 2026-10-01 under agreement MSA-L2 Online only (Lumen Online's master "
                   "subscription agreement); exclude documents under any other agreement. " + _COMMITTED + _GROUP,
         rule_spec={**_COMMITTED_RULE, "predicate": {"all": [_COMMITTED_RULE["predicate"], {"agreement_in": ["E004"]}]}},
         hand_expected=["D006"], hand_total_usd_cents=13500000,
         required_relationship_groups=[R_ONLINE_COV],
         sufficient_evidence_sets=[_DOCS + ["finance:agr_l2"]],
         rationale="Under MSA-L2 only the successor order form is in effect on 2026-10-01; the prior one ended that "
                   "day (exclusive). Counting both would double count the online subscription."),
]
