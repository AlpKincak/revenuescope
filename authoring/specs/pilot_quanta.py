"""DATA-01 pilot world 3 — Family III (contracts). PRIVATE: contains hand answers.

Quanta Freight Inc. (owns Quanta Freight Canada ULC). Agreement MSA-2024-118 (US): order form v1, a
replacement Amendment 1 (effective 2026-03-01, supersedes v1), an incremental Amendment 2 add-on (from
2026-07-01), and a signed replacement Amendment 3 effective only from 2026-11-01 (after the reporting date).
Agreement MSA-2025-031 (Canada): one active order form. Open renewals for both agreements, including a
duplicate CRM renewal record. Quantum Freightworks LLC is an unrelated similarly named customer.
"""


def V(record_id, record_type, title, created_at, text="", **fields):
    return dict(record_id=record_id, record_type=record_type, title=title, text=text, fields=fields,
                created_at=created_at)


ENV = {
    "environment_id": "pilot_quanta_001", "split": "pilot", "family": "contracts",
    "output_dir": "data/pilot/pilot_quanta_001",
    "title": "Quanta Freight (pilot, contracts)",
    "description": "Replacement vs incremental amendments, future-dated amendment, renewals, duplicate references.",
}

ENTITIES = [
    ("E001", "Quanta Freight Inc.", "company"),
    ("E002", "Quanta Freight Canada ULC", "company"),
    ("E003", "MSA-2024-118 (Quanta Freight Inc.)", "agreement"),
    ("E004", "MSA-2025-031 (Quanta Freight Canada ULC)", "agreement"),
    ("E005", "Quantum Freightworks LLC", "company"),
    ("E006", "MSA-2025-077 (Quantum Freightworks LLC)", "agreement"),
]

_Q = dict(end_customer_id="E001", contracting_party_id="E001", agreement_id="E003")
RECORDS = [
    dict(id="D001", record_type="contract_version", **_Q, value_usd_cents=18000000, status="signed",
         created_date="2024-12-10", valid_from="2025-01-01", valid_to="2027-01-01"),
    dict(id="D002", record_type="amendment", **_Q, value_usd_cents=21000000, status="signed",
         created_date="2026-02-20", valid_from="2026-03-01", valid_to="2027-01-01"),
    dict(id="D003", record_type="amendment", **_Q, value_usd_cents=3500000, status="signed",
         created_date="2026-06-18", valid_from="2026-07-01", valid_to="2027-01-01"),
    dict(id="D004", record_type="renewal", **_Q, value_usd_cents=25000000, status="open",
         created_date="2026-08-15", valid_from="2027-01-01", valid_to="2028-01-01"),
    dict(id="D005", record_type="contract_version", end_customer_id="E002", contracting_party_id="E002",
         agreement_id="E004", value_usd_cents=6000000, status="signed", created_date="2025-11-20",
         valid_from="2025-12-01", valid_to="2026-12-01"),
    dict(id="D006", record_type="renewal", end_customer_id="E002", contracting_party_id="E002",
         agreement_id="E004", value_usd_cents=6500000, status="open", created_date="2026-09-10",
         valid_from="2026-12-01", valid_to="2027-12-01"),
    dict(id="D007", record_type="contract_version", end_customer_id="E005", contracting_party_id="E005",
         agreement_id="E006", value_usd_cents=9000000, status="signed", created_date="2025-05-01",
         valid_from="2025-06-01", valid_to="2027-06-01"),
    dict(id="D008", record_type="amendment", **_Q, value_usd_cents=24000000, status="signed",
         created_date="2026-09-25", valid_from="2026-11-01", valid_to="2027-01-01"),
    dict(id="D009", record_type="renewal", end_customer_id="E005", contracting_party_id="E005",
         agreement_id="E006", value_usd_cents=9500000, status="open", created_date="2026-09-15",
         valid_from="2027-06-01", valid_to="2028-06-01"),
]

RELATIONSHIPS = [
    ("E001", "owns", "E002", None, None),
    ("D002", "supersedes", "D001", "2026-03-01", None),
    ("D008", "supersedes", "D002", "2026-11-01", None),
]

ALLOWED_RECORD_TYPES = ["contract_version", "amendment", "renewal"]

