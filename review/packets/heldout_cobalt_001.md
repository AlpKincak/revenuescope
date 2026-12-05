# Review packet — heldout_cobalt_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_cobalt_001_t01

- family: temporal | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Cobalt Imaging division's open pipeline under CURRENT ownership: include an open opportunity if its account is in the Cobalt Imaging division on the reporting date (2026-10-01). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Cobalt Imaging division' means Cobalt Imaging Holdings LLC itself plus every company it owns directly or indirectly on the relevant date; companies owned by other parts of Cobalt Health System are NOT in the division. Ownership changes take effect on the effective/completion date in the transaction record: the new owner owns the company from and including that date, and the previous owner no longer does from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_cobalt_001_t02

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: at_creation | allowed_record_types: opportunity

> Report the Cobalt Imaging division's open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its account was in the Cobalt Imaging division on the opportunity's creation date. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Cobalt Imaging division' means Cobalt Imaging Holdings LLC itself plus every company it owns directly or indirectly on the relevant date; companies owned by other parts of Cobalt Health System are NOT in the division. Ownership changes take effect on the effective/completion date in the transaction record: the new owner owns the company from and including that date, and the previous owner no longer does from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_cobalt_001_t03

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Cobalt Imaging division's TRANSFERRED-OUT open pipeline: open opportunities whose account was in the Cobalt Imaging division on the opportunity's creation date but is NOT in the division on the reporting date (2026-10-01). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Cobalt Imaging division' means Cobalt Imaging Holdings LLC itself plus every company it owns directly or indirectly on the relevant date; companies owned by other parts of Cobalt Health System are NOT in the division. Ownership changes take effect on the effective/completion date in the transaction record: the new owner owns the company from and including that date, and the previous owner no longer does from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_bay** [account] _Bayview MRI_ (2024-08-01T09:15:00Z) — Outpatient MRI centre.  
  `{"account_name": "Bayview MRI", "owner": "Erin Walsh", "parent_account": "crm:acct_cih"}`
- **crm:acct_chs** [account] _Cobalt Health System_ (2024-08-01T09:00:00Z) — Regional health system, Ohio.  
  `{"account_name": "Cobalt Health System", "owner": "Erin Walsh", "parent_account": null}`
- **crm:acct_cih** [account] _Cobalt Imaging_ (2024-08-01T09:05:00Z) — Imaging division holding company.  
  `{"account_name": "Cobalt Imaging", "owner": "Erin Walsh", "parent_account": "crm:acct_chs"}`
- **crm:acct_clb** [account] _Cobalt Labs_ (2024-08-01T09:10:00Z) — Diagnostics labs division.  
  `{"account_name": "Cobalt Labs", "owner": "Victor Han", "parent_account": "crm:acct_chs"}`
- **crm:acct_cms** [account] _Cobalt Medical Supply_ (2026-05-18T10:00:00Z) — Medical consumables distributor.  
  `{"account_name": "Cobalt Medical Supply", "owner": "Victor Han", "parent_account": null}`
- **crm:acct_nic** [account] _Northside Imaging Center_ (2024-08-01T09:20:00Z) — Hierarchy last updated 2026-05-04.  
  `{"account_name": "Northside Imaging Center", "owner": "Victor Han", "parent_account": "crm:acct_clb"}`
- **crm:acct_rbr** [account] _Riverbend Radiology_ (2026-02-02T13:00:00Z) — Radiology practice, Dayton. Hierarchy last updated 2026-07-03.  
  `{"account_name": "Riverbend Radiology", "owner": "Erin Walsh", "parent_account": "crm:acct_cih"}`
- **crm:opp_c01** [opportunity] _Bayview MRI - Scheduling Optimizer_ (2026-02-14T15:00:00Z)  
  `{"account": "crm:acct_bay", "acv_usd_cents": 6000000, "created_date": "2026-02-14", "stage": "Proposal", "status": "open"}`
- **crm:opp_c02** [opportunity] _Northside - PACS Analytics_ (2026-03-20T10:30:00Z)  
  `{"account": "crm:acct_nic", "acv_usd_cents": 4500000, "created_date": "2026-03-20", "stage": "Negotiation", "status": "open"}`
