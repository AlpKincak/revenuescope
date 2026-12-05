"""DATA-03 held-out world — Family II (temporal) over committed contracts. PRIVATE: contains hand answers.

Ridgeway Logistics acquires Fennel Freight effective 2026-05-01 (inclusive). Fennel Freight owns Fennel Cold Chain
(multi-hop). Fennel Freight's original order form is replaced by a replacement amendment (effective 2026-06-01,
signed after the acquisition) and has an incremental add-on signed BEFORE the acquisition. Fennel Cold Chain signed
an order form exactly on the acquisition date (inclusive boundary) and has an expired order form. Fennel & Co
Brokerage is unrelated. Attribution basis: current ownership vs ownership on the document's signature date.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "heldout_ridgeway_001", "split": "heldout", "family": "temporal",
    "output_dir": "data/heldout/heldout_ridgeway_001",
    "title": "Ridgeway Logistics (held-out, temporal over contracts)",
    "description": "Acquisition boundary applied to committed ACV with replacement/incremental amendments and multi-hop.",
}

ENTITIES = [
    ("E001", "Ridgeway Logistics Inc.", "company"),
    ("E002", "Ridgeway Warehousing LLC", "company"),
    ("E003", "Fennel Freight Inc.", "company"),
    ("E004", "Fennel Cold Chain LLC", "company"),
    ("E005", "Fennel & Co Brokerage LLC", "company"),
    ("E006", "MSA-RW-01 (Ridgeway Warehousing)", "agreement"),
    ("E007", "MSA-FF-09 (Fennel Freight)", "agreement"),
    ("E008", "MSA-FCC-03 (Fennel Cold Chain)", "agreement"),
    ("E009", "MSA-FB-12 (Fennel & Co Brokerage)", "agreement"),
]


def _doc(i, rtype, cust, agr, cents, signed, vf, vt, status="signed"):
    return dict(id=i, record_type=rtype, end_customer_id=cust, contracting_party_id=cust, agreement_id=agr,
                value_usd_cents=cents, status=status, created_date=signed, valid_from=vf, valid_to=vt)


RECORDS = [
    _doc("D001", "contract_version", "E002", "E006", 8000000, "2025-12-01", "2026-01-01", "2027-01-01"),
    _doc("D002", "contract_version", "E003", "E007", 12000000, "2025-11-15", "2025-12-01", "2026-12-01"),
    _doc("D003", "amendment", "E003", "E007", 14000000, "2026-05-20", "2026-06-01", "2026-12-01"),
    _doc("D004", "amendment", "E003", "E007", 2500000, "2026-04-10", "2026-04-15", "2026-12-01"),
    _doc("D005", "contract_version", "E004", "E008", 5000000, "2026-05-01", "2026-05-15", "2027-05-15"),
    _doc("D006", "contract_version", "E004", "E008", 3000000, "2025-03-01", "2025-04-01", "2026-04-01"),
    _doc("D007", "contract_version", "E005", "E009", 6000000, "2026-02-01", "2026-03-01", "2027-03-01"),
    _doc("D008", "amendment", "E002", "E006", 1000000, "2026-09-20", "2026-11-01", "2027-01-01", status="draft"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("E001", "owns", "E003", "2026-05-01", None),
    ("E003", "owns", "E004", None, None),
    ("D003", "supersedes", "D002", "2026-06-01", None),
]

ALLOWED_RECORD_TYPES = ["contract_version", "amendment"]


def _of(rid, title, created_at, text, agr, cust, status, cents, signed, vf, vt, **extra):
    return V(rid, extra.pop("record_type", "order_form"), title, created_at, text, agreement=agr, customer=cust,
             status=status, annual_value_usd_cents=cents, signed_date=signed, effective_from=vf, effective_to=vt, **extra)


VISIBLE = [
    V("crm:acct_rwl", "account", "Ridgeway Logistics", "2025-06-01T09:00:00Z", "3PL group, Memphis.",
      account_name="Ridgeway Logistics", parent_account=None, owner="Mia Torres"),
    V("crm:acct_rwh", "account", "Ridgeway Warehousing", "2025-06-01T09:05:00Z", "Warehousing subsidiary.",
      account_name="Ridgeway Warehousing", parent_account="crm:acct_rwl", owner="Mia Torres"),
    V("crm:acct_ffi", "account", "Fennel Freight", "2025-10-20T09:00:00Z", "Trucking, Kansas City.",
      account_name="Fennel Freight", parent_account="crm:acct_rwl", owner="Jonah Reyes"),
    V("crm:acct_fcc", "account", "Fennel Cold Chain", "2025-02-15T09:00:00Z", "Refrigerated transport.",
      account_name="Fennel Cold Chain", parent_account=None, owner="Jonah Reyes"),
    V("crm:acct_fcb", "account", "Fennel & Co Brokerage", "2026-01-12T09:00:00Z", "Freight brokerage, Omaha.",
      account_name="Fennel & Co Brokerage", parent_account=None, owner="Mia Torres"),
    V("slack:msg_r1", "message", "#logistics-accounts", "2026-05-01T19:00:00Z",
      "Fennel Freight acquisition closed today (May 1). Fennel Freight and its cold chain sub are now part of "
      "Ridgeway.", channel="#logistics-accounts", author="Mia Torres", references=["crm:acct_ffi"]),
    V("slack:msg_r2", "message", "#logistics-accounts", "2026-05-21T10:00:00Z",
      "Fennel Freight signed Amendment 2: it restates their order form in full at 140k from June 1. The original "
      "order form stops counting from then. The route-planning add-on (Amendment 1) stays on top.",
      channel="#logistics-accounts", author="Jonah Reyes", references=["finance:fd_ff_a2", "finance:fd_ff_v1", "finance:fd_ff_a1"]),
    V("slack:msg_r3", "message", "#logistics-accounts", "2026-02-02T09:00:00Z",
      "Fennel & Co Brokerage is unrelated to Fennel Freight, just a similar name.",
      channel="#logistics-accounts", author="Mia Torres", references=["crm:acct_fcb"]),
    V("slack:msg_r4", "message", "#logistics-accounts", "2026-09-21T11:00:00Z",
      "Ridgeway Warehousing amendment for the new dock sensors is still a draft, not signed.",
      channel="#logistics-accounts", author="Mia Torres", references=["finance:fd_rw_a1"]),
    V("finance:le_r1", "legal_entity", "Ridgeway Logistics Inc.", "2025-06-02T09:00:00Z",
      legal_name="Ridgeway Logistics Inc.", crm_account="crm:acct_rwl"),
    V("finance:le_r2", "legal_entity", "Ridgeway Warehousing LLC", "2025-06-02T09:00:00Z",
      legal_name="Ridgeway Warehousing LLC", crm_account="crm:acct_rwh"),
    V("finance:le_r3", "legal_entity", "Fennel Freight Inc.", "2025-10-21T09:00:00Z",
      legal_name="Fennel Freight Inc.", crm_account="crm:acct_ffi"),
    V("finance:le_r4", "legal_entity", "Fennel Cold Chain LLC", "2025-02-16T09:00:00Z",
      legal_name="Fennel Cold Chain LLC", crm_account="crm:acct_fcc"),
    V("finance:le_r5", "legal_entity", "Fennel & Co Brokerage LLC", "2026-01-13T09:00:00Z",
      legal_name="Fennel & Co Brokerage LLC", crm_account="crm:acct_fcb"),
    V("finance:own_r1", "ownership_register", "Ridgeway Logistics - subsidiaries at 2026-01-01", "2026-01-02T09:00:00Z",
      "Ridgeway Logistics Inc. (finance:le_r1) owns 100% of Ridgeway Warehousing LLC (finance:le_r2) and has done so "
      "continuously since Ridgeway Warehousing was incorporated in 2019.",
      parent="finance:le_r1", subsidiaries=["finance:le_r2"], references=["finance:le_r1", "finance:le_r2"]),
    V("finance:own_r2", "ownership_register", "Fennel Freight Inc. - subsidiaries", "2025-10-21T10:00:00Z",
      "Fennel Freight Inc. (finance:le_r3) owns 100% of Fennel Cold Chain LLC (finance:le_r4).",
      parent="finance:le_r3", subsidiaries=["finance:le_r4"], references=["finance:le_r3", "finance:le_r4"]),
    V("finance:txn_r1", "corporate_transaction", "Acquisition of Fennel Freight Inc.", "2026-05-02T09:00:00Z",
      "Ridgeway Logistics Inc. (finance:le_r1) acquired 100% of Fennel Freight Inc. (finance:le_r3), including its "
      "subsidiaries. Completion date 2026-05-01; owned from and including the completion date.",
      transaction_type="acquisition", acquirer="finance:le_r1", target="finance:le_r3", effective_date="2026-05-01",
      references=["finance:le_r1", "finance:le_r3"]),
    V("finance:agr_rw", "agreement", "MSA-RW-01", "2025-12-01T12:00:00Z", customer="finance:le_r2"),
    V("finance:agr_ff", "agreement", "MSA-FF-09", "2025-11-15T12:00:00Z", customer="finance:le_r3"),
    V("finance:agr_fcc", "agreement", "MSA-FCC-03", "2025-03-01T12:00:00Z", customer="finance:le_r4"),
    V("finance:agr_fb", "agreement", "MSA-FB-12", "2026-02-01T12:00:00Z", customer="finance:le_r5"),
    _of("finance:fd_rw_v1", "MSA-RW-01 Order Form", "2025-12-01T12:30:00Z", "Signed.", "finance:agr_rw",
        "finance:le_r2", "signed", 8000000, "2025-12-01", "2026-01-01", "2027-01-01"),
    _of("finance:fd_ff_v1", "MSA-FF-09 Order Form", "2025-11-15T12:30:00Z", "Signed.", "finance:agr_ff",
        "finance:le_r3", "signed", 12000000, "2025-11-15", "2025-12-01", "2026-12-01"),
    _of("finance:fd_ff_a1", "MSA-FF-09 Amendment 1 - Route Planning Add-on", "2026-04-10T12:30:00Z",
        "Incremental add-on; all other terms unchanged. Signed.", "finance:agr_ff", "finance:le_r3", "signed",
        2500000, "2026-04-10", "2026-04-15", "2026-12-01", record_type="amendment", amendment_kind="incremental",
        replaces=None),
    _of("finance:fd_ff_a2", "MSA-FF-09 Amendment 2 - Restated Order Form", "2026-05-20T12:30:00Z",
        "Replaces the MSA-FF-09 Order Form (finance:fd_ff_v1) in its entirety from the effective date; does not "
        "affect Amendment 1. Signed.", "finance:agr_ff", "finance:le_r3", "signed", 14000000, "2026-05-20",
        "2026-06-01", "2026-12-01", record_type="amendment", amendment_kind="replacement",
        replaces="finance:fd_ff_v1"),
    _of("finance:fd_fcc_v2", "MSA-FCC-03 Order Form 2026-27", "2026-05-01T15:00:00Z", "Signed.", "finance:agr_fcc",
        "finance:le_r4", "signed", 5000000, "2026-05-01", "2026-05-15", "2027-05-15"),
    _of("finance:fd_fcc_v1", "MSA-FCC-03 Order Form 2025-26", "2025-03-01T12:30:00Z", "Signed. Expired.",
        "finance:agr_fcc", "finance:le_r4", "signed", 3000000, "2025-03-01", "2025-04-01", "2026-04-01"),
    _of("finance:fd_fb_v1", "MSA-FB-12 Order Form", "2026-02-01T12:30:00Z", "Signed.", "finance:agr_fb",
        "finance:le_r5", "signed", 6000000, "2026-02-01", "2026-03-01", "2027-03-01"),
    _of("finance:fd_rw_a1", "MSA-RW-01 Amendment 1 - Dock Sensors (DRAFT)", "2026-09-20T12:30:00Z", "Draft, not signed.",
        "finance:agr_rw", "finance:le_r2", "draft", 1000000, None, "2026-11-01", "2027-01-01",
        record_type="amendment", amendment_kind="incremental", replaces=None),
]

ID_MAP = {
    "crm:acct_rwl": "E001", "crm:acct_rwh": "E002", "crm:acct_ffi": "E003", "crm:acct_fcc": "E004",
    "crm:acct_fcb": "E005",
    **{f"finance:le_r{i}": f"E00{i}" for i in range(1, 6)},
    "finance:agr_rw": "E006", "finance:agr_ff": "E007", "finance:agr_fcc": "E008", "finance:agr_fb": "E009",
    "finance:fd_rw_v1": "D001", "finance:fd_ff_v1": "D002", "finance:fd_ff_a2": "D003", "finance:fd_ff_a1": "D004",
    "finance:fd_fcc_v2": "D005", "finance:fd_fcc_v1": "D006", "finance:fd_fb_v1": "D007", "finance:fd_rw_a1": "D008",
}

_REPORTING = "2026-10-01"
_COMMON = ("Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date "
           "2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment "
           "replaces the document it names from and including its own effective date; an incremental amendment "
           "adds to it. Drafts do not count. 'Ridgeway group' on a given date means Ridgeway Logistics Inc. and "
           "every company it owns directly or indirectly on that date; an acquired company (and its subsidiaries) "
           "is owned from and including the completion date. A signed document's creation date is its signed_date. Attribute each "
           "document to its customer. Count each "
           "document once. Amounts in USD cents.")
_RULE = {"record_types": ["contract_version", "amendment"], "status_in": ["signed"]}
_ACTIVE = [{"active_on": "reporting_date"}, {"not": {"superseded_on": "reporting_date"}}]
_CUR = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_AT = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "created_date"}}

R_RWH = {"requirement_id": "R1", "description": "Ridgeway owns Ridgeway Warehousing",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_FF_CUR = {"requirement_id": "R2", "description": "Ridgeway owns Fennel Freight on the reporting date",
            "alternatives": [[("E001", "owns", "E003", None, None)]]}
R_FF = {"requirement_id": "R2", "description": "Ridgeway owns Fennel Freight from 2026-05-01 (inclusive)",
        "alternatives": [[("E001", "owns", "E003", "2026-05-01", None)]]}
R_FCC = {"requirement_id": "R3", "description": "Fennel Cold Chain is in the group via Fennel Freight",
         "alternatives": [[("E003", "owns", "E004", None, None)], [("E001", "owns", "E004", None, None)]]}
R_SUP = {"requirement_id": "R4", "description": "Amendment 2 supersedes the Fennel Freight order form",
         "alternatives": [[("D003", "supersedes", "D002", None, None)]]}

_DOCS = ["finance:fd_rw_v1", "finance:fd_ff_v1", "finance:fd_ff_a1", "finance:fd_ff_a2", "finance:fd_fcc_v2",
         "finance:fd_fcc_v1", "finance:fd_fb_v1", "finance:fd_rw_a1"]
EV = _DOCS + ["finance:own_r1", "finance:own_r2", "finance:txn_r1"]
EV_SLACK = _DOCS + ["finance:own_r1", "finance:own_r2", "slack:msg_r1"]

TASKS = [
    dict(suffix="t01", difficulty=3, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Ridgeway group's committed ACV as of 2026-10-01 under CURRENT ownership: include a "
                   "document if its customer is a Ridgeway group company on the reporting date. " + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_CUR] + _ACTIVE}},
         hand_expected=["D001", "D003", "D004", "D005"], hand_total_usd_cents=29500000,
         required_relationship_groups=[R_RWH, R_FF_CUR, R_FCC, R_SUP],
         sufficient_evidence_sets=[EV, EV_SLACK],
         rationale="Warehousing 8.0M; Fennel Freight Amendment 2 (14.0M, replaced the 12.0M order form) plus "
                   "Amendment 1 add-on 2.5M; Fennel Cold Chain 2026-27 order form 5.0M. The 2025-26 cold chain order "
                   "form expired; Fennel & Co is unrelated; the Warehousing amendment is a draft."),
    dict(suffix="t02", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="at_creation",
         objective="Report the Ridgeway group's committed ACV as of 2026-10-01 under OWNERSHIP AT SIGNATURE: include a "
                   "document only if its customer was a Ridgeway group company on the document's signed_date. "
                   + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_AT] + _ACTIVE}},
         hand_expected=["D001", "D003", "D005"], hand_total_usd_cents=27000000,
         required_relationship_groups=[R_RWH, R_FF, R_FCC, R_SUP],
         sufficient_evidence_sets=[EV],
         rationale="Amendment 1 (signed 2026-04-10) predates the 2026-05-01 completion: out. The cold chain order form "
                   "signed on 2026-05-01 is in (inclusive, owned via Fennel Freight). Amendment 2 signed 2026-05-20: in."),
    dict(suffix="t03", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report Ridgeway's ACQUIRED committed ACV as of 2026-10-01: documents in effect on the reporting date "
                   "whose customer is a Ridgeway group company on the reporting date BUT was not a Ridgeway group "
                   "company on the document's signed_date. " + _COMMON,
         rule_spec={**_RULE, "predicate": {"all": [_CUR, {"not": _AT}] + _ACTIVE}},
         hand_expected=["D004"], hand_total_usd_cents=2500000,
         required_relationship_groups=[R_FF],
         sufficient_evidence_sets=[EV],
         rationale="Only the route-planning add-on was signed before the acquisition and is still in effect. The "
                   "original Fennel Freight order form was also signed pre-acquisition but was replaced on 2026-06-01."),
]
