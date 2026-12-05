"""DATA-03 held-out world — Family III (contracts) with channel paper. PRIVATE: contains hand answers.

Marlin Health Network signs a direct MSA for itself and (via an incremental amendment) for its subsidiary Marlin
Clinics West. Clinics West also buys on reseller paper from Pacific Health VAR, whose original order is replaced
by a replacement amendment effective 2026-08-01; a further amendment was cancelled. Pacific VAR also resells to
Marlinspike Dental Group, which is unrelated to Marlin despite the name.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_marlin_001", "split": "heldout", "family": "contracts",
    "output_dir": "data/heldout/heldout_marlin_001",
    "title": "Marlin Health (held-out, contracts with direct and reseller paper)",
    "description": "Committed ACV split by direct vs reseller paper, replacement amendment, cancelled amendment, "
                   "parent signing for subsidiary, similar-name distractor sharing the reseller.",
}

ENTITIES = [
    ("E001", "Marlin Health Network", "company"),
    ("E002", "Marlin Clinics West LLC", "company"),
    ("E003", "Pacific Health VAR Inc.", "company"),
    ("E004", "MSA-MH-1 (Marlin Health Network direct)", "agreement"),
    ("E005", "RA-PV-22 (Pacific VAR paper for Marlin Clinics West)", "agreement"),
    ("E006", "Marlinspike Dental Group", "company"),
    ("E007", "MSA-MD-4 (Marlinspike direct)", "agreement"),
    ("E008", "RA-PV-30 (Pacific VAR paper for Marlinspike)", "agreement"),
]


def _doc(i, rtype, ec, cp, agr, cents, signed, vf, vt, status="signed"):
    return dict(id=i, record_type=rtype, end_customer_id=ec, contracting_party_id=cp, agreement_id=agr,
                value_usd_cents=cents, status=status, created_date=signed, valid_from=vf, valid_to=vt)


RECORDS = [
    _doc("D001", "contract_version", "E001", "E001", "E004", 20000000, "2025-06-20", "2025-07-01", "2027-07-01"),
    _doc("D002", "amendment", "E002", "E001", "E004", 5000000, "2026-01-15", "2026-02-01", "2027-07-01"),
    _doc("D003", "contract_version", "E002", "E003", "E005", 9000000, "2025-10-01", "2025-11-01", "2026-11-01"),
    _doc("D004", "amendment", "E002", "E003", "E005", 10500000, "2026-07-20", "2026-08-01", "2026-11-01"),
    _doc("D005", "amendment", "E002", "E003", "E005", 2000000, "2026-06-01", "2026-07-01", "2026-11-01", status="cancelled"),
    _doc("D006", "contract_version", "E006", "E006", "E007", 7000000, "2025-09-10", "2025-10-01", "2027-10-01"),
    _doc("D007", "contract_version", "E006", "E003", "E008", 3000000, "2026-03-05", "2026-04-01", "2027-04-01"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E003", "reseller_for", "E002", None, None),
    ("E003", "reseller_for", "E006", None, None),
    ("D004", "supersedes", "D003", "2026-08-01", None),
]

ALLOWED_RECORD_TYPES = ["contract_version", "amendment"]


def _doc_v(rid, title, created_at, text, agr, bill_to, deploy, status, cents, vf, vt, rtype="order_form", **extra):
    return V(rid, rtype, title, created_at, text, agreement=agr, bill_to=bill_to, end_customer=deploy,
             status=status, annual_value_usd_cents=cents, effective_from=vf, effective_to=vt, **extra)


VISIBLE = [
    V("crm:acct_mhn", "account", "Marlin Health Network", "2025-05-01T09:00:00Z", "Hospital network, Portland OR.",
      account_name="Marlin Health Network", parent_account=None, owner="Rosa Lindqvist"),
    V("crm:acct_mcw", "account", "Marlin Clinics West", "2025-05-01T09:05:00Z", "Outpatient clinics.",
      account_name="Marlin Clinics West", parent_account="crm:acct_mhn", owner="Rosa Lindqvist"),
    V("crm:acct_pvr", "account", "Pacific Health VAR", "2024-11-01T09:00:00Z", "Value-added reseller, healthcare.",
      account_name="Pacific Health VAR", account_type="partner", parent_account=None, owner="Dev Malhotra"),
    V("crm:acct_msd", "account", "Marlinspike Dental", "2025-08-20T09:00:00Z", "Dental practice group, San Diego.",
      account_name="Marlinspike Dental", parent_account=None, owner="Dev Malhotra"),
    V("slack:msg_m1", "message", "#healthcare", "2026-07-21T10:00:00Z",
      "Pacific VAR sent the signed restated order for Marlin Clinics West: replaces the original reseller order "
      "in full from Aug 1.", channel="#healthcare", author="Dev Malhotra",
      references=["finance:doc_pv22_a1", "finance:doc_pv22_v1"]),
    V("slack:msg_m2", "message", "#healthcare", "2026-06-20T15:00:00Z",
      "The extra-seats amendment on the Pacific VAR paper for Clinics West got cancelled before it started.",
      channel="#healthcare", author="Dev Malhotra", references=["finance:doc_pv22_a2"]),
    V("slack:msg_m3", "message", "#healthcare", "2026-03-06T09:00:00Z",
      "Marlinspike Dental is not part of Marlin Health. Separate dental group; Pacific VAR resells to them too.",
      channel="#healthcare", author="Rosa Lindqvist", references=["crm:acct_msd"]),
    V("finance:le_m1", "legal_entity", "Marlin Health Network", "2025-05-02T09:00:00Z",
      legal_name="Marlin Health Network", crm_account="crm:acct_mhn"),
    V("finance:le_m2", "legal_entity", "Marlin Clinics West LLC", "2025-05-02T09:00:00Z",
      legal_name="Marlin Clinics West LLC", crm_account="crm:acct_mcw"),
    V("finance:le_m3", "legal_entity", "Pacific Health VAR Inc.", "2024-11-02T09:00:00Z",
      legal_name="Pacific Health VAR Inc.", crm_account="crm:acct_pvr"),
    V("finance:le_m6", "legal_entity", "Marlinspike Dental Group", "2025-08-21T09:00:00Z",
      legal_name="Marlinspike Dental Group", crm_account="crm:acct_msd"),
    V("finance:own_m1", "ownership_register", "Marlin Health Network - subsidiaries", "2025-05-02T10:00:00Z",
      "Marlin Health Network (finance:le_m1) owns 100% of Marlin Clinics West LLC (finance:le_m2). It has no other "
      "subsidiaries.", parent="finance:le_m1", subsidiaries=["finance:le_m2"],
      references=["finance:le_m1", "finance:le_m2"]),
    V("finance:rsl_m1", "reseller_agreement", "Pacific Health VAR - authorised reseller", "2024-11-02T10:00:00Z",
      "Pacific Health VAR Inc. (finance:le_m3) is an authorised reseller to Marlin Clinics West LLC (finance:le_m2) "
      "and Marlinspike Dental Group (finance:le_m6).", reseller="finance:le_m3",
      registered_end_customers=["finance:le_m2", "finance:le_m6"],
      references=["finance:le_m3", "finance:le_m2", "finance:le_m6"]),
    V("finance:agr_mh1", "agreement", "MSA-MH-1", "2025-06-20T12:00:00Z", "Direct MSA.", bill_to="finance:le_m1"),
    V("finance:agr_pv22", "agreement", "RA-PV-22", "2025-10-01T12:00:00Z", "Reseller paper for Marlin Clinics West.",
      bill_to="finance:le_m3", end_customer="finance:le_m2"),
    V("finance:agr_md4", "agreement", "MSA-MD-4", "2025-09-10T12:00:00Z", "Direct MSA.", bill_to="finance:le_m6"),
    V("finance:agr_pv30", "agreement", "RA-PV-30", "2026-03-05T12:00:00Z", "Reseller paper for Marlinspike Dental.",
      bill_to="finance:le_m3", end_customer="finance:le_m6"),
    _doc_v("finance:doc_mh1_v1", "MSA-MH-1 Order Form", "2025-06-20T12:30:00Z", "Signed.", "finance:agr_mh1",
           "finance:le_m1", "finance:le_m1", "signed", 20000000, "2025-07-01", "2027-07-01"),
    _doc_v("finance:doc_mh1_a1", "MSA-MH-1 Amendment 1 - Clinics West Rollout", "2026-01-15T12:30:00Z",
           "Incremental: adds Marlin Clinics West sites, signed and billed to Marlin Health Network.", "finance:agr_mh1",
           "finance:le_m1", "finance:le_m2", "signed", 5000000, "2026-02-01", "2027-07-01", rtype="amendment",
           amendment_kind="incremental", replaces=None),
    _doc_v("finance:doc_pv22_v1", "RA-PV-22 Reseller Order", "2025-10-01T12:30:00Z", "Signed.", "finance:agr_pv22",
           "finance:le_m3", "finance:le_m2", "signed", 9000000, "2025-11-01", "2026-11-01"),
    _doc_v("finance:doc_pv22_a1", "RA-PV-22 Amendment 1 - Restated Reseller Order", "2026-07-20T12:30:00Z",
           "Replaces the RA-PV-22 Reseller Order (finance:doc_pv22_v1) in its entirety from the effective date. Signed.",
           "finance:agr_pv22", "finance:le_m3", "finance:le_m2", "signed", 10500000, "2026-08-01", "2026-11-01",
           rtype="amendment", amendment_kind="replacement", replaces="finance:doc_pv22_v1"),
    _doc_v("finance:doc_pv22_a2", "RA-PV-22 Amendment 2 - Extra Seats", "2026-06-01T12:30:00Z", "Cancelled before start.",
           "finance:agr_pv22", "finance:le_m3", "finance:le_m2", "cancelled", 2000000, "2026-07-01", "2026-11-01",
           rtype="amendment", amendment_kind="incremental", replaces=None),
    _doc_v("finance:doc_md4_v1", "MSA-MD-4 Order Form", "2025-09-10T12:30:00Z", "Signed.", "finance:agr_md4",
           "finance:le_m6", "finance:le_m6", "signed", 7000000, "2025-10-01", "2027-10-01"),
    _doc_v("finance:doc_pv30_v1", "RA-PV-30 Reseller Order", "2026-03-05T12:30:00Z", "Signed.", "finance:agr_pv30",
           "finance:le_m3", "finance:le_m6", "signed", 3000000, "2026-04-01", "2027-04-01"),
]

ID_MAP = {
    "crm:acct_mhn": "E001", "crm:acct_mcw": "E002", "crm:acct_pvr": "E003", "crm:acct_msd": "E006",
    "finance:le_m1": "E001", "finance:le_m2": "E002", "finance:le_m3": "E003", "finance:le_m6": "E006",
    "finance:agr_mh1": "E004", "finance:agr_pv22": "E005", "finance:agr_md4": "E007", "finance:agr_pv30": "E008",
    "finance:doc_mh1_v1": "D001", "finance:doc_mh1_a1": "D002", "finance:doc_pv22_v1": "D003",
    "finance:doc_pv22_a1": "D004", "finance:doc_pv22_a2": "D005", "finance:doc_md4_v1": "D006",
    "finance:doc_pv30_v1": "D007",
}

_REPORTING = "2026-10-01"
_COMMON = ("Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date "
           "2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment "
           "replaces the document it names from and including its own effective date; an incremental amendment adds "
           "to it. Cancelled or draft documents do not count. 'Marlin group' means Marlin Health Network and every "
           "company it owns on the reporting date. The end customer is the company where the service is used; the "
           "contracting party is the company billed (bill_to). Direct paper: the contracting party is a Marlin group "
           "company. Reseller paper: the contracting party is an outside authorised reseller for that end customer. "
           "Count each document once. Amounts in USD cents.")
_RULE = {"record_types": ["contract_version", "amendment"], "status_in": ["signed"]}
_ACTIVE = [{"active_on": "reporting_date"}, {"not": {"superseded_on": "reporting_date"}}]
_EC = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}

R_OWN = {"requirement_id": "R1", "description": "Marlin Health Network owns Marlin Clinics West",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_SUP = {"requirement_id": "R2", "description": "Restated reseller order supersedes the original from 2026-08-01",
         "alternatives": [[("D004", "supersedes", "D003", None, None)]]}
R_D002 = {"requirement_id": "R3", "description": "Clinics West is end customer and the parent contracting party of the rollout amendment",
          "alternatives": [[("E002", "end_customer_of", "D002", None, None), ("E001", "contracting_party_of", "D002", None, None)]]}
R_D004 = {"requirement_id": "R4", "description": "Clinics West is end customer and Pacific VAR contracting party of the restated order",
          "alternatives": [[("E002", "end_customer_of", "D004", None, None), ("E003", "contracting_party_of", "D004", None, None)]]}
R_RSL = {"requirement_id": "R5", "description": "Pacific VAR resells to Marlin Clinics West",
         "alternatives": [[("E003", "reseller_for", "E002", None, None)]]}

_DOCS = ["finance:doc_mh1_v1", "finance:doc_mh1_a1", "finance:doc_pv22_v1", "finance:doc_pv22_a1",
         "finance:doc_pv22_a2", "finance:doc_md4_v1", "finance:doc_pv30_v1"]
EV = _DOCS + ["finance:own_m1", "finance:rsl_m1"]

TASKS = [
    dict(suffix="t01", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Marlin group's END-CUSTOMER committed ACV as of 2026-10-01: every committed document whose "
                   "end customer is a Marlin group company, on direct or reseller paper. " + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_EC] + _ACTIVE}},
         hand_expected=["D001", "D002", "D004"], hand_total_usd_cents=35500000,
         required_relationship_groups=[R_OWN, R_SUP, R_D002, R_D004],
         sufficient_evidence_sets=[EV, _DOCS + ["finance:own_m1", "slack:msg_m1"]],
         rationale="Direct order form 20.0M + parent-signed Clinics West amendment 5.0M + restated reseller order 10.5M "
                   "(replaced the 9.0M original from 2026-08-01). Cancelled amendment and Marlinspike documents excluded."),
    dict(suffix="t02", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Marlin group's DIRECT-PAPER committed ACV as of 2026-10-01: committed documents whose end "
                   "customer is a Marlin group company AND whose contracting party is a Marlin group company. " + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_EC, {"channel": {"kind": "direct", "anchor": "E001", "as_of": "reporting_date"}}] + _ACTIVE}},
         hand_expected=["D001", "D002"], hand_total_usd_cents=25000000,
         required_relationship_groups=[R_OWN, R_D002, R_D004],
         sufficient_evidence_sets=[EV],
         rationale="The Clinics West rollout amendment is direct paper (billed to the parent). The Pacific VAR order exits."),
    dict(suffix="t03", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Marlin group's RESELLER-PAPER committed ACV as of 2026-10-01: committed documents whose end "
                   "customer is a Marlin group company and whose contracting party is an outside authorised reseller for "
                   "that end customer. " + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_EC, {"channel": {"kind": "indirect", "anchor": "E001", "as_of": "reporting_date"}}] + _ACTIVE}},
         hand_expected=["D004"], hand_total_usd_cents=10500000,
         required_relationship_groups=[R_OWN, R_SUP, R_D004, R_RSL],
         sufficient_evidence_sets=[EV],
         rationale="Only the restated Pacific VAR order for Clinics West. The Pacific VAR order for Marlinspike is for an "
                   "unrelated company; the original order is superseded; the extra-seats amendment is cancelled."),
]
