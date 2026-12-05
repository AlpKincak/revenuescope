# Review packet — heldout_ridgeway_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_ridgeway_001_t01

- family: temporal | difficulty: 3 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment

> Report the Ridgeway group's committed ACV as of 2026-10-01 under CURRENT ownership: include a document if its customer is a Ridgeway group company on the reporting date. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Drafts do not count. 'Ridgeway group' on a given date means Ridgeway Logistics Inc. and every company it owns directly or indirectly on that date; an acquired company (and its subsidiaries) is owned from and including the completion date. A signed document's creation date is its signed_date. Attribute each document to its customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_ridgeway_001_t02

- family: temporal | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: at_creation | allowed_record_types: contract_version, amendment

> Report the Ridgeway group's committed ACV as of 2026-10-01 under OWNERSHIP AT SIGNATURE: include a document only if its customer was a Ridgeway group company on the document's signed_date. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Drafts do not count. 'Ridgeway group' on a given date means Ridgeway Logistics Inc. and every company it owns directly or indirectly on that date; an acquired company (and its subsidiaries) is owned from and including the completion date. A signed document's creation date is its signed_date. Attribute each document to its customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_ridgeway_001_t03

- family: temporal | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment

> Report Ridgeway's ACQUIRED committed ACV as of 2026-10-01: documents in effect on the reporting date whose customer is a Ridgeway group company on the reporting date BUT was not a Ridgeway group company on the document's signed_date. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Drafts do not count. 'Ridgeway group' on a given date means Ridgeway Logistics Inc. and every company it owns directly or indirectly on that date; an acquired company (and its subsidiaries) is owned from and including the completion date. A signed document's creation date is its signed_date. Attribute each document to its customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_fcb** [account] _Fennel & Co Brokerage_ (2026-01-12T09:00:00Z) — Freight brokerage, Omaha.  
  `{"account_name": "Fennel & Co Brokerage", "owner": "Mia Torres", "parent_account": null}`
- **crm:acct_fcc** [account] _Fennel Cold Chain_ (2025-02-15T09:00:00Z) — Refrigerated transport.  
  `{"account_name": "Fennel Cold Chain", "owner": "Jonah Reyes", "parent_account": null}`
- **crm:acct_ffi** [account] _Fennel Freight_ (2025-10-20T09:00:00Z) — Trucking, Kansas City.  
  `{"account_name": "Fennel Freight", "owner": "Jonah Reyes", "parent_account": "crm:acct_rwl"}`
- **crm:acct_rwh** [account] _Ridgeway Warehousing_ (2025-06-01T09:05:00Z) — Warehousing subsidiary.  
  `{"account_name": "Ridgeway Warehousing", "owner": "Mia Torres", "parent_account": "crm:acct_rwl"}`
- **crm:acct_rwl** [account] _Ridgeway Logistics_ (2025-06-01T09:00:00Z) — 3PL group, Memphis.  
  `{"account_name": "Ridgeway Logistics", "owner": "Mia Torres", "parent_account": null}`

## SLACK records

- **slack:msg_r1** [message] _#logistics-accounts_ (2026-05-01T19:00:00Z) — Fennel Freight acquisition closed today (May 1). Fennel Freight and its cold chain sub are now part of Ridgeway.  
  `{"author": "Mia Torres", "channel": "#logistics-accounts", "references": ["crm:acct_ffi"]}`
- **slack:msg_r2** [message] _#logistics-accounts_ (2026-05-21T10:00:00Z) — Fennel Freight signed Amendment 2: it restates their order form in full at 140k from June 1. The original order form stops counting from then. The route-planning add-on (Amendment 1) stays on top.  
  `{"author": "Jonah Reyes", "channel": "#logistics-accounts", "references": ["finance:fd_ff_a2", "finance:fd_ff_v1", "finance:fd_ff_a1"]}`
- **slack:msg_r3** [message] _#logistics-accounts_ (2026-02-02T09:00:00Z) — Fennel & Co Brokerage is unrelated to Fennel Freight, just a similar name.  
  `{"author": "Mia Torres", "channel": "#logistics-accounts", "references": ["crm:acct_fcb"]}`
- **slack:msg_r4** [message] _#logistics-accounts_ (2026-09-21T11:00:00Z) — Ridgeway Warehousing amendment for the new dock sensors is still a draft, not signed.  
  `{"author": "Mia Torres", "channel": "#logistics-accounts", "references": ["finance:fd_rw_a1"]}`

## FINANCE records

- **finance:agr_fb** [agreement] _MSA-FB-12_ (2026-02-01T12:00:00Z)  
  `{"customer": "finance:le_r5"}`
- **finance:agr_fcc** [agreement] _MSA-FCC-03_ (2025-03-01T12:00:00Z)  
  `{"customer": "finance:le_r4"}`
- **finance:agr_ff** [agreement] _MSA-FF-09_ (2025-11-15T12:00:00Z)  
  `{"customer": "finance:le_r3"}`
- **finance:agr_rw** [agreement] _MSA-RW-01_ (2025-12-01T12:00:00Z)  
  `{"customer": "finance:le_r2"}`
