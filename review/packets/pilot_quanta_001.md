# Review packet — pilot_quanta_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task pilot_quanta_001_t01

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report the Quanta Freight group's committed ACV as of 2026-10-01 across all of its agreements. Committed ACV = the annual value of signed order forms and signed amendments that are in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from its own effective date, so the replaced document no longer counts from that date; an incremental amendment adds to what it amends. Signed documents that are not yet effective do not count. Renewal opportunities are not committed ACV. 'Quanta Freight group' means Quanta Freight Inc. and every company it owns on the reporting date. Count each underlying record once even if several systems reference it. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_quanta_001_t02

- family: contracts | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report the Quanta Freight group's open renewal pipeline as of 2026-10-01: the ACV of renewal opportunities with status open, across all of the group's agreements. Exclude signed order forms and amendments (those are committed, not pipeline). 'Quanta Freight group' means Quanta Freight Inc. and every company it owns on the reporting date. Count each underlying record once even if several systems reference it. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_quanta_001_t03

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report committed ACV as of 2026-10-01 under agreement MSA-2024-118 only (Quanta Freight Inc.'s US master subscription agreement); exclude documents under any other agreement. Committed ACV = the annual value of signed order forms and signed amendments that are in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from its own effective date, so the replaced document no longer counts from that date; an incremental amendment adds to what it amends. Signed documents that are not yet effective do not count. Renewal opportunities are not committed ACV. 'Quanta Freight group' means Quanta Freight Inc. and every company it owns on the reporting date. Count each underlying record once even if several systems reference it. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_qf** [account] _Quanta Freight_ (2024-11-01T09:00:00Z) — Freight carrier, Chicago.  
  `{"account_name": "Quanta Freight", "owner": "Nadia Brooks", "parent_account": null}`
- **crm:acct_qfc** [account] _Quanta Freight Canada_ (2025-10-15T09:00:00Z) — Canadian operations, Toronto.  
  `{"account_name": "Quanta Freight Canada", "owner": "Luis Ortega", "parent_account": null}`
- **crm:acct_qfw** [account] _Quantum Freightworks_ (2025-04-10T09:00:00Z) — Freight brokerage, Columbus OH.  
  `{"account_name": "Quantum Freightworks", "owner": "Nadia Brooks", "parent_account": null}`
- **crm:opp_q2027** [renewal_opportunity] _Quanta Freight - 2027 Renewal (MSA-2024-118)_ (2026-08-15T10:00:00Z) — Renewal of the US subscription for calendar 2027.  
  `{"account": "crm:acct_qf", "acv_usd_cents": 25000000, "agreement_ref": "finance:msa_118", "status": "open", "term_start": "2027-01-01"}`
- **crm:opp_q2027b** [renewal_opportunity] _Quanta 2027 renewal_ (2026-08-16T08:00:00Z) — Created by mistake during import - same renewal as crm:opp_q2027.  
  `{"account": "crm:acct_qf", "acv_usd_cents": 25000000, "agreement_ref": "finance:msa_118", "references": ["crm:opp_q2027"], "status": "open", "term_start": "2027-01-01"}`
- **crm:opp_qc2027** [renewal_opportunity] _Quanta Freight Canada - Renewal Dec 2026_ (2026-09-10T15:00:00Z) — Renewal of the Canadian order form.  
  `{"account": "crm:acct_qfc", "acv_usd_cents": 6500000, "agreement_ref": "finance:msa_031", "status": "open", "term_start": "2026-12-01"}`
- **crm:opp_qw2027** [renewal_opportunity] _Quantum Freightworks - Renewal 2027_ (2026-09-15T11:00:00Z)  
  `{"account": "crm:acct_qfw", "acv_usd_cents": 9500000, "agreement_ref": "finance:msa_077", "status": "open", "term_start": "2027-06-01"}`

## SLACK records

- **slack:msg_801** [message] _#rev-ops_ (2026-03-02T09:00:00Z) — FYI Amendment 1 on the Quanta US MSA restated the whole order form effective March 1. The v1 order form numbers are dead - Amendment 1 replaces it in full.  
  `{"author": "Nadia Brooks", "channel": "#rev-ops", "references": ["finance:ctr_118_a1", "finance:ctr_118_v1"]}`
- **slack:msg_802** [message] _#rev-ops_ (2026-06-19T14:00:00Z) — Quanta signed the telematics add-on (Amendment 2). It sits on top of the base subscription, nothing else changes.  
  `{"author": "Nadia Brooks", "channel": "#rev-ops", "references": ["finance:ctr_118_a2"]}`
- **slack:msg_803** [message] _#rev-ops_ (2026-09-26T16:30:00Z) — Amendment 3 is signed! New pricing for Quanta US kicks in November 1 and replaces Amendment 1's base pricing. Telematics add-on unaffected.  
  `{"author": "Nadia Brooks", "channel": "#rev-ops", "references": ["finance:ctr_118_a3"]}`
- **slack:msg_804** [message] _#rev-ops_ (2026-08-16T09:15:00Z) — Duplicate renewal opp crm:opp_q2027b got created by the import job. It is the same renewal as crm:opp_q2027, please don't double count.  
  `{"author": "Luis Ortega", "channel": "#rev-ops", "references": ["crm:opp_q2027", "crm:opp_q2027b"]}`
- **slack:msg_805** [message] _#rev-ops_ (2026-05-12T10:00:00Z) — Quantum Freightworks is NOT Quanta Freight. Separate brokerage in Ohio, no corporate relationship.  
  `{"author": "Nadia Brooks", "channel": "#rev-ops", "references": ["crm:acct_qfw"]}`

## FINANCE records

- **finance:ctr_031_v1** [order_form] _MSA-2025-031 Order Form v1_ (2025-11-20T12:30:00Z) — Canadian subscription. Signed.  
  `{"agreement": "finance:msa_031", "annual_value_usd_cents": 6000000, "customer": "finance:cust_qfc", "effective_from": "2025-12-01", "effective_to": "2026-12-01", "status": "signed"}`
- **finance:ctr_077_v1** [order_form] _MSA-2025-077 Order Form v1_ (2025-05-01T12:30:00Z) — Signed.  
  `{"agreement": "finance:msa_077", "annual_value_usd_cents": 9000000, "customer": "finance:cust_qfw", "effective_from": "2025-06-01", "effective_to": "2027-06-01", "status": "signed"}`
- **finance:ctr_118_a1** [amendment] _MSA-2024-118 Amendment 1 - Restated Order Form_ (2026-02-20T12:00:00Z) — Replaces Order Form v1 (finance:ctr_118_v1) in its entirety from the effective date. Signed.  
  `{"agreement": "finance:msa_118", "amendment_kind": "replacement", "annual_value_usd_cents": 21000000, "customer": "finance:cust_qf", "effective_from": "2026-03-01", "effective_to": "2027-01-01", "replaces": "finance:ctr_118_v1", "status": "signed"}`
- **finance:ctr_118_a2** [amendment] _MSA-2024-118 Amendment 2 - Telematics Add-on_ (2026-06-18T12:00:00Z) — Incremental add-on. All other terms unchanged. Signed.  
  `{"agreement": "finance:msa_118", "amendment_kind": "incremental", "annual_value_usd_cents": 3500000, "customer": "finance:cust_qf", "effective_from": "2026-07-01", "effective_to": "2027-01-01", "replaces": null, "status": "signed"}`
- **finance:ctr_118_a3** [amendment] _MSA-2024-118 Amendment 3 - Restated Pricing_ (2026-09-25T12:00:00Z) — Replaces Amendment 1 (finance:ctr_118_a1) in its entirety from the effective date. Does not affect Amendment 2. Signed.  
  `{"agreement": "finance:msa_118", "amendment_kind": "replacement", "annual_value_usd_cents": 24000000, "customer": "finance:cust_qf", "effective_from": "2026-11-01", "effective_to": "2027-01-01", "replaces": "finance:ctr_118_a1", "status": "signed"}`
- **finance:ctr_118_v1** [order_form] _MSA-2024-118 Order Form v1_ (2024-12-10T12:30:00Z) — Base subscription. Signed.  
  `{"agreement": "finance:msa_118", "annual_value_usd_cents": 18000000, "customer": "finance:cust_qf", "effective_from": "2025-01-01", "effective_to": "2027-01-01", "status": "signed"}`
- **finance:cust_qf** [legal_entity] _Quanta Freight Inc._ (2024-11-02T09:00:00Z)  
  `{"crm_account": "crm:acct_qf", "legal_name": "Quanta Freight Inc."}`
- **finance:cust_qfc** [legal_entity] _Quanta Freight Canada ULC_ (2025-10-16T09:00:00Z)  
  `{"crm_account": "crm:acct_qfc", "legal_name": "Quanta Freight Canada ULC"}`
- **finance:cust_qfw** [legal_entity] _Quantum Freightworks LLC_ (2025-04-11T09:00:00Z)  
  `{"crm_account": "crm:acct_qfw", "legal_name": "Quantum Freightworks LLC"}`
- **finance:msa_031** [agreement] _MSA-2025-031_ (2025-11-20T12:00:00Z) — Master subscription agreement with Quanta Freight Canada ULC.  
  `{"customer": "finance:cust_qfc"}`
- **finance:msa_077** [agreement] _MSA-2025-077_ (2025-05-01T12:00:00Z) — Master subscription agreement with Quantum Freightworks LLC.  
  `{"customer": "finance:cust_qfw"}`
- **finance:msa_118** [agreement] _MSA-2024-118_ (2024-12-10T12:00:00Z) — Master subscription agreement with Quanta Freight Inc.  
  `{"customer": "finance:cust_qf"}`
- **finance:own_qf** [ownership_register] _Quanta Freight Inc. - subsidiaries_ (2025-10-16T09:30:00Z) — Quanta Freight Canada ULC (finance:cust_qfc) is a wholly owned subsidiary of Quanta Freight Inc. (finance:cust_qf).  
  `{"parent": "finance:cust_qf", "references": ["finance:cust_qf", "finance:cust_qfc"], "subsidiaries": ["finance:cust_qfc"]}`
