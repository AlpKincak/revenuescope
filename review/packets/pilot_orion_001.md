# Review packet — pilot_orion_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task pilot_orion_001_t01

- family: temporal | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report Orion group open pipeline under CURRENT ownership: include an open opportunity if its end customer is an Orion group company on the reporting date (2026-10-01), regardless of who owned that customer when the opportunity was created. Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: ACV of open pipeline in USD cents. Ownership changes take effect on the completion date stated in the transaction record: an acquired company is owned from and including its completion date; a sold company is no longer owned from and including its completion date. 'Orion group' means Orion Industrial Group and the companies it owns on the relevant date. Attribute by end customer (the account the opportunity is for).

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_orion_001_t02

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: at_creation | allowed_record_types: opportunity

> Report Orion group open pipeline under OWNERSHIP AT CREATION: include an open opportunity if its end customer was an Orion group company on the opportunity's creation date, even if ownership has changed since. Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: ACV of open pipeline in USD cents. Ownership changes take effect on the completion date stated in the transaction record: an acquired company is owned from and including its completion date; a sold company is no longer owned from and including its completion date. 'Orion group' means Orion Industrial Group and the companies it owns on the relevant date. Attribute by end customer (the account the opportunity is for).

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_orion_001_t03

- family: temporal | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report Orion's ACQUIRED open pipeline: open opportunities whose end customer is an Orion group company on the reporting date (2026-10-01) BUT was not an Orion group company on the opportunity's creation date (pipeline that arrived with an acquisition rather than being created under Orion ownership). Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: ACV of open pipeline in USD cents. Ownership changes take effect on the completion date stated in the transaction record: an acquired company is owned from and including its completion date; a sold company is no longer owned from and including its completion date. 'Orion group' means Orion Industrial Group and the companies it owns on the relevant date. Attribute by end customer (the account the opportunity is for).

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_kmc** [account] _Keel Marine_ (2024-10-01T09:10:00Z) — Marine controls, Bergen. Hierarchy cleared after the Starling transaction.  
  `{"account_name": "Keel Marine", "owner": "Ingrid Solberg", "parent_account": null}`
- **crm:acct_oig** [account] _Orion Industrial Group_ (2024-10-01T09:00:00Z) — Global parent.  
  `{"account_name": "Orion Industrial Group", "owner": "Hannah Cole", "parent_account": null}`
- **crm:acct_orb** [account] _Orion Robotics_ (2024-10-01T09:05:00Z) — Robotics division.  
  `{"account_name": "Orion Robotics", "owner": "Hannah Cole", "parent_account": "crm:acct_oig"}`
- **crm:acct_osw** [account] _Orionis Software_ (2026-04-28T10:00:00Z) — Software vendor, Munich.  
  `{"account_name": "Orionis Software", "owner": "Jamal Price", "parent_account": null}`
- **crm:acct_vsi** [account] _Vantage Sensors_ (2025-11-12T13:00:00Z) — Sensor maker, Austin TX. Account re-parented in CRM after the Orion deal.  
  `{"account_name": "Vantage Sensors", "owner": "Jamal Price", "parent_account": "crm:acct_oig"}`
- **crm:opp_501** [opportunity] _Orion Robotics - Predictive Maintenance_ (2026-02-10T15:00:00Z)  
  `{"account": "crm:acct_orb", "acv_usd_cents": 10000000, "created_date": "2026-02-10", "stage": "Proposal", "status": "open"}`
- **crm:opp_502** [opportunity] _Vantage - Sensor Fusion Analytics_ (2026-03-05T16:30:00Z)  
  `{"account": "crm:acct_vsi", "acv_usd_cents": 8000000, "created_date": "2026-03-05", "stage": "Negotiation", "status": "open"}`
- **crm:opp_503** [opportunity] _Vantage - Factory Telemetry_ (2026-06-15T11:20:00Z)  
  `{"account": "crm:acct_vsi", "acv_usd_cents": 4500000, "created_date": "2026-06-15", "stage": "Discovery", "status": "open"}`
- **crm:opp_504** [opportunity] _Keel Marine - Fleet Controls Dashboard_ (2026-01-20T10:00:00Z)  
  `{"account": "crm:acct_kmc", "acv_usd_cents": 7000000, "created_date": "2026-01-20", "stage": "Proposal", "status": "open"}`