VISIBLE = [
    V("crm:acct_qf", "account", "Quanta Freight", "2024-11-01T09:00:00Z", "Freight carrier, Chicago.",
      account_name="Quanta Freight", parent_account=None, owner="Nadia Brooks"),
    V("crm:acct_qfc", "account", "Quanta Freight Canada", "2025-10-15T09:00:00Z", "Canadian operations, Toronto.",
      account_name="Quanta Freight Canada", parent_account=None, owner="Luis Ortega"),
    V("crm:acct_qfw", "account", "Quantum Freightworks", "2025-04-10T09:00:00Z", "Freight brokerage, Columbus OH.",
      account_name="Quantum Freightworks", parent_account=None, owner="Nadia Brooks"),
    V("crm:opp_q2027", "renewal_opportunity", "Quanta Freight - 2027 Renewal (MSA-2024-118)", "2026-08-15T10:00:00Z",
      "Renewal of the US subscription for calendar 2027.", account="crm:acct_qf", status="open",
      acv_usd_cents=25000000, agreement_ref="finance:msa_118", term_start="2027-01-01"),
    V("crm:opp_q2027b", "renewal_opportunity", "Quanta 2027 renewal", "2026-08-16T08:00:00Z",
      "Created by mistake during import - same renewal as crm:opp_q2027.", account="crm:acct_qf", status="open",
      acv_usd_cents=25000000, agreement_ref="finance:msa_118", term_start="2027-01-01",
      references=["crm:opp_q2027"]),
    V("crm:opp_qc2027", "renewal_opportunity", "Quanta Freight Canada - Renewal Dec 2026", "2026-09-10T15:00:00Z",
      "Renewal of the Canadian order form.", account="crm:acct_qfc", status="open", acv_usd_cents=6500000,
      agreement_ref="finance:msa_031", term_start="2026-12-01"),
    V("crm:opp_qw2027", "renewal_opportunity", "Quantum Freightworks - Renewal 2027", "2026-09-15T11:00:00Z",
      account="crm:acct_qfw", status="open", acv_usd_cents=9500000, agreement_ref="finance:msa_077",
      term_start="2027-06-01"),
    V("slack:msg_801", "message", "#rev-ops", "2026-03-02T09:00:00Z",
      "FYI Amendment 1 on the Quanta US MSA restated the whole order form effective March 1. The v1 order form "
      "numbers are dead - Amendment 1 replaces it in full.", channel="#rev-ops", author="Nadia Brooks",
      references=["finance:ctr_118_a1", "finance:ctr_118_v1"]),
    V("slack:msg_802", "message", "#rev-ops", "2026-06-19T14:00:00Z",
      "Quanta signed the telematics add-on (Amendment 2). It sits on top of the base subscription, nothing "
      "else changes.", channel="#rev-ops", author="Nadia Brooks", references=["finance:ctr_118_a2"]),
    V("slack:msg_803", "message", "#rev-ops", "2026-09-26T16:30:00Z",
      "Amendment 3 is signed! New pricing for Quanta US kicks in November 1 and replaces Amendment 1's base "
      "pricing. Telematics add-on unaffected.", channel="#rev-ops", author="Nadia Brooks",
      references=["finance:ctr_118_a3"]),
    V("slack:msg_804", "message", "#rev-ops", "2026-08-16T09:15:00Z",
      "Duplicate renewal opp crm:opp_q2027b got created by the import job. It is the same renewal as "
      "crm:opp_q2027, please don't double count.", channel="#rev-ops", author="Luis Ortega",
      references=["crm:opp_q2027", "crm:opp_q2027b"]),
    V("slack:msg_805", "message", "#rev-ops", "2026-05-12T10:00:00Z",
      "Quantum Freightworks is NOT Quanta Freight. Separate brokerage in Ohio, no corporate relationship.",
      channel="#rev-ops", author="Nadia Brooks", references=["crm:acct_qfw"]),
    V("finance:cust_qf", "legal_entity", "Quanta Freight Inc.", "2024-11-02T09:00:00Z",
      legal_name="Quanta Freight Inc.", crm_account="crm:acct_qf"),
    V("finance:cust_qfc", "legal_entity", "Quanta Freight Canada ULC", "2025-10-16T09:00:00Z",
      legal_name="Quanta Freight Canada ULC", crm_account="crm:acct_qfc"),
    V("finance:cust_qfw", "legal_entity", "Quantum Freightworks LLC", "2025-04-11T09:00:00Z",
      legal_name="Quantum Freightworks LLC", crm_account="crm:acct_qfw"),
    V("finance:own_qf", "ownership_register", "Quanta Freight Inc. - subsidiaries", "2025-10-16T09:30:00Z",
      "Quanta Freight Canada ULC (finance:cust_qfc) is a wholly owned subsidiary of Quanta Freight Inc. "
      "(finance:cust_qf).", parent="finance:cust_qf", subsidiaries=["finance:cust_qfc"],
      references=["finance:cust_qf", "finance:cust_qfc"]),
    V("finance:msa_118", "agreement", "MSA-2024-118", "2024-12-10T12:00:00Z",
      "Master subscription agreement with Quanta Freight Inc.", customer="finance:cust_qf"),
    V("finance:msa_031", "agreement", "MSA-2025-031", "2025-11-20T12:00:00Z",
      "Master subscription agreement with Quanta Freight Canada ULC.", customer="finance:cust_qfc"),
    V("finance:msa_077", "agreement", "MSA-2025-077", "2025-05-01T12:00:00Z",
      "Master subscription agreement with Quantum Freightworks LLC.", customer="finance:cust_qfw"),
    V("finance:ctr_118_v1", "order_form", "MSA-2024-118 Order Form v1", "2024-12-10T12:30:00Z",
      "Base subscription. Signed.", agreement="finance:msa_118", customer="finance:cust_qf", status="signed",
      annual_value_usd_cents=18000000, effective_from="2025-01-01", effective_to="2027-01-01"),
    V("finance:ctr_118_a1", "amendment", "MSA-2024-118 Amendment 1 - Restated Order Form", "2026-02-20T12:00:00Z",
      "Replaces Order Form v1 (finance:ctr_118_v1) in its entirety from the effective date. Signed.",
      agreement="finance:msa_118", customer="finance:cust_qf", status="signed", amendment_kind="replacement",
      replaces="finance:ctr_118_v1", annual_value_usd_cents=21000000, effective_from="2026-03-01",
      effective_to="2027-01-01"),
    V("finance:ctr_118_a2", "amendment", "MSA-2024-118 Amendment 2 - Telematics Add-on", "2026-06-18T12:00:00Z",
      "Incremental add-on. All other terms unchanged. Signed.", agreement="finance:msa_118",
      customer="finance:cust_qf", status="signed", amendment_kind="incremental", replaces=None,
      annual_value_usd_cents=3500000, effective_from="2026-07-01", effective_to="2027-01-01"),
    V("finance:ctr_118_a3", "amendment", "MSA-2024-118 Amendment 3 - Restated Pricing", "2026-09-25T12:00:00Z",
      "Replaces Amendment 1 (finance:ctr_118_a1) in its entirety from the effective date. Does not affect "
      "Amendment 2. Signed.", agreement="finance:msa_118", customer="finance:cust_qf", status="signed",
      amendment_kind="replacement", replaces="finance:ctr_118_a1", annual_value_usd_cents=24000000,
      effective_from="2026-11-01", effective_to="2027-01-01"),
    V("finance:ctr_031_v1", "order_form", "MSA-2025-031 Order Form v1", "2025-11-20T12:30:00Z",
      "Canadian subscription. Signed.", agreement="finance:msa_031", customer="finance:cust_qfc",
      status="signed", annual_value_usd_cents=6000000, effective_from="2025-12-01", effective_to="2026-12-01"),
    V("finance:ctr_077_v1", "order_form", "MSA-2025-077 Order Form v1", "2025-05-01T12:30:00Z",
      "Signed.", agreement="finance:msa_077", customer="finance:cust_qfw", status="signed",
      annual_value_usd_cents=9000000, effective_from="2025-06-01", effective_to="2027-06-01"),
]

