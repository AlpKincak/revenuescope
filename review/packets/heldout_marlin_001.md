# Review packet — heldout_marlin_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_marlin_001_t01

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment

> Report the Marlin group's END-CUSTOMER committed ACV as of 2026-10-01: every committed document whose end customer is a Marlin group company, on direct or reseller paper. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Cancelled or draft documents do not count. 'Marlin group' means Marlin Health Network and every company it owns on the reporting date. The end customer is the company where the service is used; the contracting party is the company billed (bill_to). Direct paper: the contracting party is a Marlin group company. Reseller paper: the contracting party is an outside authorised reseller for that end customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_marlin_001_t02

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment

> Report the Marlin group's DIRECT-PAPER committed ACV as of 2026-10-01: committed documents whose end customer is a Marlin group company AND whose contracting party is a Marlin group company. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Cancelled or draft documents do not count. 'Marlin group' means Marlin Health Network and every company it owns on the reporting date. The end customer is the company where the service is used; the contracting party is the company billed (bill_to). Direct paper: the contracting party is a Marlin group company. Reseller paper: the contracting party is an outside authorised reseller for that end customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_marlin_001_t03

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment

> Report the Marlin group's RESELLER-PAPER committed ACV as of 2026-10-01: committed documents whose end customer is a Marlin group company and whose contracting party is an outside authorised reseller for that end customer. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01 (effective_from on or before the date, effective_to after it). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Cancelled or draft documents do not count. 'Marlin group' means Marlin Health Network and every company it owns on the reporting date. The end customer is the company where the service is used; the contracting party is the company billed (bill_to). Direct paper: the contracting party is a Marlin group company. Reseller paper: the contracting party is an outside authorised reseller for that end customer. Count each document once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_mcw** [account] _Marlin Clinics West_ (2025-05-01T09:05:00Z) — Outpatient clinics.  
  `{"account_name": "Marlin Clinics West", "owner": "Rosa Lindqvist", "parent_account": "crm:acct_mhn"}`
- **crm:acct_mhn** [account] _Marlin Health Network_ (2025-05-01T09:00:00Z) — Hospital network, Portland OR.  
  `{"account_name": "Marlin Health Network", "owner": "Rosa Lindqvist", "parent_account": null}`
- **crm:acct_msd** [account] _Marlinspike Dental_ (2025-08-20T09:00:00Z) — Dental practice group, San Diego.  
  `{"account_name": "Marlinspike Dental", "owner": "Dev Malhotra", "parent_account": null}`
- **crm:acct_pvr** [account] _Pacific Health VAR_ (2024-11-01T09:00:00Z) — Value-added reseller, healthcare.  
  `{"account_name": "Pacific Health VAR", "account_type": "partner", "owner": "Dev Malhotra", "parent_account": null}`

## SLACK records

- **slack:msg_m1** [message] _#healthcare_ (2026-07-21T10:00:00Z) — Pacific VAR sent the signed restated order for Marlin Clinics West: replaces the original reseller order in full from Aug 1.  
  `{"author": "Dev Malhotra", "channel": "#healthcare", "references": ["finance:doc_pv22_a1", "finance:doc_pv22_v1"]}`
- **slack:msg_m2** [message] _#healthcare_ (2026-06-20T15:00:00Z) — The extra-seats amendment on the Pacific VAR paper for Clinics West got cancelled before it started.  
  `{"author": "Dev Malhotra", "channel": "#healthcare", "references": ["finance:doc_pv22_a2"]}`
- **slack:msg_m3** [message] _#healthcare_ (2026-03-06T09:00:00Z) — Marlinspike Dental is not part of Marlin Health. Separate dental group; Pacific VAR resells to them too.  
  `{"author": "Rosa Lindqvist", "channel": "#healthcare", "references": ["crm:acct_msd"]}`

## FINANCE records

- **finance:agr_md4** [agreement] _MSA-MD-4_ (2025-09-10T12:00:00Z) — Direct MSA.  
  `{"bill_to": "finance:le_m6"}`
- **finance:agr_mh1** [agreement] _MSA-MH-1_ (2025-06-20T12:00:00Z) — Direct MSA.  
  `{"bill_to": "finance:le_m1"}`
- **finance:agr_pv22** [agreement] _RA-PV-22_ (2025-10-01T12:00:00Z) — Reseller paper for Marlin Clinics West.  
  `{"bill_to": "finance:le_m3", "end_customer": "finance:le_m2"}`
- **finance:agr_pv30** [agreement] _RA-PV-30_ (2026-03-05T12:00:00Z) — Reseller paper for Marlinspike Dental.  
  `{"bill_to": "finance:le_m3", "end_customer": "finance:le_m6"}`
