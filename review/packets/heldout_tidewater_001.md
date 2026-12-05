# Review packet — heldout_tidewater_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_tidewater_001_t01

- family: commercial | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Tidewater group END-CUSTOMER open pipeline: every open opportunity whose end customer is a Tidewater group company, whoever the contracting party is (direct, indirect or otherwise). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Tidewater group' means Tidewater Energy Corp and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Tidewater group company (the end customer itself or another group company). Indirect sale: the contracting party is an outside company that is an authorised reseller/distributor for that end customer. A deal billed to an outside company that is NOT an authorised reseller for the end customer is neither direct nor indirect.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_tidewater_001_t02

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Tidewater group DIRECT-SALES open pipeline: open opportunities whose end customer is a Tidewater group company and whose contracting party is also a Tidewater group company. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Tidewater group' means Tidewater Energy Corp and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Tidewater group company (the end customer itself or another group company). Indirect sale: the contracting party is an outside company that is an authorised reseller/distributor for that end customer. A deal billed to an outside company that is NOT an authorised reseller for the end customer is neither direct nor indirect.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_tidewater_001_t03

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Tidewater group INDIRECT-SALES open pipeline: open opportunities whose end customer is a Tidewater group company and whose contracting party is an outside authorised reseller or distributor for that end customer. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Tidewater group' means Tidewater Energy Corp and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Tidewater group company (the end customer itself or another group company). Indirect sale: the contracting party is an outside company that is an authorised reseller/distributor for that end customer. A deal billed to an outside company that is NOT an authorised reseller for the end customer is neither direct nor indirect.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_cal** [account] _Calder Industrial Supply_ (2025-01-15T08:00:00Z) — Industrial distributor, Aberdeen.  
  `{"account_name": "Calder Industrial Supply", "account_type": "partner", "owner": "Siri Dahl", "parent_account": null}`
- **crm:acct_mar** [account] _Marlow EPC_ (2026-07-10T08:00:00Z) — Engineering, procurement & construction firm.  
  `{"account_name": "Marlow EPC", "account_type": "customer", "owner": "Ben Asher", "parent_account": null}`
- **crm:acct_tan** [account] _Tidewater Analytics_ (2026-06-18T12:00:00Z) — Data startup, Austin TX.  
  `{"account_name": "Tidewater Analytics", "account_type": "customer", "owner": "Carla Mendes", "parent_account": null}`
- **crm:acct_tec** [account] _Tidewater Energy_ (2025-03-01T09:00:00Z) — Integrated energy group, Houston.  
  `{"account_name": "Tidewater Energy", "account_type": "customer", "owner": "Carla Mendes", "parent_account": null}`
- **crm:acct_tof** [account] _Tidewater Offshore_ (2025-03-01T09:10:00Z) — Offshore operations, Stavanger.  
  `{"account_name": "Tidewater Offshore", "account_type": "customer", "owner": "Siri Dahl", "parent_account": null}`
- **crm:acct_trn** [account] _Tidewater Renewables_ (2025-03-01T09:05:00Z) — Renewables business unit.  
  `{"account_name": "Tidewater Renewables", "account_type": "customer", "owner": "Carla Mendes", "parent_account": "crm:acct_tec"}`
- **crm:acct_tso** [account] _TW Solar Ops_ (2026-04-11T10:00:00Z) — Solar operations, Arizona sites.  
  `{"account_name": "TW Solar Ops", "account_type": "customer", "owner": "Ben Asher", "parent_account": null}`