- **crm:opp_505** [opportunity] _Keel Marine - Port Ops Add-on_ (2026-04-01T09:30:00Z)  
  `{"account": "crm:acct_kmc", "acv_usd_cents": 3000000, "created_date": "2026-04-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_506** [opportunity] _Orionis - Build Pipeline Insights_ (2026-05-01T14:45:00Z)  
  `{"account": "crm:acct_osw", "acv_usd_cents": 5500000, "created_date": "2026-05-01", "stage": "Discovery", "status": "open"}`
- **crm:opp_507** [opportunity] _Orion Robotics - Safety Module_ (2026-08-01T12:00:00Z)  
  `{"account": "crm:acct_orb", "acv_usd_cents": 4000000, "created_date": "2026-08-01", "stage": "Closed Won", "status": "closed_won"}`

## SLACK records

- **slack:msg_701** [message] _#corp-dev_ (2026-06-15T18:00:00Z) — Vantage Sensors deal closed today! As of June 15 Vantage is officially part of Orion Industrial Group.  
  `{"author": "Hannah Cole", "channel": "#corp-dev"}`
- **slack:msg_702** [message] _#nordics_ (2026-04-02T08:30:00Z) — Reminder: Keel Marine now belongs to Starling Capital (sale completed April 1). Keel opps stay in CRM but Keel is no longer an Orion company.  
  `{"author": "Ingrid Solberg", "channel": "#nordics"}`
- **slack:msg_703** [message] _#dach_ (2026-05-02T09:10:00Z) — Orionis Software is not part of Orion, it's an unrelated Munich software vendor. Please don't roll it up.  
  `{"author": "Jamal Price", "channel": "#dach", "references": ["crm:acct_osw"]}`
- **slack:msg_704** [message] _#corp-dev_ (2026-03-06T10:00:00Z) — Vantage opened a sensor fusion opportunity with us yesterday (crm:opp_502). They're still independent; the Orion acquisition talks are confidential.  
  `{"author": "Jamal Price", "channel": "#corp-dev", "references": ["crm:opp_502"]}`

## FINANCE records

- **finance:ent_01** [legal_entity] _Orion Industrial Group plc_ (2024-10-02T09:00:00Z)  
  `{"crm_account": "crm:acct_oig", "legal_name": "Orion Industrial Group plc"}`
- **finance:ent_02** [legal_entity] _Orion Robotics Ltd._ (2024-10-02T09:00:00Z)  
  `{"crm_account": "crm:acct_orb", "legal_name": "Orion Robotics Ltd."}`
- **finance:ent_03** [legal_entity] _Vantage Sensors Inc._ (2025-11-13T09:00:00Z)  
  `{"crm_account": "crm:acct_vsi", "legal_name": "Vantage Sensors Inc."}`
- **finance:ent_04** [legal_entity] _Keel Marine Controls AS_ (2024-10-02T09:00:00Z)  
  `{"crm_account": "crm:acct_kmc", "legal_name": "Keel Marine Controls AS"}`
- **finance:ent_05** [legal_entity] _Starling Capital Partners LP_ (2026-04-01T09:00:00Z)  
  `{"crm_account": null, "legal_name": "Starling Capital Partners LP"}`
- **finance:ent_06** [legal_entity] _Orionis Software GmbH_ (2026-04-29T09:00:00Z)  
  `{"crm_account": "crm:acct_osw", "legal_name": "Orionis Software GmbH"}`
- **finance:own_100** [ownership_register] _Orion group register at 2026-01-01_ (2026-01-02T09:00:00Z) — Subsidiaries of Orion Industrial Group plc (finance:ent_01) at 2026-01-01, 100% each: Orion Robotics Ltd. (finance:ent_02) and Keel Marine Controls AS (finance:ent_04).  
  `{"parent": "finance:ent_01", "references": ["finance:ent_01", "finance:ent_02", "finance:ent_04"], "subsidiaries": ["finance:ent_02", "finance:ent_04"]}`
- **finance:txn_201** [corporate_transaction] _Acquisition of Vantage Sensors Inc._ (2026-06-16T09:00:00Z) — Orion Industrial Group plc (finance:ent_01) acquired 100% of Vantage Sensors Inc. (finance:ent_03). Completion date 2026-06-15; ownership effective from and including the completion date.  
  `{"acquirer": "finance:ent_01", "effective_date": "2026-06-15", "references": ["finance:ent_01", "finance:ent_03"], "target": "finance:ent_03", "transaction_type": "acquisition"}`
- **finance:txn_202** [corporate_transaction] _Sale of Keel Marine Controls AS_ (2026-04-01T17:00:00Z) — Orion Industrial Group plc (finance:ent_01) sold 100% of Keel Marine Controls AS (finance:ent_04) to Starling Capital Partners LP (finance:ent_05). Completion date 2026-04-01; Orion's ownership ends at the start of the completion date, and Starling owns Keel from and including 2026-04-01.  
  `{"buyer": "finance:ent_05", "effective_date": "2026-04-01", "references": ["finance:ent_01", "finance:ent_04", "finance:ent_05"], "seller": "finance:ent_01", "target": "finance:ent_04", "transaction_type": "divestiture"}`
