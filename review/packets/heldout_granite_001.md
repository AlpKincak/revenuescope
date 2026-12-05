# Review packet — heldout_granite_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_granite_001_t01

- family: temporal | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Granite group open pipeline under CURRENT ownership: include an open opportunity if its account is a Granite group company on the reporting date (2026-10-01). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Granite group' on a given date means Granite Materials Corp and every company it owns directly or indirectly on that date. Ownership changes take effect on the completion date in the transaction record: a buyer owns the company (and its subsidiaries) from and including that date and a seller no longer owns it from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_granite_001_t02

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: at_creation | allowed_record_types: opportunity

> Report the Granite group open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its account was a Granite group company on the opportunity's creation date. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Granite group' on a given date means Granite Materials Corp and every company it owns directly or indirectly on that date. Ownership changes take effect on the completion date in the transaction record: a buyer owns the company (and its subsidiaries) from and including that date and a seller no longer owns it from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_granite_001_t03

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Produce the Granite ownership-basis RECONCILIATION list: open opportunities that are attributed to the Granite group under exactly one of the two bases — current ownership on the reporting date (2026-10-01) or ownership on the opportunity's creation date — but not under both. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. 'Granite group' on a given date means Granite Materials Corp and every company it owns directly or indirectly on that date. Ownership changes take effect on the completion date in the transaction record: a buyer owns the company (and its subsidiaries) from and including that date and a seller no longer owns it from that date. Attribute by the opportunity's account.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_gce** [account] _Granite Cement_ (2025-04-01T09:05:00Z) — Cement plants.  
  `{"account_name": "Granite Cement", "owner": "Paul Novak", "parent_account": "crm:acct_gmc"}`
- **crm:acct_gmc** [account] _Granite Materials_ (2025-04-01T09:00:00Z) — Building materials group, Denver.  
  `{"account_name": "Granite Materials", "owner": "Paul Novak", "parent_account": null}`
- **crm:acct_gsp** [account] _Granite State Paving_ (2026-03-28T09:00:00Z) — Paving contractor, New Hampshire.  
  `{"account_name": "Granite State Paving", "owner": "Paul Novak", "parent_account": null}`
- **crm:acct_qth** [account] _QuarryTech Holdings_ (2025-12-01T09:00:00Z) — Quarry automation group. Re-parented to Granite Materials in CRM on 2026-03-20.  
  `{"account_name": "QuarryTech Holdings", "owner": "Lucia Ferraro", "parent_account": "crm:acct_gmc"}`
- **crm:acct_qtl** [account] _QuarryTech Labs_ (2025-12-01T09:10:00Z) — R&D unit. Hierarchy cleared 2026-08-03.  
  `{"account_name": "QuarryTech Labs", "owner": "Lucia Ferraro", "parent_account": null}`
- **crm:opp_g01** [opportunity] _Granite Cement - Kiln Efficiency Analytics_ (2026-01-12T14:00:00Z)  
  `{"account": "crm:acct_gce", "acv_usd_cents": 6000000, "created_date": "2026-01-12", "stage": "Proposal", "status": "open"}`
- **crm:opp_g02** [opportunity] _QuarryTech Holdings - Fleet Telematics_ (2026-02-20T10:00:00Z)  
  `{"account": "crm:acct_qth", "acv_usd_cents": 7500000, "created_date": "2026-02-20", "stage": "Negotiation", "status": "open"}`
- **crm:opp_g03** [opportunity] _QuarryTech Holdings - Blast Planning_ (2026-03-15T16:30:00Z)  
  `{"account": "crm:acct_qth", "acv_usd_cents": 4000000, "created_date": "2026-03-15", "stage": "Discovery", "status": "open"}`
- **crm:opp_g04** [opportunity] _QuarryTech Labs - Sensor Data Lake_ (2026-02-25T11:00:00Z)  
  `{"account": "crm:acct_qtl", "acv_usd_cents": 5500000, "created_date": "2026-02-25", "stage": "Proposal", "status": "open"}`
- **crm:opp_g05** [opportunity] _QuarryTech Labs - Simulation Workbench_ (2026-05-10T13:15:00Z)  
  `{"account": "crm:acct_qtl", "acv_usd_cents": 3500000, "created_date": "2026-05-10", "stage": "Proposal", "status": "open"}`