- **crm:opp_t01** [opportunity] _Tidewater Renewables - Asset Performance Suite_ (2026-05-12T14:00:00Z)  
  `{"account": "crm:acct_trn", "acv_usd_cents": 9000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_t02** [opportunity] _Calder - North Sea Monitoring (resale)_ (2026-06-03T09:30:00Z) — Distributor deal; Calder places the order.  
  `{"account": "crm:acct_cal", "acv_usd_cents": 6500000, "stage": "Negotiation", "status": "open"}`
- **crm:opp_t03** [opportunity] _Marlow EPC - Solar Site Monitoring Licences_ (2026-07-15T11:15:00Z) — Licences procured by Marlow under the site construction contract.  
  `{"account": "crm:acct_mar", "acv_usd_cents": 5000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_t04** [opportunity] _TW Solar Ops - Inverter Analytics_ (2026-08-01T15:40:00Z)  
  `{"account": "crm:acct_tso", "acv_usd_cents": 3000000, "stage": "Discovery", "status": "open"}`
- **crm:opp_t05** [opportunity] _Tidewater Analytics - Embedded BI_ (2026-06-20T10:05:00Z)  
  `{"account": "crm:acct_tan", "acv_usd_cents": 8000000, "stage": "Discovery", "status": "open"}`
- **crm:opp_t06** [opportunity] _Calder - Internal Warehouse BI_ (2026-08-25T13:00:00Z) — Calder's own warehouse team.  
  `{"account": "crm:acct_cal", "acv_usd_cents": 2000000, "stage": "Discovery", "status": "open"}`
- **crm:opp_t07** [opportunity] _Tidewater Energy - Offshore Safety Analytics_ (2026-09-05T16:20:00Z) — Contract to be signed centrally by group procurement (Tidewater Energy); deployment at the offshore unit.  
  `{"account": "crm:acct_tec", "acv_usd_cents": 4000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_t08** [opportunity] _Calder - Offshore Vibration Pilot (resale)_ (2026-02-11T09:00:00Z) — Lost; customer deferred budget.  
  `{"account": "crm:acct_cal", "acv_usd_cents": 1500000, "stage": "Closed Lost", "status": "closed_lost"}`

## SLACK records

- **slack:msg_t1** [message] _#energy-accounts_ (2026-07-16T08:45:00Z) — On crm:opp_t03: Marlow is the EPC contractor building the TW Solar Ops site in Arizona. They're buying the monitoring licences for Solar Ops as part of the build. Marlow is not one of our resellers.  
  `{"author": "Ben Asher", "channel": "#energy-accounts", "references": ["crm:opp_t03"]}`
- **slack:msg_t2** [message] _#energy-accounts_ (2026-06-04T10:00:00Z) — crm:opp_t02 is the North Sea monitoring deployment for Tidewater Offshore. Calder is the authorised distributor for Offshore, so the paper goes through Calder.  
  `{"author": "Siri Dahl", "channel": "#energy-accounts", "references": ["crm:opp_t02"]}`
- **slack:msg_t3** [message] _#energy-accounts_ (2026-06-21T09:00:00Z) — Tidewater Analytics is a separate startup in Austin, no relation to Tidewater Energy.  
  `{"author": "Carla Mendes", "channel": "#energy-accounts", "references": ["crm:acct_tan"]}`
- **slack:msg_t4** [message] _#energy-accounts_ (2026-09-06T12:00:00Z) — Group procurement at Tidewater Energy is signing the offshore safety analytics deal (crm:opp_t07) on behalf of Tidewater Offshore.  
  `{"author": "Carla Mendes", "channel": "#energy-accounts", "references": ["crm:opp_t07"]}`

## FINANCE records

- **finance:bk_t01** [booking_draft] _BK-01 Asset Performance Suite_ (2026-05-14T09:00:00Z) — Booking draft for crm:opp_t01.  
  `{"acv_usd_cents": 9000000, "bill_to": "finance:ent_t2", "deployment_entity": "finance:ent_t2", "pipeline_ref": "crm:opp_t01", "references": ["crm:opp_t01"]}`
- **finance:bk_t02** [booking_draft] _BK-02 North Sea Monitoring_ (2026-06-05T09:00:00Z) — Booking draft for crm:opp_t02.  
  `{"acv_usd_cents": 6500000, "bill_to": "finance:ent_t4", "deployment_entity": "finance:ent_t3", "pipeline_ref": "crm:opp_t02", "references": ["crm:opp_t02"]}`
- **finance:bk_t03** [booking_draft] _BK-03 Solar Site Monitoring_ (2026-07-17T09:00:00Z) — Booking draft for crm:opp_t03.  
  `{"acv_usd_cents": 5000000, "bill_to": "finance:ent_t5", "deployment_entity": "finance:ent_t6", "pipeline_ref": "crm:opp_t03", "references": ["crm:opp_t03"]}`
- **finance:bk_t04** [booking_draft] _BK-04 Inverter Analytics_ (2026-08-03T09:00:00Z) — Booking draft for crm:opp_t04.  
  `{"acv_usd_cents": 3000000, "bill_to": "finance:ent_t6", "deployment_entity": "finance:ent_t6", "pipeline_ref": "crm:opp_t04", "references": ["crm:opp_t04"]}`
- **finance:bk_t06** [booking_draft] _BK-06 Internal Warehouse BI_ (2026-08-26T09:00:00Z) — Booking draft for crm:opp_t06.  
  `{"acv_usd_cents": 2000000, "bill_to": "finance:ent_t4", "deployment_entity": "finance:ent_t4", "pipeline_ref": "crm:opp_t06", "references": ["crm:opp_t06"]}`
- **finance:bk_t07** [booking_draft] _BK-07 Offshore Safety Analytics_ (2026-09-07T09:00:00Z) — Booking draft for crm:opp_t07.  
  `{"acv_usd_cents": 4000000, "bill_to": "finance:ent_t1", "deployment_entity": "finance:ent_t3", "pipeline_ref": "crm:opp_t07", "references": ["crm:opp_t07"]}`
- **finance:ent_t1** [legal_entity] _Tidewater Energy Corp_ (2025-03-02T09:00:00Z)  
  `{"crm_account": "crm:acct_tec", "legal_name": "Tidewater Energy Corp"}`
- **finance:ent_t2** [legal_entity] _Tidewater Renewables LLC_ (2025-03-02T09:00:00Z)  
  `{"crm_account": "crm:acct_trn", "legal_name": "Tidewater Renewables LLC"}`
- **finance:ent_t3** [legal_entity] _Tidewater Offshore AS_ (2025-03-02T09:00:00Z)  
  `{"crm_account": "crm:acct_tof", "legal_name": "Tidewater Offshore AS"}`
- **finance:ent_t4** [legal_entity] _Calder Industrial Supply Ltd._ (2025-01-16T09:00:00Z)  
  `{"crm_account": "crm:acct_cal", "legal_name": "Calder Industrial Supply Ltd."}`
- **finance:ent_t5** [legal_entity] _Marlow EPC Contractors Inc._ (2026-07-11T09:00:00Z)  
  `{"crm_account": "crm:acct_mar", "legal_name": "Marlow EPC Contractors Inc."}`
- **finance:ent_t6** [legal_entity] _Tidewater Solar Ops LLC_ (2026-04-12T09:00:00Z)  
  `{"crm_account": "crm:acct_tso", "legal_name": "Tidewater Solar Ops LLC"}`
- **finance:ent_t7** [legal_entity] _Tidewater Analytics Inc._ (2026-06-19T09:00:00Z)  
  `{"crm_account": "crm:acct_tan", "legal_name": "Tidewater Analytics Inc."}`
- **finance:own_t1** [ownership_register] _Tidewater Energy Corp - subsidiaries_ (2026-01-05T09:00:00Z) — Tidewater Energy Corp (finance:ent_t1) owns 100% of Tidewater Renewables LLC (finance:ent_t2) and 100% of Tidewater Offshore AS (finance:ent_t3). Tidewater Renewables LLC owns 100% of Tidewater Solar Ops LLC (finance:ent_t6).  
  `{"holdings": [{"parent": "finance:ent_t1", "subsidiary": "finance:ent_t2"}, {"parent": "finance:ent_t1", "subsidiary": "finance:ent_t3"}, {"parent": "finance:ent_t2", "subsidiary": "finance:ent_t6"}], "references": ["finance:ent_t1", "finance:ent_t2", "finance:ent_t3", "finance:ent_t6"]}`
- **finance:rsl_t1** [reseller_agreement] _Calder Industrial Supply - authorised distributor_ (2025-01-16T10:00:00Z) — Calder Industrial Supply Ltd. (finance:ent_t4) is authorised to resell to Tidewater Offshore AS (finance:ent_t3) only.  
  `{"references": ["finance:ent_t4", "finance:ent_t3"], "registered_end_customers": ["finance:ent_t3"], "reseller": "finance:ent_t4"}`