ID_MAP = {
    "crm:acct_qf": "E001", "crm:acct_qfc": "E002", "crm:acct_qfw": "E005",
    "finance:cust_qf": "E001", "finance:cust_qfc": "E002", "finance:cust_qfw": "E005",
    "finance:msa_118": "E003", "finance:msa_031": "E004", "finance:msa_077": "E006",
    "finance:ctr_118_v1": "D001", "finance:ctr_118_a1": "D002", "finance:ctr_118_a2": "D003",
    "crm:opp_q2027": "D004", "crm:opp_q2027b": "D004", "finance:ctr_031_v1": "D005", "crm:opp_qc2027": "D006",
    "finance:ctr_077_v1": "D007", "finance:ctr_118_a3": "D008", "crm:opp_qw2027": "D009",
}

_REPORTING = "2026-10-01"
_GROUP = ("'Quanta Freight group' means Quanta Freight Inc. and every company it owns on the reporting date. "
          "Count each underlying record once even if several systems reference it. Amounts in USD cents.")
_COMMITTED = ("Committed ACV = the annual value of signed order forms and signed amendments that are in effect on "
              "the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A "
              "replacement amendment replaces the document it names from its own effective date, so the replaced "
              "document no longer counts from that date; an incremental amendment adds to what it amends. Signed "
              "documents that are not yet effective do not count. Renewal opportunities are not committed ACV. ")
