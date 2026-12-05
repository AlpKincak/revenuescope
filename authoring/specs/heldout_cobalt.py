"""DATA-03 held-out world — Family II (temporal), division target. PRIVATE: contains hand answers.

Target is a DIVISION (Cobalt Imaging Holdings), not the ultimate parent. Northside Imaging Center is transferred
inside the group from Cobalt Imaging to Cobalt Labs effective 2026-05-01. Cobalt Imaging acquires Riverbend
Radiology effective 2026-07-01. Boundary records sit exactly on both dates. Cobalt Medical Supply is unrelated.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_cobalt_001", "split": "heldout", "family": "temporal",
    "output_dir": "data/heldout/heldout_cobalt_001",
    "title": "Cobalt Health System (held-out, temporal)",
    "description": "Division-level attribution with an intra-group transfer and an acquisition, exact boundaries.",
}

ENTITIES = [
    ("E001", "Cobalt Health System", "company"),
    ("E002", "Cobalt Imaging Holdings LLC", "company"),
    ("E003", "Cobalt Labs LLC", "company"),
    ("E004", "Northside Imaging Center LLC", "company"),
    ("E005", "Riverbend Radiology PC", "company"),
    ("E006", "Bayview MRI LLC", "company"),
    ("E007", "Cobalt Medical Supply Co.", "company"),
]


def _opp(i, ec, cents, created, status="open"):
    return dict(id=i, record_type="opportunity", end_customer_id=ec, contracting_party_id=ec,
                value_usd_cents=cents, status=status, created_date=created)


RECORDS = [
    _opp("D001", "E006", 6000000, "2026-02-14"),
    _opp("D002", "E004", 4500000, "2026-03-20"),
    _opp("D003", "E004", 2500000, "2026-05-01"),
    _opp("D004", "E005", 8000000, "2026-06-30"),
    _opp("D005", "E005", 3000000, "2026-07-01"),
    _opp("D006", "E003", 5000000, "2026-04-10"),
    _opp("D007", "E007", 7000000, "2026-06-01"),
    _opp("D008", "E002", 2000000, "2026-08-20"),
    _opp("D009", "E006", 3500000, "2026-01-10", status="closed_lost"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", None, None),
    ("E002", "owns", "E006", None, None),
    ("E002", "owns", "E004", None, "2026-05-01"),
    ("E003", "owns", "E004", "2026-05-01", None),
    ("E002", "owns", "E005", "2026-07-01", None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_chs", "account", "Cobalt Health System", "2024-08-01T09:00:00Z", "Regional health system, Ohio.",
      account_name="Cobalt Health System", parent_account=None, owner="Erin Walsh"),
    V("crm:acct_cih", "account", "Cobalt Imaging", "2024-08-01T09:05:00Z", "Imaging division holding company.",
      account_name="Cobalt Imaging", parent_account="crm:acct_chs", owner="Erin Walsh"),
    V("crm:acct_clb", "account", "Cobalt Labs", "2024-08-01T09:10:00Z", "Diagnostics labs division.",
      account_name="Cobalt Labs", parent_account="crm:acct_chs", owner="Victor Han"),
    V("crm:acct_bay", "account", "Bayview MRI", "2024-08-01T09:15:00Z", "Outpatient MRI centre.",
      account_name="Bayview MRI", parent_account="crm:acct_cih", owner="Erin Walsh"),
    V("crm:acct_nic", "account", "Northside Imaging Center", "2024-08-01T09:20:00Z",
      "Hierarchy last updated 2026-05-04.", account_name="Northside Imaging Center", parent_account="crm:acct_clb",
      owner="Victor Han"),
    V("crm:acct_rbr", "account", "Riverbend Radiology", "2026-02-02T13:00:00Z",
      "Radiology practice, Dayton. Hierarchy last updated 2026-07-03.", account_name="Riverbend Radiology",
      parent_account="crm:acct_cih", owner="Erin Walsh"),
    V("crm:acct_cms", "account", "Cobalt Medical Supply", "2026-05-18T10:00:00Z", "Medical consumables distributor.",
      account_name="Cobalt Medical Supply", parent_account=None, owner="Victor Han"),
    V("crm:opp_c01", "opportunity", "Bayview MRI - Scheduling Optimizer", "2026-02-14T15:00:00Z",
      account="crm:acct_bay", status="open", stage="Proposal", acv_usd_cents=6000000, created_date="2026-02-14"),
    V("crm:opp_c02", "opportunity", "Northside - PACS Analytics", "2026-03-20T10:30:00Z",
      account="crm:acct_nic", status="open", stage="Negotiation", acv_usd_cents=4500000, created_date="2026-03-20"),
    V("crm:opp_c03", "opportunity", "Northside - Reporting Add-on", "2026-05-01T16:00:00Z",
      account="crm:acct_nic", status="open", stage="Discovery", acv_usd_cents=2500000, created_date="2026-05-01"),
    V("crm:opp_c04", "opportunity", "Riverbend - Read Queue Analytics", "2026-06-30T11:00:00Z",
      account="crm:acct_rbr", status="open", stage="Proposal", acv_usd_cents=8000000, created_date="2026-06-30"),
    V("crm:opp_c05", "opportunity", "Riverbend - Referral Insights", "2026-07-01T14:20:00Z",
      account="crm:acct_rbr", status="open", stage="Discovery", acv_usd_cents=3000000, created_date="2026-07-01"),
    V("crm:opp_c06", "opportunity", "Cobalt Labs - Specimen Tracking", "2026-04-10T09:45:00Z",
      account="crm:acct_clb", status="open", stage="Proposal", acv_usd_cents=5000000, created_date="2026-04-10"),
    V("crm:opp_c07", "opportunity", "Cobalt Medical Supply - Inventory Forecasting", "2026-06-01T12:10:00Z",
      account="crm:acct_cms", status="open", stage="Discovery", acv_usd_cents=7000000, created_date="2026-06-01"),
    V("crm:opp_c08", "opportunity", "Cobalt Imaging - Division Dashboard", "2026-08-20T10:00:00Z",
      account="crm:acct_cih", status="open", stage="Proposal", acv_usd_cents=2000000, created_date="2026-08-20"),
    V("crm:opp_c09", "opportunity", "Bayview MRI - Patient Portal", "2026-01-10T10:00:00Z",
      account="crm:acct_bay", status="closed_lost", stage="Closed Lost", acv_usd_cents=3500000,
      created_date="2026-01-10"),
    V("slack:msg_c1", "message", "#imaging-accounts", "2026-04-22T15:00:00Z",
      "Heads up: as part of the diagnostics reorg, Northside Imaging Center moves from Cobalt Imaging to Cobalt "
      "Labs effective May 1.", channel="#imaging-accounts", author="Erin Walsh", references=["crm:acct_nic"]),
    V("slack:msg_c2", "message", "#imaging-accounts", "2026-07-01T17:30:00Z",
      "Riverbend is officially ours as of today, July 1. It rolls up under Cobalt Imaging.",
      channel="#imaging-accounts", author="Erin Walsh", references=["crm:acct_rbr"]),
    V("slack:msg_c3", "message", "#labs-accounts", "2026-05-19T09:00:00Z",
      "Cobalt Medical Supply is just a consumables distributor that happens to share the name. Not a Cobalt "
      "Health entity.", channel="#labs-accounts", author="Victor Han", references=["crm:acct_cms"]),
    V("slack:msg_c4", "message", "#labs-accounts", "2026-05-01T16:30:00Z",
      "Opened the Northside reporting add-on today (crm:opp_c03), first deal since they joined Labs.",
      channel="#labs-accounts", author="Victor Han", references=["crm:opp_c03"]),
    V("finance:le_c1", "legal_entity", "Cobalt Health System", "2024-08-02T09:00:00Z",
      legal_name="Cobalt Health System", crm_account="crm:acct_chs"),
    V("finance:le_c2", "legal_entity", "Cobalt Imaging Holdings LLC", "2024-08-02T09:00:00Z",
      legal_name="Cobalt Imaging Holdings LLC", crm_account="crm:acct_cih"),
    V("finance:le_c3", "legal_entity", "Cobalt Labs LLC", "2024-08-02T09:00:00Z",
      legal_name="Cobalt Labs LLC", crm_account="crm:acct_clb"),
    V("finance:le_c4", "legal_entity", "Northside Imaging Center LLC", "2024-08-02T09:00:00Z",
      legal_name="Northside Imaging Center LLC", crm_account="crm:acct_nic"),
    V("finance:le_c5", "legal_entity", "Riverbend Radiology PC", "2026-07-02T09:00:00Z",
      legal_name="Riverbend Radiology PC", crm_account="crm:acct_rbr"),
    V("finance:le_c6", "legal_entity", "Bayview MRI LLC", "2024-08-02T09:00:00Z",
      legal_name="Bayview MRI LLC", crm_account="crm:acct_bay"),
    V("finance:le_c7", "legal_entity", "Cobalt Medical Supply Co.", "2026-05-18T11:00:00Z",
      legal_name="Cobalt Medical Supply Co.", crm_account="crm:acct_cms"),
    V("finance:reg_c2026", "ownership_register", "Cobalt Health System register at 2026-01-01", "2026-01-02T09:00:00Z",
      "Cobalt Health System (finance:le_c1) owns 100% of Cobalt Imaging Holdings LLC (finance:le_c2) and Cobalt "
      "Labs LLC (finance:le_c3). Cobalt Imaging Holdings LLC owns 100% of Bayview MRI LLC (finance:le_c6) and "
      "Northside Imaging Center LLC (finance:le_c4).",
      holdings=[{"parent": "finance:le_c1", "subsidiary": "finance:le_c2"},
                {"parent": "finance:le_c1", "subsidiary": "finance:le_c3"},
                {"parent": "finance:le_c2", "subsidiary": "finance:le_c6"},
                {"parent": "finance:le_c2", "subsidiary": "finance:le_c4"}],
      references=["finance:le_c1", "finance:le_c2", "finance:le_c3", "finance:le_c4", "finance:le_c6"]),
    V("finance:txn_c31", "corporate_transaction", "Intra-group transfer of Northside Imaging Center", "2026-05-01T18:00:00Z",
      "Cobalt Imaging Holdings LLC (finance:le_c2) transferred 100% of Northside Imaging Center LLC "
      "(finance:le_c4) to Cobalt Labs LLC (finance:le_c3). Effective date 2026-05-01: Cobalt Labs owns Northside "
      "from and including that date and Cobalt Imaging Holdings no longer does.",
      transaction_type="intra_group_transfer", transferor="finance:le_c2", transferee="finance:le_c3",
      target="finance:le_c4", effective_date="2026-05-01",
      references=["finance:le_c2", "finance:le_c3", "finance:le_c4"]),
    V("finance:txn_c32", "corporate_transaction", "Acquisition of Riverbend Radiology PC", "2026-07-02T10:00:00Z",
      "Cobalt Imaging Holdings LLC (finance:le_c2) acquired 100% of Riverbend Radiology PC (finance:le_c5). "
      "Completion date 2026-07-01; owned from and including the completion date.",
      transaction_type="acquisition", acquirer="finance:le_c2", target="finance:le_c5", effective_date="2026-07-01",
      references=["finance:le_c2", "finance:le_c5"]),
]

ID_MAP = {
    "crm:acct_chs": "E001", "crm:acct_cih": "E002", "crm:acct_clb": "E003", "crm:acct_nic": "E004",
    "crm:acct_rbr": "E005", "crm:acct_bay": "E006", "crm:acct_cms": "E007",
    "finance:le_c1": "E001", "finance:le_c2": "E002", "finance:le_c3": "E003", "finance:le_c4": "E004",
    "finance:le_c5": "E005", "finance:le_c6": "E006", "finance:le_c7": "E007",
    **{f"crm:opp_c0{i}": f"D00{i}" for i in range(1, 10)},
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: "
           "ACV of open pipeline in USD cents. 'Cobalt Imaging division' means Cobalt Imaging Holdings LLC itself "
           "plus every company it owns directly or indirectly on the relevant date; companies owned by other parts "
           "of Cobalt Health System are NOT in the division. Ownership changes take effect on the effective/"
           "completion date in the transaction record: the new owner owns the company from and including that "
           "date, and the previous owner no longer does from that date. Attribute by the opportunity's account.")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_CUR = {"in_scope": {"anchor": "E002", "role": "end_customer", "as_of": "reporting_date"}}
_AT = {"in_scope": {"anchor": "E002", "role": "end_customer", "as_of": "created_date"}}

R_BAY = {"requirement_id": "R1", "description": "Cobalt Imaging owns Bayview MRI",
         "alternatives": [[("E002", "owns", "E006", None, None)]]}
R_RBR_CUR = {"requirement_id": "R2", "description": "Cobalt Imaging owns Riverbend on the reporting date",
             "alternatives": [[("E002", "owns", "E005", None, None)]]}
R_RBR = {"requirement_id": "R2", "description": "Cobalt Imaging owns Riverbend from 2026-07-01 (inclusive)",
         "alternatives": [[("E002", "owns", "E005", "2026-07-01", None)]]}
R_NIC = {"requirement_id": "R3", "description": "Cobalt Imaging owned Northside until 2026-05-01 (exclusive)",
         "alternatives": [[("E002", "owns", "E004", None, "2026-05-01")]]}
R_NIC_LABS = {"requirement_id": "R4", "description": "Cobalt Labs owns Northside from 2026-05-01",
              "alternatives": [[("E003", "owns", "E004", "2026-05-01", None)]]}

_OPPS = [f"crm:opp_c0{i}" for i in range(1, 10)]
EV = _OPPS + ["finance:reg_c2026", "finance:txn_c31", "finance:txn_c32"]
EV_CUR_CRM = _OPPS + ["crm:acct_bay", "crm:acct_nic", "crm:acct_rbr", "crm:acct_clb", "crm:acct_cih"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Cobalt Imaging division's open pipeline under CURRENT ownership: include an open "
                   "opportunity if its account is in the Cobalt Imaging division on the reporting date "
                   "(2026-10-01). " + _COMMON,
         rule_spec={**_BASE, "predicate": _CUR},
         hand_expected=["D001", "D004", "D005", "D008"], hand_total_usd_cents=19000000,
         required_relationship_groups=[R_BAY, R_RBR_CUR],
         optional_relationships=[("E003", "owns", "E004", "2026-05-01", None)],
         sufficient_evidence_sets=[EV, EV_CUR_CRM],
         rationale="On 2026-10-01 the division is Cobalt Imaging, Bayview and Riverbend. Northside now belongs to "
                   "Cobalt Labs (out); Cobalt Labs and Cobalt Medical Supply are out; the Bayview portal is closed-lost."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="at_creation",
         objective="Report the Cobalt Imaging division's open pipeline under OWNERSHIP AT CREATION: include an open "
                   "opportunity if its account was in the Cobalt Imaging division on the opportunity's creation date. "
                   + _COMMON,
         rule_spec={**_BASE, "predicate": _AT},
         hand_expected=["D001", "D002", "D005", "D008"], hand_total_usd_cents=15500000,
         required_relationship_groups=[R_BAY, R_RBR, R_NIC],
         optional_relationships=[("E003", "owns", "E004", "2026-05-01", None)],
         sufficient_evidence_sets=[EV],
         rationale="D002 (Northside, 2026-03-20) was created while Imaging owned Northside: in. D003 created on the "
                   "2026-05-01 transfer date: out. D004 (Riverbend, 2026-06-30) predates the 2026-07-01 acquisition: "
                   "out. D005 created on the completion date: in."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Cobalt Imaging division's TRANSFERRED-OUT open pipeline: open opportunities whose "
                   "account was in the Cobalt Imaging division on the opportunity's creation date but is NOT in the "
                   "division on the reporting date (2026-10-01). " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_AT, {"not": _CUR}]}},
         hand_expected=["D002"], hand_total_usd_cents=4500000,
         required_relationship_groups=[R_NIC, R_NIC_LABS],
         sufficient_evidence_sets=[EV],
         rationale="Only the Northside PACS deal (created 2026-03-20 under Imaging) left the division with the "
                   "2026-05-01 transfer. The Northside add-on was created on the transfer date, so never Imaging's."),
]
