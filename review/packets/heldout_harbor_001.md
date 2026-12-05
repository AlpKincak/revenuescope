# Review packet — heldout_harbor_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_harbor_001_t01

- family: commercial | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Harbor group END-CUSTOMER open pipeline: every open opportunity deployed at a Harbor group company, whoever the contracting party is. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Harbor group' means Harbor Foods Group plc and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Harbor group company, INCLUDING a group-owned distributor. Indirect sale: the contracting party is an outside (non-group) distributor authorised to resell to that end customer.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_harbor_001_t02

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Harbor group DIRECT-SALES open pipeline: open opportunities deployed at a Harbor group company whose contracting party is also a Harbor group company. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Harbor group' means Harbor Foods Group plc and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Harbor group company, INCLUDING a group-owned distributor. Indirect sale: the contracting party is an outside (non-group) distributor authorised to resell to that end customer.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_harbor_001_t03

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Harbor group INDIRECT-SALES open pipeline: open opportunities deployed at a Harbor group company whose contracting party is an outside distributor authorised to resell to that end customer. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Harbor group' means Harbor Foods Group plc and every company it owns directly or indirectly on the reporting date. The end customer is the company where the product is deployed; the contracting party is the company billed. Direct sale: the contracting party is a Harbor group company, INCLUDING a group-owned distributor. Indirect sale: the contracting party is an outside (non-group) distributor authorised to resell to that end customer.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_hfg** [account] _Harbor Foods Group_ (2025-03-10T09:00:00Z) — Food group, Bristol.  
  `{"account_name": "Harbor Foods Group", "account_type": "customer", "owner": "Nina Clarke", "parent_account": null}`
- **crm:acct_hfr** [account] _Harbor Foods Retail_ (2025-03-10T09:05:00Z) — Grocery retail arm.  
  `{"account_name": "Harbor Foods Retail", "account_type": "customer", "owner": "Nina Clarke", "parent_account": "crm:acct_hfg"}`
- **crm:acct_hk** [account] _Harbor Kitchens_ (2025-11-03T09:00:00Z) — Prepared-meals kitchens.  
  `{"account_name": "Harbor Kitchens", "account_type": "customer", "owner": "Nina Clarke", "parent_account": null}`
- **crm:acct_htc** [account] _Harbor Trading_ (2025-03-10T09:10:00Z) — Distribution partner.  
  `{"account_name": "Harbor Trading", "account_type": "partner", "owner": "Tariq Aziz", "parent_account": null}`
- **crm:acct_hvc** [account] _Harborview Capital_ (2026-05-28T09:00:00Z) — Investment firm, London.  
  `{"account_name": "Harborview Capital", "account_type": "customer", "owner": "Nina Clarke", "parent_account": null}`
- **crm:acct_nwd** [account] _Northwind Distributors_ (2025-01-20T09:00:00Z) — Foodservice tech distributor.  
  `{"account_name": "Northwind Distributors", "account_type": "partner", "owner": "Tariq Aziz", "parent_account": null}`
- **crm:acct_ssg** [account] _Seaside Grocers_ (2026-06-25T09:00:00Z) — Independent grocer chain, Cornwall.  
  `{"account_name": "Seaside Grocers", "account_type": "customer", "owner": "Tariq Aziz", "parent_account": null}`