_GROUP_SCOPE = {"in_scope": {"anchor": "E001", "role": "end_customer", "as_of": "reporting_date"}}
_COMMITTED_RULE = {"record_types": ["contract_version", "amendment"], "status_in": ["signed"],
                   "predicate": {"all": [_GROUP_SCOPE, {"active_on": "reporting_date"},
                                         {"not": {"superseded_on": "reporting_date"}}]}}

R_OWN = {"requirement_id": "R1", "description": "Quanta Freight owns Quanta Freight Canada",
         "alternatives": [[("E001", "owns", "E002", None, None)]]}
R_A1 = {"requirement_id": "R2", "description": "Amendment 1 supersedes Order Form v1",
        "alternatives": [[("D002", "supersedes", "D001", None, None)]]}
R_A3 = {"requirement_id": "R3", "description": "Amendment 3 supersedes Amendment 1 only from 2026-11-01",
        "alternatives": [[("D008", "supersedes", "D002", "2026-11-01", None)]]}
R_CA = {"requirement_id": "R4", "description": "Canadian order form belongs to Quanta Freight Canada",
        "alternatives": [[("E002", "end_customer_of", "D005", None, None)], [("E002", "contracting_party_of", "D005", None, None)]]}
R_CA_REN = {"requirement_id": "R5", "description": "Canadian renewal belongs to Quanta Freight Canada",
            "alternatives": [[("E002", "end_customer_of", "D006", None, None)], [("E002", "contracting_party_of", "D006", None, None)]]}
R_COV = {"requirement_id": "R6", "description": "Amendments 1 and 2 are covered by MSA-2024-118",
         "alternatives": [[("D002", "covered_by", "E003", None, None), ("D003", "covered_by", "E003", None, None)]]}

_CTRS = ["finance:ctr_118_v1", "finance:ctr_118_a1", "finance:ctr_118_a2", "finance:ctr_118_a3",
         "finance:ctr_031_v1", "finance:ctr_077_v1"]
_RENS = ["crm:opp_q2027", "crm:opp_q2027b", "crm:opp_qc2027", "crm:opp_qw2027"]

TASKS = [
    dict(suffix="t01", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Quanta Freight group's committed ACV as of 2026-10-01 across all of its agreements. "
                   + _COMMITTED + _GROUP,
         rule_spec=_COMMITTED_RULE,
         hand_expected=["D002", "D003", "D005"], hand_total_usd_cents=30500000,
         required_relationship_groups=[R_OWN, R_A1, R_A3, R_CA],
         optional_relationships=[("D002", "covered_by", "E003", None, None)],
         sufficient_evidence_sets=[_CTRS + _RENS + ["finance:own_qf"]],
         rationale="Amendment 1 (21.0M) replaced v1 from 2026-03-01; Amendment 2 adds 3.5M; Amendment 3 is signed "
                   "but not effective until 2026-11-01; Canadian order form 6.0M is active until 2026-12-01. "
                   "Quantum Freightworks is unrelated; renewals are not committed."),
    dict(suffix="t02", difficulty=3, metric="open_pipeline_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report the Quanta Freight group's open renewal pipeline as of 2026-10-01: the ACV of renewal "
                   "opportunities with status open, across all of the group's agreements. Exclude signed order forms "
                   "and amendments (those are committed, not pipeline). " + _GROUP,
         rule_spec={"record_types": ["renewal"], "status_in": ["open"], "predicate": _GROUP_SCOPE},
         hand_expected=["D004", "D006"], hand_total_usd_cents=31500000,
         required_relationship_groups=[R_OWN, R_CA_REN],
         sufficient_evidence_sets=[_RENS + ["finance:own_qf", "slack:msg_804"]],
         rationale="US 2027 renewal 25.0M (crm:opp_q2027b is a duplicate of crm:opp_q2027) plus Canadian renewal "
                   "6.5M. Quantum Freightworks renewal excluded."),
    dict(suffix="t03", difficulty=4, metric="committed_acv", reporting_date=_REPORTING, date_basis="current_as_of",
         objective="Report committed ACV as of 2026-10-01 under agreement MSA-2024-118 only (Quanta Freight Inc.'s "
                   "US master subscription agreement); exclude documents under any other agreement. " + _COMMITTED
                   + _GROUP,
         rule_spec={**_COMMITTED_RULE, "predicate": {"all": [_COMMITTED_RULE["predicate"], {"agreement_in": ["E003"]}]}},
         hand_expected=["D002", "D003"], hand_total_usd_cents=24500000,
         required_relationship_groups=[R_A1, R_A3, R_COV],
         sufficient_evidence_sets=[_CTRS],
         rationale="Same as t01 but the Canadian order form (MSA-2025-031) exits: Amendment 1 + Amendment 2."),
]