- **finance:fd_fb_v1** [order_form] _MSA-FB-12 Order Form_ (2026-02-01T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_fb", "annual_value_usd_cents": 6000000, "customer": "finance:le_r5", "effective_from": "2026-03-01", "effective_to": "2027-03-01", "signed_date": "2026-02-01", "status": "signed"}`
- **finance:fd_fcc_v1** [order_form] _MSA-FCC-03 Order Form 2025-26_ (2025-03-01T12:30:00Z) — Signed. Expired.  
  `{"agreement": "finance:agr_fcc", "annual_value_usd_cents": 3000000, "customer": "finance:le_r4", "effective_from": "2025-04-01", "effective_to": "2026-04-01", "signed_date": "2025-03-01", "status": "signed"}`
- **finance:fd_fcc_v2** [order_form] _MSA-FCC-03 Order Form 2026-27_ (2026-05-01T15:00:00Z) — Signed.  
  `{"agreement": "finance:agr_fcc", "annual_value_usd_cents": 5000000, "customer": "finance:le_r4", "effective_from": "2026-05-15", "effective_to": "2027-05-15", "signed_date": "2026-05-01", "status": "signed"}`
- **finance:fd_ff_a1** [amendment] _MSA-FF-09 Amendment 1 - Route Planning Add-on_ (2026-04-10T12:30:00Z) — Incremental add-on; all other terms unchanged. Signed.  
  `{"agreement": "finance:agr_ff", "amendment_kind": "incremental", "annual_value_usd_cents": 2500000, "customer": "finance:le_r3", "effective_from": "2026-04-15", "effective_to": "2026-12-01", "replaces": null, "signed_date": "2026-04-10", "status": "signed"}`
- **finance:fd_ff_a2** [amendment] _MSA-FF-09 Amendment 2 - Restated Order Form_ (2026-05-20T12:30:00Z) — Replaces the MSA-FF-09 Order Form (finance:fd_ff_v1) in its entirety from the effective date; does not affect Amendment 1. Signed.  
  `{"agreement": "finance:agr_ff", "amendment_kind": "replacement", "annual_value_usd_cents": 14000000, "customer": "finance:le_r3", "effective_from": "2026-06-01", "effective_to": "2026-12-01", "replaces": "finance:fd_ff_v1", "signed_date": "2026-05-20", "status": "signed"}`
- **finance:fd_ff_v1** [order_form] _MSA-FF-09 Order Form_ (2025-11-15T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_ff", "annual_value_usd_cents": 12000000, "customer": "finance:le_r3", "effective_from": "2025-12-01", "effective_to": "2026-12-01", "signed_date": "2025-11-15", "status": "signed"}`
- **finance:fd_rw_a1** [amendment] _MSA-RW-01 Amendment 1 - Dock Sensors (DRAFT)_ (2026-09-20T12:30:00Z) — Draft, not signed.  
  `{"agreement": "finance:agr_rw", "amendment_kind": "incremental", "annual_value_usd_cents": 1000000, "customer": "finance:le_r2", "effective_from": "2026-11-01", "effective_to": "2027-01-01", "replaces": null, "signed_date": null, "status": "draft"}`
- **finance:fd_rw_v1** [order_form] _MSA-RW-01 Order Form_ (2025-12-01T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_rw", "annual_value_usd_cents": 8000000, "customer": "finance:le_r2", "effective_from": "2026-01-01", "effective_to": "2027-01-01", "signed_date": "2025-12-01", "status": "signed"}`
- **finance:le_r1** [legal_entity] _Ridgeway Logistics Inc._ (2025-06-02T09:00:00Z)  
  `{"crm_account": "crm:acct_rwl", "legal_name": "Ridgeway Logistics Inc."}`
- **finance:le_r2** [legal_entity] _Ridgeway Warehousing LLC_ (2025-06-02T09:00:00Z)  
  `{"crm_account": "crm:acct_rwh", "legal_name": "Ridgeway Warehousing LLC"}`
- **finance:le_r3** [legal_entity] _Fennel Freight Inc._ (2025-10-21T09:00:00Z)  
  `{"crm_account": "crm:acct_ffi", "legal_name": "Fennel Freight Inc."}`
- **finance:le_r4** [legal_entity] _Fennel Cold Chain LLC_ (2025-02-16T09:00:00Z)  
  `{"crm_account": "crm:acct_fcc", "legal_name": "Fennel Cold Chain LLC"}`
- **finance:le_r5** [legal_entity] _Fennel & Co Brokerage LLC_ (2026-01-13T09:00:00Z)  
  `{"crm_account": "crm:acct_fcb", "legal_name": "Fennel & Co Brokerage LLC"}`
- **finance:own_r1** [ownership_register] _Ridgeway Logistics - subsidiaries at 2026-01-01_ (2026-01-02T09:00:00Z) — Ridgeway Logistics Inc. (finance:le_r1) owns 100% of Ridgeway Warehousing LLC (finance:le_r2) and has done so continuously since Ridgeway Warehousing was incorporated in 2019.  
  `{"parent": "finance:le_r1", "references": ["finance:le_r1", "finance:le_r2"], "subsidiaries": ["finance:le_r2"]}`
- **finance:own_r2** [ownership_register] _Fennel Freight Inc. - subsidiaries_ (2025-10-21T10:00:00Z) — Fennel Freight Inc. (finance:le_r3) owns 100% of Fennel Cold Chain LLC (finance:le_r4).  
  `{"parent": "finance:le_r3", "references": ["finance:le_r3", "finance:le_r4"], "subsidiaries": ["finance:le_r4"]}`
- **finance:txn_r1** [corporate_transaction] _Acquisition of Fennel Freight Inc._ (2026-05-02T09:00:00Z) — Ridgeway Logistics Inc. (finance:le_r1) acquired 100% of Fennel Freight Inc. (finance:le_r3), including its subsidiaries. Completion date 2026-05-01; owned from and including the completion date.  
  `{"acquirer": "finance:le_r1", "effective_date": "2026-05-01", "references": ["finance:le_r1", "finance:le_r3"], "target": "finance:le_r3", "transaction_type": "acquisition"}`