- **crm:opp_h01** [opportunity] _Harbor Foods Retail - Store Replenishment AI_ (2026-05-04T14:00:00Z) — Harbor Foods Retail signs and is billed directly; deployment at its own stores.  
  `{"account": "crm:acct_hfr", "acv_usd_cents": 8000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_h02** [opportunity] _Northwind - Kitchen Yield Analytics (resale)_ (2026-06-18T10:00:00Z) — Partner deal for Harbor Kitchens; Northwind places the order.  
  `{"account": "crm:acct_nwd", "acv_usd_cents": 4500000, "stage": "Negotiation", "status": "open"}`
- **crm:opp_h03** [opportunity] _Harbor Trading - Seaside Shelf Analytics (resale)_ (2026-07-07T11:30:00Z) — Harbor Trading reselling to Seaside Grocers.  
  `{"account": "crm:acct_htc", "acv_usd_cents": 6000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_h04** [opportunity] _Harbor Trading - Retail Pricing Engine_ (2026-07-29T15:00:00Z) — Ordered through Harbor Trading for deployment at Harbor Foods Retail.  
  `{"account": "crm:acct_htc", "acv_usd_cents": 3000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_h05** [opportunity] _Northwind - Internal CRM Analytics_ (2026-08-14T09:00:00Z) — Northwind's own use.  
  `{"account": "crm:acct_nwd", "acv_usd_cents": 2500000, "stage": "Discovery", "status": "open"}`
- **crm:opp_h06** [opportunity] _Harborview Capital - Portfolio Dashboards_ (2026-06-02T13:00:00Z)  
  `{"account": "crm:acct_hvc", "acv_usd_cents": 7000000, "stage": "Discovery", "status": "open"}`
- **crm:opp_h07** [opportunity] _Harbor Kitchens - Food Safety Logs_ (2026-02-09T10:00:00Z)  
  `{"account": "crm:acct_hk", "acv_usd_cents": 1500000, "stage": "Closed Lost", "status": "closed_lost"}`
- **crm:opp_h08** [opportunity] _Harbor Foods Group - Group Finance Planning_ (2026-09-01T16:00:00Z) — Harbor Foods Group plc signs and is billed directly; used by group finance.  
  `{"account": "crm:acct_hfg", "acv_usd_cents": 5000000, "stage": "Proposal", "status": "open"}`

## SLACK records

- **slack:msg_h1** [message] _#food-accounts_ (2026-07-30T09:00:00Z) — Note on crm:opp_h04: Harbor Trading is Harbor Foods Group's own trading/distribution company. They're placing the pricing engine order for Harbor Foods Retail.  
  `{"author": "Tariq Aziz", "channel": "#food-accounts", "references": ["crm:opp_h04"]}`
- **slack:msg_h2** [message] _#food-accounts_ (2026-07-08T09:00:00Z) — crm:opp_h03 is Harbor Trading reselling shelf analytics to Seaside Grocers, an independent chain. Seaside is not part of Harbor.  
  `{"author": "Tariq Aziz", "channel": "#food-accounts", "references": ["crm:opp_h03"]}`
- **slack:msg_h3** [message] _#food-accounts_ (2026-06-19T10:00:00Z) — Northwind is the authorised distributor for Harbor Kitchens; crm:opp_h02 deploys at the Harbor Kitchens sites.  
  `{"author": "Nina Clarke", "channel": "#food-accounts", "references": ["crm:opp_h02"]}`
- **slack:msg_h4** [message] _#food-accounts_ (2026-06-03T12:00:00Z) — Harborview Capital is an investment firm with no link to Harbor Foods.  
  `{"author": "Nina Clarke", "channel": "#food-accounts", "references": ["crm:acct_hvc"]}`

## FINANCE records

- **finance:bk_h02** [booking_draft] _BK-H02 Kitchen Yield Analytics_ (2026-06-20T09:00:00Z) — Booking draft for crm:opp_h02.  
  `{"acv_usd_cents": 4500000, "bill_to": "finance:le_h5", "deploy_at": "finance:le_h6", "pipeline_ref": "crm:opp_h02", "references": ["crm:opp_h02"]}`
- **finance:bk_h03** [booking_draft] _BK-H03 Seaside Shelf Analytics_ (2026-07-09T09:00:00Z) — Booking draft for crm:opp_h03.  
  `{"acv_usd_cents": 6000000, "bill_to": "finance:le_h3", "deploy_at": "finance:le_h4", "pipeline_ref": "crm:opp_h03", "references": ["crm:opp_h03"]}`
- **finance:bk_h04** [booking_draft] _BK-H04 Retail Pricing Engine_ (2026-07-31T09:00:00Z) — Booking draft for crm:opp_h04.  
  `{"acv_usd_cents": 3000000, "bill_to": "finance:le_h3", "deploy_at": "finance:le_h2", "pipeline_ref": "crm:opp_h04", "references": ["crm:opp_h04"]}`
- **finance:bk_h05** [booking_draft] _BK-H05 Internal CRM Analytics_ (2026-08-15T09:00:00Z) — Booking draft for crm:opp_h05.  
  `{"acv_usd_cents": 2500000, "bill_to": "finance:le_h5", "deploy_at": "finance:le_h5", "pipeline_ref": "crm:opp_h05", "references": ["crm:opp_h05"]}`
- **finance:le_h1** [legal_entity] _Harbor Foods Group plc_ (2025-03-11T09:00:00Z)  
  `{"crm_account": "crm:acct_hfg", "legal_name": "Harbor Foods Group plc"}`
- **finance:le_h2** [legal_entity] _Harbor Foods Retail Ltd_ (2025-03-11T09:00:00Z)  
  `{"crm_account": "crm:acct_hfr", "legal_name": "Harbor Foods Retail Ltd"}`
- **finance:le_h3** [legal_entity] _Harbor Trading Co. Ltd_ (2025-03-11T09:00:00Z)  
  `{"crm_account": "crm:acct_htc", "legal_name": "Harbor Trading Co. Ltd"}`
- **finance:le_h4** [legal_entity] _Seaside Grocers Inc._ (2026-06-26T09:00:00Z)  
  `{"crm_account": "crm:acct_ssg", "legal_name": "Seaside Grocers Inc."}`
- **finance:le_h5** [legal_entity] _Northwind Distributors Ltd_ (2025-01-21T09:00:00Z)  
  `{"crm_account": "crm:acct_nwd", "legal_name": "Northwind Distributors Ltd"}`
- **finance:le_h6** [legal_entity] _Harbor Kitchens Ltd_ (2025-11-04T09:00:00Z)  
  `{"crm_account": "crm:acct_hk", "legal_name": "Harbor Kitchens Ltd"}`
- **finance:le_h7** [legal_entity] _Harborview Capital LLP_ (2026-05-29T09:00:00Z)  
  `{"crm_account": "crm:acct_hvc", "legal_name": "Harborview Capital LLP"}`
- **finance:own_h1** [ownership_register] _Harbor Foods Group plc - group structure_ (2026-01-04T09:00:00Z) — Harbor Foods Group plc (finance:le_h1) owns 100% of Harbor Foods Retail Ltd (finance:le_h2) and 100% of Harbor Trading Co. Ltd (finance:le_h3). Harbor Foods Retail Ltd owns 100% of Harbor Kitchens Ltd (finance:le_h6).  
  `{"holdings": [{"parent": "finance:le_h1", "subsidiary": "finance:le_h2"}, {"parent": "finance:le_h1", "subsidiary": "finance:le_h3"}, {"parent": "finance:le_h2", "subsidiary": "finance:le_h6"}], "references": ["finance:le_h1", "finance:le_h2", "finance:le_h3", "finance:le_h6"]}`
- **finance:rsl_h1** [reseller_agreement] _Authorised resellers register_ (2026-01-04T10:00:00Z) — Northwind Distributors Ltd (finance:le_h5) is authorised to resell to Harbor Kitchens Ltd (finance:le_h6). Harbor Trading Co. Ltd (finance:le_h3) is authorised to resell to Seaside Grocers Inc. (finance:le_h4).  
  `{"authorisations": [{"end_customer": "finance:le_h6", "reseller": "finance:le_h5"}, {"end_customer": "finance:le_h4", "reseller": "finance:le_h3"}], "references": ["finance:le_h5", "finance:le_h6", "finance:le_h3", "finance:le_h4"]}`