- **crm:opp_g06** [opportunity] _QuarryTech Labs - Lab Notebook_ (2026-08-01T09:40:00Z)  
  `{"account": "crm:acct_qtl", "acv_usd_cents": 2500000, "created_date": "2026-08-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_g07** [opportunity] _Granite State Paving - Crew Scheduling_ (2026-04-04T10:20:00Z)  
  `{"account": "crm:acct_gsp", "acv_usd_cents": 6500000, "created_date": "2026-04-04", "stage": "Discovery", "status": "open"}`
- **crm:opp_g08** [opportunity] _Granite Cement - Emissions Reporting_ (2026-06-15T12:00:00Z)  
  `{"account": "crm:acct_gce", "acv_usd_cents": 2000000, "created_date": "2026-06-15", "stage": "Closed Won", "status": "closed_won"}`

## SLACK records

- **slack:msg_g1** [message] _#materials_ (2026-03-16T09:00:00Z) — QuarryTech deal closed yesterday (March 15). QuarryTech Holdings and its Labs unit now roll up to Granite.  
  `{"author": "Lucia Ferraro", "channel": "#materials", "references": ["crm:acct_qth", "crm:acct_qtl"]}`
- **slack:msg_g2** [message] _#materials_ (2026-08-02T08:00:00Z) — QuarryTech sold the Labs unit to Basalt Ventures effective August 1. Labs is no longer part of Granite.  
  `{"author": "Lucia Ferraro", "channel": "#materials", "references": ["crm:acct_qtl"]}`
- **slack:msg_g3** [message] _#materials_ (2026-04-05T09:30:00Z) — Granite State Paving has no connection to Granite Materials. Different company in New Hampshire.  
  `{"author": "Paul Novak", "channel": "#materials", "references": ["crm:acct_gsp"]}`

## FINANCE records

- **finance:le_g1** [legal_entity] _Granite Materials Corp_ (2025-04-02T09:00:00Z)  
  `{"crm_account": "crm:acct_gmc", "legal_name": "Granite Materials Corp"}`
- **finance:le_g2** [legal_entity] _Granite Cement LLC_ (2025-04-02T09:00:00Z)  
  `{"crm_account": "crm:acct_gce", "legal_name": "Granite Cement LLC"}`
- **finance:le_g3** [legal_entity] _QuarryTech Holdings Inc._ (2025-12-02T09:00:00Z)  
  `{"crm_account": "crm:acct_qth", "legal_name": "QuarryTech Holdings Inc."}`
- **finance:le_g4** [legal_entity] _QuarryTech Labs LLC_ (2025-12-02T09:00:00Z)  
  `{"crm_account": "crm:acct_qtl", "legal_name": "QuarryTech Labs LLC"}`
- **finance:le_g5** [legal_entity] _Basalt Ventures LP_ (2026-08-01T09:00:00Z)  
  `{"crm_account": null, "legal_name": "Basalt Ventures LP"}`
- **finance:le_g6** [legal_entity] _Granite State Paving Co._ (2026-03-29T09:00:00Z)  
  `{"crm_account": "crm:acct_gsp", "legal_name": "Granite State Paving Co."}`
- **finance:own_g1** [ownership_register] _Granite Materials - subsidiaries at 2026-01-01_ (2026-01-02T09:00:00Z) — Granite Materials Corp (finance:le_g1) owns 100% of Granite Cement LLC (finance:le_g2).  
  `{"parent": "finance:le_g1", "references": ["finance:le_g1", "finance:le_g2"], "subsidiaries": ["finance:le_g2"]}`
- **finance:own_g2** [ownership_register] _QuarryTech Holdings - subsidiaries at 2026-01-01_ (2026-01-02T09:30:00Z) — QuarryTech Holdings Inc. (finance:le_g3) owns 100% of QuarryTech Labs LLC (finance:le_g4).  
  `{"parent": "finance:le_g3", "references": ["finance:le_g3", "finance:le_g4"], "subsidiaries": ["finance:le_g4"]}`
- **finance:txn_g1** [corporate_transaction] _Acquisition of QuarryTech Holdings Inc._ (2026-03-16T09:00:00Z) — Granite Materials Corp (finance:le_g1) acquired 100% of QuarryTech Holdings Inc. (finance:le_g3) together with its subsidiaries. Completion date 2026-03-15; owned from and including the completion date.  
  `{"acquirer": "finance:le_g1", "effective_date": "2026-03-15", "references": ["finance:le_g1", "finance:le_g3"], "target": "finance:le_g3", "transaction_type": "acquisition"}`
- **finance:txn_g2** [corporate_transaction] _Sale of QuarryTech Labs LLC_ (2026-08-01T18:00:00Z) — QuarryTech Holdings Inc. (finance:le_g3) sold 100% of QuarryTech Labs LLC (finance:le_g4) to Basalt Ventures LP (finance:le_g5). Completion date 2026-08-01: the seller no longer owns Labs from and including that date.  
  `{"buyer": "finance:le_g5", "effective_date": "2026-08-01", "references": ["finance:le_g3", "finance:le_g4", "finance:le_g5"], "seller": "finance:le_g3", "target": "finance:le_g4", "transaction_type": "divestiture"}`