- **crm:opp_c03** [opportunity] _Northside - Reporting Add-on_ (2026-05-01T16:00:00Z)  
  `{"account": "crm:acct_nic", "acv_usd_cents": 2500000, "created_date": "2026-05-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_c04** [opportunity] _Riverbend - Read Queue Analytics_ (2026-06-30T11:00:00Z)  
  `{"account": "crm:acct_rbr", "acv_usd_cents": 8000000, "created_date": "2026-06-30", "stage": "Proposal", "status": "open"}`
- **crm:opp_c05** [opportunity] _Riverbend - Referral Insights_ (2026-07-01T14:20:00Z)  
  `{"account": "crm:acct_rbr", "acv_usd_cents": 3000000, "created_date": "2026-07-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_c06** [opportunity] _Cobalt Labs - Specimen Tracking_ (2026-04-10T09:45:00Z)  
  `{"account": "crm:acct_clb", "acv_usd_cents": 5000000, "created_date": "2026-04-10", "stage": "Proposal", "status": "open"}`
- **crm:opp_c07** [opportunity] _Cobalt Medical Supply - Inventory Forecasting_ (2026-06-01T12:10:00Z)  
  `{"account": "crm:acct_cms", "acv_usd_cents": 7000000, "created_date": "2026-06-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_c08** [opportunity] _Cobalt Imaging - Division Dashboard_ (2026-08-20T10:00:00Z)  
  `{"account": "crm:acct_cih", "acv_usd_cents": 2000000, "created_date": "2026-08-20", "stage": "Proposal", "status": "open"}`
- **crm:opp_c09** [opportunity] _Bayview MRI - Patient Portal_ (2026-01-10T10:00:00Z)  
  `{"account": "crm:acct_bay", "acv_usd_cents": 3500000, "created_date": "2026-01-10", "stage": "Closed Lost", "status": "closed_lost"}`

## SLACK records

- **slack:msg_c1** [message] _#imaging-accounts_ (2026-04-22T15:00:00Z) — Heads up: as part of the diagnostics reorg, Northside Imaging Center moves from Cobalt Imaging to Cobalt Labs effective May 1.  
  `{"author": "Erin Walsh", "channel": "#imaging-accounts", "references": ["crm:acct_nic"]}`
- **slack:msg_c2** [message] _#imaging-accounts_ (2026-07-01T17:30:00Z) — Riverbend is officially ours as of today, July 1. It rolls up under Cobalt Imaging.  
  `{"author": "Erin Walsh", "channel": "#imaging-accounts", "references": ["crm:acct_rbr"]}`
- **slack:msg_c3** [message] _#labs-accounts_ (2026-05-19T09:00:00Z) — Cobalt Medical Supply is just a consumables distributor that happens to share the name. Not a Cobalt Health entity.  
  `{"author": "Victor Han", "channel": "#labs-accounts", "references": ["crm:acct_cms"]}`
- **slack:msg_c4** [message] _#labs-accounts_ (2026-05-01T16:30:00Z) — Opened the Northside reporting add-on today (crm:opp_c03), first deal since they joined Labs.  
  `{"author": "Victor Han", "channel": "#labs-accounts", "references": ["crm:opp_c03"]}`

## FINANCE records

- **finance:le_c1** [legal_entity] _Cobalt Health System_ (2024-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_chs", "legal_name": "Cobalt Health System"}`
- **finance:le_c2** [legal_entity] _Cobalt Imaging Holdings LLC_ (2024-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_cih", "legal_name": "Cobalt Imaging Holdings LLC"}`
- **finance:le_c3** [legal_entity] _Cobalt Labs LLC_ (2024-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_clb", "legal_name": "Cobalt Labs LLC"}`
- **finance:le_c4** [legal_entity] _Northside Imaging Center LLC_ (2024-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_nic", "legal_name": "Northside Imaging Center LLC"}`
- **finance:le_c5** [legal_entity] _Riverbend Radiology PC_ (2026-07-02T09:00:00Z)  
  `{"crm_account": "crm:acct_rbr", "legal_name": "Riverbend Radiology PC"}`
- **finance:le_c6** [legal_entity] _Bayview MRI LLC_ (2024-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_bay", "legal_name": "Bayview MRI LLC"}`
- **finance:le_c7** [legal_entity] _Cobalt Medical Supply Co._ (2026-05-18T11:00:00Z)  
  `{"crm_account": "crm:acct_cms", "legal_name": "Cobalt Medical Supply Co."}`
- **finance:reg_c2026** [ownership_register] _Cobalt Health System register at 2026-01-01_ (2026-01-02T09:00:00Z) — Cobalt Health System (finance:le_c1) owns 100% of Cobalt Imaging Holdings LLC (finance:le_c2) and Cobalt Labs LLC (finance:le_c3). Cobalt Imaging Holdings LLC owns 100% of Bayview MRI LLC (finance:le_c6) and Northside Imaging Center LLC (finance:le_c4).  
  `{"holdings": [{"parent": "finance:le_c1", "subsidiary": "finance:le_c2"}, {"parent": "finance:le_c1", "subsidiary": "finance:le_c3"}, {"parent": "finance:le_c2", "subsidiary": "finance:le_c6"}, {"parent": "finance:le_c2", "subsidiary": "finance:le_c4"}], "references": ["finance:le_c1", "finance:le_c2", "finance:le_c3", "finance:le_c4", "finance:le_c6"]}`
- **finance:txn_c31** [corporate_transaction] _Intra-group transfer of Northside Imaging Center_ (2026-05-01T18:00:00Z) — Cobalt Imaging Holdings LLC (finance:le_c2) transferred 100% of Northside Imaging Center LLC (finance:le_c4) to Cobalt Labs LLC (finance:le_c3). Effective date 2026-05-01: Cobalt Labs owns Northside from and including that date and Cobalt Imaging Holdings no longer does.  
  `{"effective_date": "2026-05-01", "references": ["finance:le_c2", "finance:le_c3", "finance:le_c4"], "target": "finance:le_c4", "transaction_type": "intra_group_transfer", "transferee": "finance:le_c3", "transferor": "finance:le_c2"}`
- **finance:txn_c32** [corporate_transaction] _Acquisition of Riverbend Radiology PC_ (2026-07-02T10:00:00Z) — Cobalt Imaging Holdings LLC (finance:le_c2) acquired 100% of Riverbend Radiology PC (finance:le_c5). Completion date 2026-07-01; owned from and including the completion date.  
  `{"acquirer": "finance:le_c2", "effective_date": "2026-07-01", "references": ["finance:le_c2", "finance:le_c5"], "target": "finance:le_c5", "transaction_type": "acquisition"}`
