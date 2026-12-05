"""DATA-03 held-out world — Family II (temporal), multi-hop acquisition with a later partial divestiture.
PRIVATE: contains hand answers.

Granite Materials acquires QuarryTech Holdings (and its subsidiary QuarryTech Labs) effective 2026-03-15.
QuarryTech Holdings sells QuarryTech Labs to Basalt Ventures effective 2026-08-01, so Granite owned Labs only in
[2026-03-15, 2026-08-01). Boundary records sit on both dates. Granite State Paving is unrelated. Third objective is
a reconciliation list: opportunities attributed to Granite under exactly one of the two ownership bases.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_granite_001", "split": "heldout", "family": "temporal",
    "output_dir": "data/heldout/heldout_granite_001",
    "title": "Granite Materials (held-out, temporal)",
    "description": "Multi-hop acquisition, ownership window via later divestiture, boundary records, reconciliation "
                   "objective (symmetric difference of bases).",
}

ENTITIES = [
    ("E001", "Granite Materials Corp", "company"),
    ("E002", "Granite Cement LLC", "company"),
    ("E003", "QuarryTech Holdings Inc.", "company"),
    ("E004", "QuarryTech Labs LLC", "company"),
    ("E005", "Basalt Ventures LP", "company"),
    ("E006", "Granite State Paving Co.", "company"),
]


def _opp(i, ec, cents, created, status="open"):
    return dict(id=i, record_type="opportunity", end_customer_id=ec, contracting_party_id=ec,
                value_usd_cents=cents, status=status, created_date=created)


RECORDS = [
    _opp("D001", "E002", 6000000, "2026-01-12"),
    _opp("D002", "E003", 7500000, "2026-02-20"),
    _opp("D003", "E003", 4000000, "2026-03-15"),
    _opp("D004", "E004", 5500000, "2026-02-25"),
    _opp("D005", "E004", 3500000, "2026-05-10"),
    _opp("D006", "E004", 2500000, "2026-08-01"),
    _opp("D007", "E006", 6500000, "2026-04-04"),
    _opp("D008", "E002", 2000000, "2026-06-15", status="closed_won"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", "2026-03-15", None),
    ("E003", "owns", "E004", None, "2026-08-01"),
    ("E005", "owns", "E004", "2026-08-01", None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_gmc", "account", "Granite Materials", "2025-04-01T09:00:00Z", "Building materials group, Denver.",
      account_name="Granite Materials", parent_account=None, owner="Paul Novak"),
    V("crm:acct_gce", "account", "Granite Cement", "2025-04-01T09:05:00Z", "Cement plants.",
      account_name="Granite Cement", parent_account="crm:acct_gmc", owner="Paul Novak"),
    V("crm:acct_qth", "account", "QuarryTech Holdings", "2025-12-01T09:00:00Z",
      "Quarry automation group. Re-parented to Granite Materials in CRM on 2026-03-20.",
      account_name="QuarryTech Holdings", parent_account="crm:acct_gmc", owner="Lucia Ferraro"),
    V("crm:acct_qtl", "account", "QuarryTech Labs", "2025-12-01T09:10:00Z",
      "R&D unit. Hierarchy cleared 2026-08-03.", account_name="QuarryTech Labs", parent_account=None,
      owner="Lucia Ferraro"),
    V("crm:acct_gsp", "account", "Granite State Paving", "2026-03-28T09:00:00Z", "Paving contractor, New Hampshire.",
      account_name="Granite State Paving", parent_account=None, owner="Paul Novak"),
    V("crm:opp_g01", "opportunity", "Granite Cement - Kiln Efficiency Analytics", "2026-01-12T14:00:00Z",
      account="crm:acct_gce", status="open", stage="Proposal", acv_usd_cents=6000000, created_date="2026-01-12"),
    V("crm:opp_g02", "opportunity", "QuarryTech Holdings - Fleet Telematics", "2026-02-20T10:00:00Z",
      account="crm:acct_qth", status="open", stage="Negotiation", acv_usd_cents=7500000, created_date="2026-02-20"),
    V("crm:opp_g03", "opportunity", "QuarryTech Holdings - Blast Planning", "2026-03-15T16:30:00Z",
      account="crm:acct_qth", status="open", stage="Discovery", acv_usd_cents=4000000, created_date="2026-03-15"),
    V("crm:opp_g04", "opportunity", "QuarryTech Labs - Sensor Data Lake", "2026-02-25T11:00:00Z",
      account="crm:acct_qtl", status="open", stage="Proposal", acv_usd_cents=5500000, created_date="2026-02-25"),
    V("crm:opp_g05", "opportunity", "QuarryTech Labs - Simulation Workbench", "2026-05-10T13:15:00Z",
      account="crm:acct_qtl", status="open", stage="Proposal", acv_usd_cents=3500000, created_date="2026-05-10"),
    V("crm:opp_g06", "opportunity", "QuarryTech Labs - Lab Notebook", "2026-08-01T09:40:00Z",
      account="crm:acct_qtl", status="open", stage="Discovery", acv_usd_cents=2500000, created_date="2026-08-01"),
    V("crm:opp_g07", "opportunity", "Granite State Paving - Crew Scheduling", "2026-04-04T10:20:00Z",
      account="crm:acct_gsp", status="open", stage="Discovery", acv_usd_cents=6500000, created_date="2026-04-04"),
    V("crm:opp_g08", "opportunity", "Granite Cement - Emissions Reporting", "2026-06-15T12:00:00Z",
      account="crm:acct_gce", status="closed_won", stage="Closed Won", acv_usd_cents=2000000, created_date="2026-06-15"),
    V("slack:msg_g1", "message", "#materials", "2026-03-16T09:00:00Z",
      "QuarryTech deal closed yesterday (March 15). QuarryTech Holdings and its Labs unit now roll up to Granite.",
      channel="#materials", author="Lucia Ferraro", references=["crm:acct_qth", "crm:acct_qtl"]),
    V("slack:msg_g2", "message", "#materials", "2026-08-02T08:00:00Z",
      "QuarryTech sold the Labs unit to Basalt Ventures effective August 1. Labs is no longer part of Granite.",
      channel="#materials", author="Lucia Ferraro", references=["crm:acct_qtl"]),
    V("slack:msg_g3", "message", "#materials", "2026-04-05T09:30:00Z",
      "Granite State Paving has no connection to Granite Materials. Different company in New Hampshire.",
      channel="#materials", author="Paul Novak", references=["crm:acct_gsp"]),
    V("finance:le_g1", "legal_entity", "Granite Materials Corp", "2025-04-02T09:00:00Z",
      legal_name="Granite Materials Corp", crm_account="crm:acct_gmc"),
    V("finance:le_g2", "legal_entity", "Granite Cement LLC", "2025-04-02T09:00:00Z",
      legal_name="Granite Cement LLC", crm_account="crm:acct_gce"),
    V("finance:le_g3", "legal_entity", "QuarryTech Holdings Inc.", "2025-12-02T09:00:00Z",
      legal_name="QuarryTech Holdings Inc.", crm_account="crm:acct_qth"),
    V("finance:le_g4", "legal_entity", "QuarryTech Labs LLC", "2025-12-02T09:00:00Z",
      legal_name="QuarryTech Labs LLC", crm_account="crm:acct_qtl"),
    V("finance:le_g5", "legal_entity", "Basalt Ventures LP", "2026-08-01T09:00:00Z",
      legal_name="Basalt Ventures LP", crm_account=None),
    V("finance:le_g6", "legal_entity", "Granite State Paving Co.", "2026-03-29T09:00:00Z",
      legal_name="Granite State Paving Co.", crm_account="crm:acct_gsp"),
    V("finance:own_g1", "ownership_register", "Granite Materials - subsidiaries at 2026-01-01", "2026-01-02T09:00:00Z",
      "Granite Materials Corp (finance:le_g1) owns 100% of Granite Cement LLC (finance:le_g2).",
      parent="finance:le_g1", subsidiaries=["finance:le_g2"], references=["finance:le_g1", "finance:le_g2"]),
    V("finance:own_g2", "ownership_register", "QuarryTech Holdings - subsidiaries at 2026-01-01", "2026-01-02T09:30:00Z",
      "QuarryTech Holdings Inc. (finance:le_g3) owns 100% of QuarryTech Labs LLC (finance:le_g4).",
      parent="finance:le_g3", subsidiaries=["finance:le_g4"], references=["finance:le_g3", "finance:le_g4"]),
    V("finance:txn_g1", "corporate_transaction", "Acquisition of QuarryTech Holdings Inc.", "2026-03-16T09:00:00Z",
      "Granite Materials Corp (finance:le_g1) acquired 100% of QuarryTech Holdings Inc. (finance:le_g3) together with "
      "its subsidiaries. Completion date 2026-03-15; owned from and including the completion date.",
      transaction_type="acquisition", acquirer="finance:le_g1", target="finance:le_g3", effective_date="2026-03-15",
      references=["finance:le_g1", "finance:le_g3"]),
    V("finance:txn_g2", "corporate_transaction", "Sale of QuarryTech Labs LLC", "2026-08-01T18:00:00Z",
      "QuarryTech Holdings Inc. (finance:le_g3) sold 100% of QuarryTech Labs LLC (finance:le_g4) to Basalt Ventures "
      "LP (finance:le_g5). Completion date 2026-08-01: the seller no longer owns Labs from and including that date.",
      transaction_type="divestiture", seller="finance:le_g3", buyer="finance:le_g5", target="finance:le_g4",
      effective_date="2026-08-01", references=["finance:le_g3", "finance:le_g4", "finance:le_g5"]),
]

ID_MAP = {
    "crm:acct_gmc": "E001", "crm:acct_gce": "E002", "crm:acct_qth": "E003", "crm:acct_qtl": "E004",
    "crm:acct_gsp": "E006",
    **{f"finance:le_g{i}": f"E00{i}" for i in range(1, 7)},
    **{f"crm:opp_g0{i}": f"D00{i}" for i in range(1, 9)},
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV "
           "of open pipeline in USD cents. 'Granite group' on a given date means Granite Materials Corp and every "
           "company it owns directly or indirectly on that date. Ownership changes take effect on the completion date "
           "in the transaction record: a buyer owns the company (and its subsidiaries) from and including that date "
           "and a seller no longer owns it from that date. Attribute by the opportunity's account.")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_CUR = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_AT = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "created_date"}}

R_GCE = {"requirement_id": "R1", "description": "Granite owns Granite Cement",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_QTH_CUR = {"requirement_id": "R2", "description": "Granite owns QuarryTech Holdings on the reporting date",
             "alternatives": [[("E001", "owns", "E003", None, None)]]}
R_QTH = {"requirement_id": "R2", "description": "Granite owns QuarryTech Holdings from 2026-03-15 (inclusive)",
         "alternatives": [[("E001", "owns", "E003", "2026-03-15", None)]]}
R_QTL = {"requirement_id": "R3", "description": "QuarryTech Holdings owned Labs until 2026-08-01 (exclusive)",
         "alternatives": [[("E003", "owns", "E004", None, "2026-08-01")]]}

_OPPS = [f"crm:opp_g0{i}" for i in range(1, 9)]
EV = _OPPS + ["finance:own_g1", "finance:own_g2", "finance:txn_g1", "finance:txn_g2"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Granite group open pipeline under CURRENT ownership: include an open opportunity if its "
                   "account is a Granite group company on the reporting date (2026-10-01). " + _COMMON,
         rule_spec={**_BASE, "predicate": _CUR},
         hand_expected=["D001", "D002", "D003"], hand_total_usd_cents=17500000,
         required_relationship_groups=[R_GCE, R_QTH_CUR],
         optional_relationships=[("E003", "owns", "E004", None, "2026-08-01")],
         sufficient_evidence_sets=[EV, _OPPS + ["finance:own_g1", "finance:own_g2", "slack:msg_g1", "slack:msg_g2"]],
         rationale="On 2026-10-01 the group is Granite, Granite Cement and QuarryTech Holdings; Labs was sold on "
                   "2026-08-01. Granite State Paving is unrelated; the emissions deal is closed-won."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="at_creation",
         objective="Report the Granite group open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its "
                   "account was a Granite group company on the opportunity's creation date. " + _COMMON,
         rule_spec={**_BASE, "predicate": _AT},
         hand_expected=["D001", "D003", "D005"], hand_total_usd_cents=13500000,
         required_relationship_groups=[R_GCE, R_QTH, R_QTL],
         sufficient_evidence_sets=[EV],
         rationale="Created 2026-03-15 (on completion): in. Labs simulation workbench created 2026-05-10 inside the "
                   "ownership window: in. Pre-acquisition opportunities (02-20, 02-25) and the Labs deal created on the "
                   "2026-08-01 sale date: out."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Produce the Granite ownership-basis RECONCILIATION list: open opportunities that are attributed to "
                   "the Granite group under exactly one of the two bases — current ownership on the reporting date "
                   "(2026-10-01) or ownership on the opportunity's creation date — but not under both. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"any": [{"all": [_CUR, {"not": _AT}]}, {"all": [_AT, {"not": _CUR}]}]}},
         hand_expected=["D002", "D005"], hand_total_usd_cents=11000000,
         required_relationship_groups=[R_QTH, R_QTL],
         sufficient_evidence_sets=[EV],
         rationale="Fleet telematics (created before the acquisition, owned now) and the Labs simulation workbench "
                   "(owned at creation, sold since). Everything else is attributed the same way under both bases."),
]
