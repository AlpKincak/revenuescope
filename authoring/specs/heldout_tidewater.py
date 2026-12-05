"""DATA-03 held-out world — Family I (commercial). PRIVATE: contains hand answers.

Tidewater Energy Corp owns Tidewater Renewables (which owns Tidewater Solar Ops, multi-hop) and Tidewater
Offshore. Calder Industrial Supply is an authorised distributor reselling to Tidewater Offshore. Marlow EPC
Contractors buys licences on behalf of Tidewater Solar Ops as part of a construction contract but is NOT a
reseller: that deal is in the end-customer total but is neither direct nor indirect, so direct + indirect !=
total (a trap for subtraction shortcuts). The parent signs one deal centrally for Tidewater Offshore (direct).
Tidewater Analytics is unrelated despite the name.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_tidewater_001", "split": "heldout", "family": "commercial",
    "output_dir": "data/heldout/heldout_tidewater_001",
    "title": "Tidewater Energy (held-out, commercial)",
    "description": "Multi-hop ownership, parent-signed deal, authorised distributor, non-reseller contractor, "
                   "similar-name distractor.",
}

ENTITIES = [
    ("E001", "Tidewater Energy Corp", "company"),
    ("E002", "Tidewater Renewables LLC", "company"),
    ("E003", "Tidewater Offshore AS", "company"),
    ("E004", "Calder Industrial Supply Ltd.", "company"),
    ("E005", "Marlow EPC Contractors Inc.", "company"),
    ("E006", "Tidewater Solar Ops LLC", "company"),
    ("E007", "Tidewater Analytics Inc.", "company"),
]


def _opp(i, ec, cp, cents, created, status="open"):
    return dict(id=i, record_type="opportunity", end_customer_id=ec, contracting_party_id=cp,
                value_usd_cents=cents, status=status, created_date=created)


RECORDS = [
    _opp("D001", "E002", "E002", 9000000, "2026-05-12"),
    _opp("D002", "E003", "E004", 6500000, "2026-06-03"),
    _opp("D003", "E006", "E005", 5000000, "2026-07-15"),
    _opp("D004", "E006", "E006", 3000000, "2026-08-01"),
    _opp("D005", "E007", "E007", 8000000, "2026-06-20"),
    _opp("D006", "E004", "E004", 2000000, "2026-08-25"),
    _opp("D007", "E003", "E001", 4000000, "2026-09-05"),
    _opp("D008", "E003", "E004", 1500000, "2026-02-11", status="closed_lost"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", None, None),
    ("E002", "owns", "E006", None, None),
    ("E004", "reseller_for", "E003", None, None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_tec", "account", "Tidewater Energy", "2025-03-01T09:00:00Z", "Integrated energy group, Houston.",
      account_name="Tidewater Energy", account_type="customer", parent_account=None, owner="Carla Mendes"),
    V("crm:acct_trn", "account", "Tidewater Renewables", "2025-03-01T09:05:00Z", "Renewables business unit.",
      account_name="Tidewater Renewables", account_type="customer", parent_account="crm:acct_tec", owner="Carla Mendes"),
    V("crm:acct_tso", "account", "TW Solar Ops", "2026-04-11T10:00:00Z", "Solar operations, Arizona sites.",
      account_name="TW Solar Ops", account_type="customer", parent_account=None, owner="Ben Asher"),
    V("crm:acct_tof", "account", "Tidewater Offshore", "2025-03-01T09:10:00Z", "Offshore operations, Stavanger.",
      account_name="Tidewater Offshore", account_type="customer", parent_account=None, owner="Siri Dahl"),
    V("crm:acct_cal", "account", "Calder Industrial Supply", "2025-01-15T08:00:00Z", "Industrial distributor, Aberdeen.",
      account_name="Calder Industrial Supply", account_type="partner", parent_account=None, owner="Siri Dahl"),
    V("crm:acct_mar", "account", "Marlow EPC", "2026-07-10T08:00:00Z", "Engineering, procurement & construction firm.",
      account_name="Marlow EPC", account_type="customer", parent_account=None, owner="Ben Asher"),
    V("crm:acct_tan", "account", "Tidewater Analytics", "2026-06-18T12:00:00Z", "Data startup, Austin TX.",
      account_name="Tidewater Analytics", account_type="customer", parent_account=None, owner="Carla Mendes"),
    V("crm:opp_t01", "opportunity", "Tidewater Renewables - Asset Performance Suite", "2026-05-12T14:00:00Z",
      account="crm:acct_trn", status="open", stage="Proposal", acv_usd_cents=9000000),
    V("crm:opp_t02", "opportunity", "Calder - North Sea Monitoring (resale)", "2026-06-03T09:30:00Z",
      "Distributor deal; Calder places the order.", account="crm:acct_cal", status="open", stage="Negotiation",
      acv_usd_cents=6500000),
    V("crm:opp_t03", "opportunity", "Marlow EPC - Solar Site Monitoring Licences", "2026-07-15T11:15:00Z",
      "Licences procured by Marlow under the site construction contract.", account="crm:acct_mar", status="open",
      stage="Proposal", acv_usd_cents=5000000),
    V("crm:opp_t04", "opportunity", "TW Solar Ops - Inverter Analytics", "2026-08-01T15:40:00Z",
      account="crm:acct_tso", status="open", stage="Discovery", acv_usd_cents=3000000),
    V("crm:opp_t05", "opportunity", "Tidewater Analytics - Embedded BI", "2026-06-20T10:05:00Z",
      account="crm:acct_tan", status="open", stage="Discovery", acv_usd_cents=8000000),
    V("crm:opp_t06", "opportunity", "Calder - Internal Warehouse BI", "2026-08-25T13:00:00Z",
      "Calder's own warehouse team.", account="crm:acct_cal", status="open", stage="Discovery", acv_usd_cents=2000000),
    V("crm:opp_t07", "opportunity", "Tidewater Energy - Offshore Safety Analytics", "2026-09-05T16:20:00Z",
      "Contract to be signed centrally by group procurement (Tidewater Energy); deployment at the offshore unit.", account="crm:acct_tec",
      status="open", stage="Proposal", acv_usd_cents=4000000),
    V("crm:opp_t08", "opportunity", "Calder - Offshore Vibration Pilot (resale)", "2026-02-11T09:00:00Z",
      "Lost; customer deferred budget.", account="crm:acct_cal", status="closed_lost", stage="Closed Lost",
      acv_usd_cents=1500000),
    V("slack:msg_t1", "message", "#energy-accounts", "2026-07-16T08:45:00Z",
      "On crm:opp_t03: Marlow is the EPC contractor building the TW Solar Ops site in Arizona. They're buying the "
      "monitoring licences for Solar Ops as part of the build. Marlow is not one of our resellers.",
      channel="#energy-accounts", author="Ben Asher", references=["crm:opp_t03"]),
    V("slack:msg_t2", "message", "#energy-accounts", "2026-06-04T10:00:00Z",
      "crm:opp_t02 is the North Sea monitoring deployment for Tidewater Offshore. Calder is the authorised "
      "distributor for Offshore, so the paper goes through Calder.",
      channel="#energy-accounts", author="Siri Dahl", references=["crm:opp_t02"]),
    V("slack:msg_t3", "message", "#energy-accounts", "2026-06-21T09:00:00Z",
      "Tidewater Analytics is a separate startup in Austin, no relation to Tidewater Energy.",
      channel="#energy-accounts", author="Carla Mendes", references=["crm:acct_tan"]),
    V("slack:msg_t4", "message", "#energy-accounts", "2026-09-06T12:00:00Z",
      "Group procurement at Tidewater Energy is signing the offshore safety analytics deal (crm:opp_t07) on "
      "behalf of Tidewater Offshore.", channel="#energy-accounts", author="Carla Mendes", references=["crm:opp_t07"]),
    V("finance:ent_t1", "legal_entity", "Tidewater Energy Corp", "2025-03-02T09:00:00Z",
      legal_name="Tidewater Energy Corp", crm_account="crm:acct_tec"),
    V("finance:ent_t2", "legal_entity", "Tidewater Renewables LLC", "2025-03-02T09:00:00Z",
      legal_name="Tidewater Renewables LLC", crm_account="crm:acct_trn"),
    V("finance:ent_t3", "legal_entity", "Tidewater Offshore AS", "2025-03-02T09:00:00Z",
      legal_name="Tidewater Offshore AS", crm_account="crm:acct_tof"),
    V("finance:ent_t4", "legal_entity", "Calder Industrial Supply Ltd.", "2025-01-16T09:00:00Z",
      legal_name="Calder Industrial Supply Ltd.", crm_account="crm:acct_cal"),
    V("finance:ent_t5", "legal_entity", "Marlow EPC Contractors Inc.", "2026-07-11T09:00:00Z",
      legal_name="Marlow EPC Contractors Inc.", crm_account="crm:acct_mar"),
    V("finance:ent_t6", "legal_entity", "Tidewater Solar Ops LLC", "2026-04-12T09:00:00Z",
      legal_name="Tidewater Solar Ops LLC", crm_account="crm:acct_tso"),
    V("finance:ent_t7", "legal_entity", "Tidewater Analytics Inc.", "2026-06-19T09:00:00Z",
      legal_name="Tidewater Analytics Inc.", crm_account="crm:acct_tan"),
    V("finance:own_t1", "ownership_register", "Tidewater Energy Corp - subsidiaries", "2026-01-05T09:00:00Z",
      "Tidewater Energy Corp (finance:ent_t1) owns 100% of Tidewater Renewables LLC (finance:ent_t2) and 100% of "
      "Tidewater Offshore AS (finance:ent_t3). Tidewater Renewables LLC owns 100% of Tidewater Solar Ops LLC "
      "(finance:ent_t6).",
      holdings=[{"parent": "finance:ent_t1", "subsidiary": "finance:ent_t2"},
                {"parent": "finance:ent_t1", "subsidiary": "finance:ent_t3"},
                {"parent": "finance:ent_t2", "subsidiary": "finance:ent_t6"}],
      references=["finance:ent_t1", "finance:ent_t2", "finance:ent_t3", "finance:ent_t6"]),
    V("finance:rsl_t1", "reseller_agreement", "Calder Industrial Supply - authorised distributor", "2025-01-16T10:00:00Z",
      "Calder Industrial Supply Ltd. (finance:ent_t4) is authorised to resell to Tidewater Offshore AS "
      "(finance:ent_t3) only.", reseller="finance:ent_t4", registered_end_customers=["finance:ent_t3"],
      references=["finance:ent_t4", "finance:ent_t3"]),
    V("finance:bk_t01", "booking_draft", "BK-01 Asset Performance Suite", "2026-05-14T09:00:00Z",
      "Booking draft for crm:opp_t01.", pipeline_ref="crm:opp_t01", bill_to="finance:ent_t2",
      deployment_entity="finance:ent_t2", acv_usd_cents=9000000, references=["crm:opp_t01"]),
    V("finance:bk_t02", "booking_draft", "BK-02 North Sea Monitoring", "2026-06-05T09:00:00Z",
      "Booking draft for crm:opp_t02.", pipeline_ref="crm:opp_t02", bill_to="finance:ent_t4",
      deployment_entity="finance:ent_t3", acv_usd_cents=6500000, references=["crm:opp_t02"]),
    V("finance:bk_t03", "booking_draft", "BK-03 Solar Site Monitoring", "2026-07-17T09:00:00Z",
      "Booking draft for crm:opp_t03.", pipeline_ref="crm:opp_t03", bill_to="finance:ent_t5",
      deployment_entity="finance:ent_t6", acv_usd_cents=5000000, references=["crm:opp_t03"]),
    V("finance:bk_t04", "booking_draft", "BK-04 Inverter Analytics", "2026-08-03T09:00:00Z",
      "Booking draft for crm:opp_t04.", pipeline_ref="crm:opp_t04", bill_to="finance:ent_t6",
      deployment_entity="finance:ent_t6", acv_usd_cents=3000000, references=["crm:opp_t04"]),
    V("finance:bk_t06", "booking_draft", "BK-06 Internal Warehouse BI", "2026-08-26T09:00:00Z",
      "Booking draft for crm:opp_t06.", pipeline_ref="crm:opp_t06", bill_to="finance:ent_t4",
      deployment_entity="finance:ent_t4", acv_usd_cents=2000000, references=["crm:opp_t06"]),
    V("finance:bk_t07", "booking_draft", "BK-07 Offshore Safety Analytics", "2026-09-07T09:00:00Z",
      "Booking draft for crm:opp_t07.", pipeline_ref="crm:opp_t07", bill_to="finance:ent_t1",
      deployment_entity="finance:ent_t3", acv_usd_cents=4000000, references=["crm:opp_t07"]),
]

ID_MAP = {
    "crm:acct_tec": "E001", "crm:acct_trn": "E002", "crm:acct_tof": "E003", "crm:acct_cal": "E004",
    "crm:acct_mar": "E005", "crm:acct_tso": "E006", "crm:acct_tan": "E007",
    **{f"finance:ent_t{i}": f"E00{i}" for i in range(1, 8)},
    **{f"crm:opp_t0{i}": f"D00{i}" for i in range(1, 9)},
    "finance:bk_t01": "D001", "finance:bk_t02": "D002", "finance:bk_t03": "D003", "finance:bk_t04": "D004",
    "finance:bk_t06": "D006", "finance:bk_t07": "D007",
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: "
           "ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Tidewater group' means "
           "Tidewater Energy Corp and every company it owns directly or indirectly on the reporting date. The end "
           "customer is the company where the product is deployed; the contracting party is the company billed. "
           "Direct sale: the contracting party is a Tidewater group company (the end customer itself or another "
           "group company). Indirect sale: the contracting party is an outside company that is an authorised "
           "reseller/distributor for that end customer. A deal billed to an outside company that is NOT an "
           "authorised reseller for the end customer is neither direct nor indirect.")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}

R_TRN = {"requirement_id": "R1", "description": "Tidewater Energy owns Tidewater Renewables",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_SOLAR = {"requirement_id": "R2", "description": "Tidewater Solar Ops is in the group (via Renewables)",
           "alternatives": [[("E002", "owns", "E006", None, None)], [("E001", "owns", "E006", None, None)]]}
R_OFF = {"requirement_id": "R3", "description": "Tidewater Energy owns Tidewater Offshore",
         "alternatives": [[("E001", "owns", "E003", None, None)]]}
R_D002 = {"requirement_id": "R4", "description": "Offshore is end customer and Calder contracting party of the North Sea deal",
          "alternatives": [[("E003", "end_customer_of", "D002", None, None), ("E004", "contracting_party_of", "D002", None, None)]]}
R_D003 = {"requirement_id": "R5", "description": "Solar Ops is end customer and Marlow contracting party of the site licences",
          "alternatives": [[("E006", "end_customer_of", "D003", None, None), ("E005", "contracting_party_of", "D003", None, None)]]}
R_D007 = {"requirement_id": "R6", "description": "Offshore is end customer and Tidewater Energy contracting party of the safety deal",
          "alternatives": [[("E003", "end_customer_of", "D007", None, None), ("E001", "contracting_party_of", "D007", None, None)]]}
R_RSL = {"requirement_id": "R7", "description": "Calder resells to Tidewater Offshore",
         "alternatives": [[("E004", "reseller_for", "E003", None, None)]]}

_OPPS = [f"crm:opp_t0{i}" for i in range(1, 9)]
EV_FIN = _OPPS + ["finance:own_t1", "finance:rsl_t1", "finance:bk_t02", "finance:bk_t03", "finance:bk_t04",
                  "finance:bk_t06", "finance:bk_t07"]
EV_SLACK = _OPPS + ["finance:own_t1", "slack:msg_t1", "slack:msg_t2", "slack:msg_t4", "finance:bk_t04",
                    "finance:bk_t06"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Tidewater group END-CUSTOMER open pipeline: every open opportunity whose end customer is "
                   "a Tidewater group company, whoever the contracting party is (direct, indirect or otherwise). "
                   + _COMMON,
         rule_spec={**_BASE, "predicate": _SCOPE},
         hand_expected=["D001", "D002", "D003", "D004", "D007"], hand_total_usd_cents=27500000,
         required_relationship_groups=[R_TRN, R_SOLAR, R_OFF, R_D002, R_D003, R_D007],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK],
         rationale="Renewables, Offshore (via Calder and via the parent) and Solar Ops (direct and via Marlow) deals "
                   "count. Tidewater Analytics is unrelated; Calder's internal BI deal is Calder's own; the Calder "
                   "pilot is closed-lost."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Tidewater group DIRECT-SALES open pipeline: open opportunities whose end customer is a "
                   "Tidewater group company and whose contracting party is also a Tidewater group company. "
                   + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D001", "D004", "D007"], hand_total_usd_cents=16000000,
         required_relationship_groups=[R_TRN, R_SOLAR, R_OFF, R_D007, R_D002, R_D003],
         sufficient_evidence_sets=[EV_FIN],
         rationale="Renewables suite, Solar Ops inverter analytics, and the offshore safety deal signed by the parent "
                   "for Offshore. Calder (distributor) and Marlow (contractor) deals exit."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Tidewater group INDIRECT-SALES open pipeline: open opportunities whose end customer is "
                   "a Tidewater group company and whose contracting party is an outside authorised reseller or "
                   "distributor for that end customer. " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_SCOPE, {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}]}},
         hand_expected=["D002"], hand_total_usd_cents=6500000,
         required_relationship_groups=[R_OFF, R_D002, R_RSL, R_D003],
         sufficient_evidence_sets=[EV_FIN, EV_SLACK + ["finance:rsl_t1"]],
         rationale="Only the Calder North Sea deal. Marlow is not an authorised reseller, so its Solar Ops deal is "
                   "neither direct nor indirect (direct + indirect = 22.5M != 27.5M total)."),
]