- **finance:doc_md4_v1** [order_form] _MSA-MD-4 Order Form_ (2025-09-10T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_md4", "annual_value_usd_cents": 7000000, "bill_to": "finance:le_m6", "effective_from": "2025-10-01", "effective_to": "2027-10-01", "end_customer": "finance:le_m6", "status": "signed"}`
- **finance:doc_mh1_a1** [amendment] _MSA-MH-1 Amendment 1 - Clinics West Rollout_ (2026-01-15T12:30:00Z) — Incremental: adds Marlin Clinics West sites, signed and billed to Marlin Health Network.  
  `{"agreement": "finance:agr_mh1", "amendment_kind": "incremental", "annual_value_usd_cents": 5000000, "bill_to": "finance:le_m1", "effective_from": "2026-02-01", "effective_to": "2027-07-01", "end_customer": "finance:le_m2", "replaces": null, "status": "signed"}`
- **finance:doc_mh1_v1** [order_form] _MSA-MH-1 Order Form_ (2025-06-20T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_mh1", "annual_value_usd_cents": 20000000, "bill_to": "finance:le_m1", "effective_from": "2025-07-01", "effective_to": "2027-07-01", "end_customer": "finance:le_m1", "status": "signed"}`
- **finance:doc_pv22_a1** [amendment] _RA-PV-22 Amendment 1 - Restated Reseller Order_ (2026-07-20T12:30:00Z) — Replaces the RA-PV-22 Reseller Order (finance:doc_pv22_v1) in its entirety from the effective date. Signed.  
  `{"agreement": "finance:agr_pv22", "amendment_kind": "replacement", "annual_value_usd_cents": 10500000, "bill_to": "finance:le_m3", "effective_from": "2026-08-01", "effective_to": "2026-11-01", "end_customer": "finance:le_m2", "replaces": "finance:doc_pv22_v1", "status": "signed"}`
- **finance:doc_pv22_a2** [amendment] _RA-PV-22 Amendment 2 - Extra Seats_ (2026-06-01T12:30:00Z) — Cancelled before start.  
  `{"agreement": "finance:agr_pv22", "amendment_kind": "incremental", "annual_value_usd_cents": 2000000, "bill_to": "finance:le_m3", "effective_from": "2026-07-01", "effective_to": "2026-11-01", "end_customer": "finance:le_m2", "replaces": null, "status": "cancelled"}`
- **finance:doc_pv22_v1** [order_form] _RA-PV-22 Reseller Order_ (2025-10-01T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_pv22", "annual_value_usd_cents": 9000000, "bill_to": "finance:le_m3", "effective_from": "2025-11-01", "effective_to": "2026-11-01", "end_customer": "finance:le_m2", "status": "signed"}`
- **finance:doc_pv30_v1** [order_form] _RA-PV-30 Reseller Order_ (2026-03-05T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_pv30", "annual_value_usd_cents": 3000000, "bill_to": "finance:le_m3", "effective_from": "2026-04-01", "effective_to": "2027-04-01", "end_customer": "finance:le_m6", "status": "signed"}`
- **finance:le_m1** [legal_entity] _Marlin Health Network_ (2025-05-02T09:00:00Z)  
  `{"crm_account": "crm:acct_mhn", "legal_name": "Marlin Health Network"}`
- **finance:le_m2** [legal_entity] _Marlin Clinics West LLC_ (2025-05-02T09:00:00Z)  
  `{"crm_account": "crm:acct_mcw", "legal_name": "Marlin Clinics West LLC"}`
- **finance:le_m3** [legal_entity] _Pacific Health VAR Inc._ (2024-11-02T09:00:00Z)  
  `{"crm_account": "crm:acct_pvr", "legal_name": "Pacific Health VAR Inc."}`
- **finance:le_m6** [legal_entity] _Marlinspike Dental Group_ (2025-08-21T09:00:00Z)  
  `{"crm_account": "crm:acct_msd", "legal_name": "Marlinspike Dental Group"}`
- **finance:own_m1** [ownership_register] _Marlin Health Network - subsidiaries_ (2025-05-02T10:00:00Z) — Marlin Health Network (finance:le_m1) owns 100% of Marlin Clinics West LLC (finance:le_m2). It has no other subsidiaries.  
  `{"parent": "finance:le_m1", "references": ["finance:le_m1", "finance:le_m2"], "subsidiaries": ["finance:le_m2"]}`
- **finance:rsl_m1** [reseller_agreement] _Pacific Health VAR - authorised reseller_ (2024-11-02T10:00:00Z) — Pacific Health VAR Inc. (finance:le_m3) is an authorised reseller to Marlin Clinics West LLC (finance:le_m2) and Marlinspike Dental Group (finance:le_m6).  
  `{"references": ["finance:le_m3", "finance:le_m2", "finance:le_m6"], "registered_end_customers": ["finance:le_m2", "finance:le_m6"], "reseller": "finance:le_m3"}`
