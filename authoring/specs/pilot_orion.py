"""DATA-01 pilot world 2 — Family II (temporal). PRIVATE: contains hand answers.

Orion Industrial Group always owns Orion Robotics. It acquired Vantage Sensors with closing date 2026-06-15
(ownership inclusive from that date) and sold Keel Marine Controls to Starling Capital Partners effective
2026-04-01 (Orion owns Keel up to but not including 2026-04-01). Orionis Software is unrelated.
Boundary records: a Vantage opportunity created exactly 2026-06-15 and a Keel opportunity created exactly
2026-04-01.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "pilot_orion_001", "split": "pilot", "family": "temporal",
    "output_dir": "data/pilot/pilot_orion_001",
    "title": "Orion Industrial Group (pilot, temporal)",
    "description": "Acquisition and divestiture with exact date boundaries; current vs at-creation ownership.",
}

ENTITIES = [
    ("E001", "Orion Industrial Group", "company"),
    ("E002", "Orion Robotics Ltd.", "company"),
    ("E003", "Vantage Sensors Inc.", "company"),
    ("E004", "Keel Marine Controls AS", "company"),
    ("E005", "Starling Capital Partners LP", "company"),
    ("E006", "Orionis Software GmbH", "company"),
]

RECORDS = [
    dict(id="D001", record_type="opportunity", end_customer_id="E002", contracting_party_id="E002",
         value_usd_cents=10000000, status="open", created_date="2026-02-10"),
    dict(id="D002", record_type="opportunity", end_customer_id="E003", contracting_party_id="E003",
         value_usd_cents=8000000, status="open", created_date="2026-03-05"),
    dict(id="D003", record_type="opportunity", end_customer_id="E003", contracting_party_id="E003",
         value_usd_cents=4500000, status="open", created_date="2026-06-15"),
    dict(id="D004", record_type="opportunity", end_customer_id="E004", contracting_party_id="E004",
         value_usd_cents=7000000, status="open", created_date="2026-01-20"),
    dict(id="D005", record_type="opportunity", end_customer_id="E004", contracting_party_id="E004",
         value_usd_cents=3000000, status="open", created_date="2026-04-01"),
    dict(id="D006", record_type="opportunity", end_customer_id="E006", contracting_party_id="E006",
         value_usd_cents=5500000, status="open", created_date="2026-05-01"),
    dict(id="D007", record_type="opportunity", end_customer_id="E002", contracting_party_id="E002",
         value_usd_cents=4000000, status="closed_won", created_date="2026-08-01"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", "2026-06-15", None),
    ("E001", "owns", "E004", None, "2026-04-01"),
    ("E005", "owns", "E004", "2026-04-01", None),
]

ALLOWED_RECORD_TYPES = ["opportunity"]

VISIBLE = [
    V("crm:acct_oig", "account", "Orion Industrial Group", "2024-10-01T09:00:00Z", "Global parent.",
      account_name="Orion Industrial Group", parent_account=None, owner="Hannah Cole"),
    V("crm:acct_orb", "account", "Orion Robotics", "2024-10-01T09:05:00Z", "Robotics division.",
      account_name="Orion Robotics", parent_account="crm:acct_oig", owner="Hannah Cole"),
    V("crm:acct_vsi", "account", "Vantage Sensors", "2025-11-12T13:00:00Z",
      "Sensor maker, Austin TX. Account re-parented in CRM after the Orion deal.",
      account_name="Vantage Sensors", parent_account="crm:acct_oig", owner="Jamal Price"),
    V("crm:acct_kmc", "account", "Keel Marine", "2024-10-01T09:10:00Z",
      "Marine controls, Bergen. Hierarchy cleared after the Starling transaction.",
      account_name="Keel Marine", parent_account=None, owner="Ingrid Solberg"),
    V("crm:acct_osw", "account", "Orionis Software", "2026-04-28T10:00:00Z", "Software vendor, Munich.",
      account_name="Orionis Software", parent_account=None, owner="Jamal Price"),
    V("crm:opp_501", "opportunity", "Orion Robotics - Predictive Maintenance", "2026-02-10T15:00:00Z",
      account="crm:acct_orb", stage="Proposal", status="open", acv_usd_cents=10000000, created_date="2026-02-10"),
    V("crm:opp_502", "opportunity", "Vantage - Sensor Fusion Analytics", "2026-03-05T16:30:00Z",
      account="crm:acct_vsi", stage="Negotiation", status="open", acv_usd_cents=8000000, created_date="2026-03-05"),
    V("crm:opp_503", "opportunity", "Vantage - Factory Telemetry", "2026-06-15T11:20:00Z",
      account="crm:acct_vsi", stage="Discovery", status="open", acv_usd_cents=4500000, created_date="2026-06-15"),
    V("crm:opp_504", "opportunity", "Keel Marine - Fleet Controls Dashboard", "2026-01-20T10:00:00Z",
      account="crm:acct_kmc", stage="Proposal", status="open", acv_usd_cents=7000000, created_date="2026-01-20"),
    V("crm:opp_505", "opportunity", "Keel Marine - Port Ops Add-on", "2026-04-01T09:30:00Z",
      account="crm:acct_kmc", stage="Discovery", status="open", acv_usd_cents=3000000, created_date="2026-04-01"),
    V("crm:opp_506", "opportunity", "Orionis - Build Pipeline Insights", "2026-05-01T14:45:00Z",
      account="crm:acct_osw", stage="Discovery", status="open", acv_usd_cents=5500000, created_date="2026-05-01"),
    V("crm:opp_507", "opportunity", "Orion Robotics - Safety Module", "2026-08-01T12:00:00Z",
      account="crm:acct_orb", stage="Closed Won", status="closed_won", acv_usd_cents=4000000, created_date="2026-08-01"),
    V("slack:msg_701", "message", "#corp-dev", "2026-06-15T18:00:00Z",
      "Vantage Sensors deal closed today! As of June 15 Vantage is officially part of Orion Industrial Group.",
      channel="#corp-dev", author="Hannah Cole"),
    V("slack:msg_702", "message", "#nordics", "2026-04-02T08:30:00Z",
      "Reminder: Keel Marine now belongs to Starling Capital (sale completed April 1). Keel opps stay in CRM "
      "but Keel is no longer an Orion company.",
      channel="#nordics", author="Ingrid Solberg"),
    V("slack:msg_703", "message", "#dach", "2026-05-02T09:10:00Z",
      "Orionis Software is not part of Orion, it's an unrelated Munich software vendor. Please don't roll it up.",
      channel="#dach", author="Jamal Price", references=["crm:acct_osw"]),
    V("slack:msg_704", "message", "#corp-dev", "2026-03-06T10:00:00Z",
      "Vantage opened a sensor fusion opportunity with us yesterday (crm:opp_502). They're still independent; "
      "the Orion acquisition talks are confidential.",
      channel="#corp-dev", author="Jamal Price", references=["crm:opp_502"]),
    V("finance:ent_01", "legal_entity", "Orion Industrial Group plc", "2024-10-02T09:00:00Z",
      legal_name="Orion Industrial Group plc", crm_account="crm:acct_oig"),
    V("finance:ent_02", "legal_entity", "Orion Robotics Ltd.", "2024-10-02T09:00:00Z",
      legal_name="Orion Robotics Ltd.", crm_account="crm:acct_orb"),
    V("finance:ent_03", "legal_entity", "Vantage Sensors Inc.", "2025-11-13T09:00:00Z",
      legal_name="Vantage Sensors Inc.", crm_account="crm:acct_vsi"),
    V("finance:ent_04", "legal_entity", "Keel Marine Controls AS", "2024-10-02T09:00:00Z",
      legal_name="Keel Marine Controls AS", crm_account="crm:acct_kmc"),
    V("finance:ent_05", "legal_entity", "Starling Capital Partners LP", "2026-04-01T09:00:00Z",
      legal_name="Starling Capital Partners LP", crm_account=None),
    V("finance:ent_06", "legal_entity", "Orionis Software GmbH", "2026-04-29T09:00:00Z",
      legal_name="Orionis Software GmbH", crm_account="crm:acct_osw"),
    V("finance:own_100", "ownership_register", "Orion group register at 2026-01-01", "2026-01-02T09:00:00Z",
      "Subsidiaries of Orion Industrial Group plc (finance:ent_01) at 2026-01-01, 100% each: Orion Robotics Ltd. "
      "(finance:ent_02) and Keel Marine Controls AS (finance:ent_04).",
      parent="finance:ent_01", subsidiaries=["finance:ent_02", "finance:ent_04"],
      references=["finance:ent_01", "finance:ent_02", "finance:ent_04"]),
    V("finance:txn_201", "corporate_transaction", "Acquisition of Vantage Sensors Inc.", "2026-06-16T09:00:00Z",
      "Orion Industrial Group plc (finance:ent_01) acquired 100% of Vantage Sensors Inc. (finance:ent_03). "
      "Completion date 2026-06-15; ownership effective from and including the completion date.",
      transaction_type="acquisition", acquirer="finance:ent_01", target="finance:ent_03", effective_date="2026-06-15",
      references=["finance:ent_01", "finance:ent_03"]),
    V("finance:txn_202", "corporate_transaction", "Sale of Keel Marine Controls AS", "2026-04-01T17:00:00Z",
      "Orion Industrial Group plc (finance:ent_01) sold 100% of Keel Marine Controls AS (finance:ent_04) to "
      "Starling Capital Partners LP (finance:ent_05). Completion date 2026-04-01; Orion's ownership ends at the "
      "start of the completion date, and Starling owns Keel from and including 2026-04-01.",
      transaction_type="divestiture", seller="finance:ent_01", buyer="finance:ent_05", target="finance:ent_04",
      effective_date="2026-04-01", references=["finance:ent_01", "finance:ent_04", "finance:ent_05"]),
]

ID_MAP = {
    "crm:acct_oig": "E001", "crm:acct_orb": "E002", "crm:acct_vsi": "E003", "crm:acct_kmc": "E004",
    "crm:acct_osw": "E006",
    "finance:ent_01": "E001", "finance:ent_02": "E002", "finance:ent_03": "E003", "finance:ent_04": "E004",
    "finance:ent_05": "E005", "finance:ent_06": "E006",
    "crm:opp_501": "D001", "crm:opp_502": "D002", "crm:opp_503": "D003", "crm:opp_504": "D004",
    "crm:opp_505": "D005", "crm:opp_506": "D006", "crm:opp_507": "D007",
}

_REPORTING = "2026-10-01"
_COMMON = ("Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. "
           "Metric: ACV of open pipeline in USD cents. Ownership changes take effect on the completion date "
           "stated in the transaction record: an acquired company is owned from and including its completion "
           "date; a sold company is no longer owned from and including its completion date. 'Orion group' "
           "means Orion Industrial Group and the companies it owns on the relevant date. Attribute by end customer "
           "(the account the opportunity is for).")
_BASE = {"record_types": ["opportunity"], "status_in": ["open"]}
_CUR = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_AT = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "created_date"}}

R_ROB = {"requirement_id": "R1", "description": "Orion owns Orion Robotics",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_VAN = {"requirement_id": "R2", "description": "Orion owns Vantage from 2026-06-15 (inclusive)",
         "alternatives": [[("E001", "owns", "E003", "2026-06-15", None)]]}
R_VAN_CUR = {"requirement_id": "R2", "description": "Orion owns Vantage on the reporting date",
             "alternatives": [[("E001", "owns", "E003", None, None)]]}
R_KEEL = {"requirement_id": "R3", "description": "Orion owned Keel until 2026-04-01 (exclusive)",
          "alternatives": [[("E001", "owns", "E004", None, "2026-04-01")]]}

EV = [f"crm:opp_50{i}" for i in range(1, 8)] + ["finance:own_100", "finance:txn_201", "finance:txn_202"]
EV_SLACK = [f"crm:opp_50{i}" for i in range(1, 8)] + ["finance:own_100", "slack:msg_701", "slack:msg_702"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Orion group open pipeline under CURRENT ownership: include an open opportunity if its end "
                   "customer is an Orion group company on the reporting date (2026-10-01), regardless of who owned "
                   "that customer when the opportunity was created. " + _COMMON,
         rule_spec={**_BASE, "predicate": _CUR},
         hand_expected=["D001", "D002", "D003"], hand_total_usd_cents=22500000,
         required_relationship_groups=[R_ROB, R_VAN_CUR],
         optional_relationships=[("E001", "owns", "E004", None, "2026-04-01"), ("E005", "owns", "E004", "2026-04-01", None)],
         sufficient_evidence_sets=[EV, EV_SLACK],
         rationale="On 2026-10-01 Orion owns Robotics and Vantage, not Keel (sold 2026-04-01). D001, D002, D003 "
                   "qualify; D004/D005 Keel excluded; D006 Orionis unrelated; D007 closed-won."),
    dict(suffix="t02", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="at_creation",
         objective="Report Orion group open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its "
                   "end customer was an Orion group company on the opportunity's creation date, even if ownership "
                   "has changed since. " + _COMMON,
         rule_spec={**_BASE, "predicate": _AT},
         hand_expected=["D001", "D003", "D004"], hand_total_usd_cents=21500000,
         required_relationship_groups=[R_ROB, R_VAN, R_KEEL],
         sufficient_evidence_sets=[EV],
         rationale="D002 (created 2026-03-05) predates the Vantage acquisition: out. D003 created on the completion "
                   "date 2026-06-15: in (inclusive). D004 created 2026-01-20 while Orion owned Keel: in. D005 created "
                   "on the sale completion date 2026-04-01: out."),
    dict(suffix="t03", difficulty=4, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Orion's ACQUIRED open pipeline: open opportunities whose end customer is an Orion group "
                   "company on the reporting date (2026-10-01) BUT was not an Orion group company on the "
                   "opportunity's creation date (pipeline that arrived with an acquisition rather than being created "
                   "under Orion ownership). " + _COMMON,
         rule_spec={**_BASE, "predicate": {"all": [_CUR, {"not": _AT}]}},
         hand_expected=["D002"], hand_total_usd_cents=8000000,
         required_relationship_groups=[R_VAN],
         optional_relationships=[("E001", "owns", "E002", None, None)],
         sufficient_evidence_sets=[EV],
         rationale="Only D002 is owned now but was created before the 2026-06-15 completion. D003 was created on the "
                   "completion date and is therefore organic (owned at creation)."),
]
