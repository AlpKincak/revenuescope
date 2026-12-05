# Review packet — heldout_kestrel_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_kestrel_001_t01

- family: commercial | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report Kestrel group CONTRACTING-PARTY open pipeline (billing exposure): every open opportunity whose contracting party is a Kestrel group company, regardless of where it is deployed (including purchases made on behalf of companies outside the group). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Kestrel group' means Kestrel Hospitality Group plc and every company it owns directly or indirectly on the reporting date; franchisees are group companies only if owned. The contracting party is the company that signs and is billed; the end customer is the company where the product is deployed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_kestrel_001_t02

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report Kestrel group END-CUSTOMER open pipeline: every open opportunity deployed at a Kestrel group company, whoever the contracting party is (the company itself, Kestrel Procurement, or an outside distributor). Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Kestrel group' means Kestrel Hospitality Group plc and every company it owns directly or indirectly on the reporting date; franchisees are group companies only if owned. The contracting party is the company that signs and is billed; the end customer is the company where the product is deployed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_kestrel_001_t03

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report Kestrel group ON-BEHALF-OF open pipeline: open opportunities whose contracting party is a Kestrel group company but whose end customer is NOT a Kestrel group company. Reporting date 2026-10-01. Include only opportunities with status open on the reporting date. Metric: ACV of open pipeline in USD cents. Count each underlying opportunity once. 'Kestrel group' means Kestrel Hospitality Group plc and every company it owns directly or indirectly on the reporting date; franchisees are group companies only if owned. The contracting party is the company that signs and is billed; the end customer is the company where the product is deployed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_bwi** [account] _Brightwater Inns_ (2025-09-15T09:00:00Z) — Kestrel-branded franchise hotels, Cornwall.  
  `{"account_name": "Brightwater Inns", "account_type": "customer", "owner": "Felix Grant", "parent_account": null}`
- **crm:acct_hal** [account] _Halcyon Distribution_ (2025-01-10T09:00:00Z) — Hospitality tech distributor.  
  `{"account_name": "Halcyon Distribution", "account_type": "partner", "owner": "Felix Grant", "parent_account": null}`
- **crm:acct_kac** [account] _Kestrel Air Charter_ (2026-04-28T09:00:00Z) — Private aviation, Farnborough.  
  `{"account_name": "Kestrel Air Charter", "account_type": "customer", "owner": "Felix Grant", "parent_account": null}`
- **crm:acct_khg** [account] _Kestrel Hospitality Group_ (2025-02-01T09:00:00Z) — Hotel group, London.  
  `{"account_name": "Kestrel Hospitality Group", "account_type": "customer", "owner": "Amara Osei", "parent_account": null}`
- **crm:acct_khu** [account] _Kestrel Hotels UK_ (2025-02-01T09:05:00Z) — UK hotel operating company.  
  `{"account_name": "Kestrel Hotels UK", "account_type": "customer", "owner": "Amara Osei", "parent_account": "crm:acct_khg"}`
- **crm:acct_kps** [account] _Kestrel Procurement_ (2025-06-10T09:00:00Z) — Central purchasing entity. Buys for group hotels and for franchise partners.  
  `{"account_name": "Kestrel Procurement", "account_type": "customer", "owner": "Amara Osei", "parent_account": null}`
- **crm:acct_krs** [account] _Kestrel Resorts Spain_ (2026-02-02T09:00:00Z) — Resort operator, Marbella.  
  `{"account_name": "Kestrel Resorts Spain", "account_type": "customer", "owner": "Amara Osei", "parent_account": null}`
- **crm:opp_k01** [opportunity] _Kestrel Hotels UK - Revenue Management Suite_ (2026-04-14T13:00:00Z) — Kestrel Hotels UK will sign and be billed directly; deployment across its UK hotels.  
  `{"account": "crm:acct_khu", "acv_usd_cents": 7000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_k02** [opportunity] _Kestrel Procurement - Housekeeping Analytics (UK hotels)_ (2026-05-20T10:30:00Z) — Ordered by Kestrel Procurement for the UK hotel estate.  
  `{"account": "crm:acct_kps", "acv_usd_cents": 5500000, "stage": "Negotiation", "status": "open"}`
- **crm:opp_k03** [opportunity] _Kestrel Procurement - Guest Wi-Fi Insights (Brightwater)_ (2026-06-09T15:10:00Z) — Ordered by Kestrel Procurement; deployment at Brightwater Inns properties.  
  `{"account": "crm:acct_kps", "acv_usd_cents": 4000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_k04** [opportunity] _Halcyon - Energy Monitoring (resale)_ (2026-07-01T11:45:00Z) — Distributor deal, Halcyon places the order.  
  `{"account": "crm:acct_hal", "acv_usd_cents": 6000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_k05** [opportunity] _Kestrel Air Charter - Fleet Utilisation BI_ (2026-05-02T09:20:00Z)  
  `{"account": "crm:acct_kac", "acv_usd_cents": 9000000, "stage": "Discovery", "status": "open"}`
- **crm:opp_k06** [opportunity] _Brightwater Inns - Booking Engine Analytics_ (2026-08-18T14:00:00Z) — Brightwater will sign and pay for this one directly.  
  `{"account": "crm:acct_bwi", "acv_usd_cents": 2500000, "stage": "Discovery", "status": "open"}`
- **crm:opp_k07** [opportunity] _Kestrel Procurement - Spa Scheduling (Spain)_ (2026-09-03T10:00:00Z) — Ordered by Kestrel Procurement for the Marbella resort.  
  `{"account": "crm:acct_kps", "acv_usd_cents": 3000000, "stage": "Proposal", "status": "open"}`
- **crm:opp_k08** [opportunity] _Kestrel Procurement - Minibar IoT (Brightwater)_ (2026-03-01T10:00:00Z) — Lost; franchisee chose an incumbent.  
  `{"account": "crm:acct_kps", "acv_usd_cents": 1800000, "stage": "Closed Lost", "status": "closed_lost"}`

## SLACK records

- **slack:msg_k1** [message] _#hospitality_ (2026-06-10T09:00:00Z) — Clarifying crm:opp_k03: Kestrel Procurement is the buyer and gets the invoice, but the Wi-Fi insights go live at Brightwater Inns. Brightwater is a franchisee: it flies the Kestrel brand but Kestrel does not own it.  
  `{"author": "Amara Osei", "channel": "#hospitality", "references": ["crm:opp_k03"]}`
- **slack:msg_k2** [message] _#hospitality_ (2026-07-02T08:30:00Z) — Halcyon is the authorised reseller for Kestrel Hotels UK. crm:opp_k04 is energy monitoring for the UK hotels.  
  `{"author": "Felix Grant", "channel": "#hospitality", "references": ["crm:opp_k04"]}`
- **slack:msg_k3** [message] _#hospitality_ (2026-05-03T12:00:00Z) — Kestrel Air Charter has nothing to do with Kestrel Hospitality, it's a private aviation firm.  
  `{"author": "Felix Grant", "channel": "#hospitality", "references": ["crm:acct_kac"]}`
- **slack:msg_k4** [message] _#hospitality_ (2026-09-04T16:00:00Z) — Marbella spa scheduling (crm:opp_k07) is for Kestrel Resorts Spain, which sits under Kestrel Hotels UK.  
  `{"author": "Amara Osei", "channel": "#hospitality", "references": ["crm:opp_k07"]}`

## FINANCE records

- **finance:ent_k1** [legal_entity] _Kestrel Hospitality Group plc_ (2025-02-02T09:00:00Z)  
  `{"crm_account": "crm:acct_khg", "legal_name": "Kestrel Hospitality Group plc"}`
- **finance:ent_k2** [legal_entity] _Kestrel Hotels UK Ltd_ (2025-02-02T09:00:00Z)  
  `{"crm_account": "crm:acct_khu", "legal_name": "Kestrel Hotels UK Ltd"}`
- **finance:ent_k3** [legal_entity] _Kestrel Procurement Services LLC_ (2025-06-11T09:00:00Z)  
  `{"crm_account": "crm:acct_kps", "legal_name": "Kestrel Procurement Services LLC"}`
- **finance:ent_k4** [legal_entity] _Brightwater Inns Ltd_ (2025-09-16T09:00:00Z)  
  `{"crm_account": "crm:acct_bwi", "legal_name": "Brightwater Inns Ltd"}`
- **finance:ent_k5** [legal_entity] _Halcyon Distribution Ltd_ (2025-01-11T09:00:00Z)  
  `{"crm_account": "crm:acct_hal", "legal_name": "Halcyon Distribution Ltd"}`
- **finance:ent_k6** [legal_entity] _Kestrel Air Charter Ltd_ (2026-04-29T09:00:00Z)  
  `{"crm_account": "crm:acct_kac", "legal_name": "Kestrel Air Charter Ltd"}`
- **finance:ent_k7** [legal_entity] _Kestrel Resorts Spain SL_ (2026-02-03T09:00:00Z)  
  `{"crm_account": "crm:acct_krs", "legal_name": "Kestrel Resorts Spain SL"}`
- **finance:own_k1** [ownership_register] _Kestrel Hospitality Group plc - group structure_ (2026-02-03T10:00:00Z) — Kestrel Hospitality Group plc (finance:ent_k1) owns 100% of Kestrel Hotels UK Ltd (finance:ent_k2) and 100% of Kestrel Procurement Services LLC (finance:ent_k3). Kestrel Hotels UK Ltd owns 100% of Kestrel Resorts Spain SL (finance:ent_k7). Franchisees, including Brightwater Inns Ltd (finance:ent_k4), are independently owned and are not group companies.  
  `{"holdings": [{"parent": "finance:ent_k1", "subsidiary": "finance:ent_k2"}, {"parent": "finance:ent_k1", "subsidiary": "finance:ent_k3"}, {"parent": "finance:ent_k2", "subsidiary": "finance:ent_k7"}], "references": ["finance:ent_k1", "finance:ent_k2", "finance:ent_k3", "finance:ent_k7", "finance:ent_k4"]}`
- **finance:po_k02** [purchase_order_draft] _PO draft - Housekeeping Analytics_ (2026-05-22T09:00:00Z) — Draft PO for crm:opp_k02.  
  `{"acv_usd_cents": 5500000, "bill_to": "finance:ent_k3", "deploy_at": "finance:ent_k2", "pipeline_ref": "crm:opp_k02", "references": ["crm:opp_k02"]}`
- **finance:po_k03** [purchase_order_draft] _PO draft - Guest Wi-Fi Insights_ (2026-06-11T09:00:00Z) — Draft PO for crm:opp_k03.  
  `{"acv_usd_cents": 4000000, "bill_to": "finance:ent_k3", "deploy_at": "finance:ent_k4", "pipeline_ref": "crm:opp_k03", "references": ["crm:opp_k03"]}`
- **finance:po_k04** [purchase_order_draft] _PO draft - Energy Monitoring_ (2026-07-03T09:00:00Z) — Draft PO for crm:opp_k04.  
  `{"acv_usd_cents": 6000000, "bill_to": "finance:ent_k5", "deploy_at": "finance:ent_k2", "pipeline_ref": "crm:opp_k04", "references": ["crm:opp_k04"]}`
- **finance:po_k07** [purchase_order_draft] _PO draft - Spa Scheduling_ (2026-09-05T09:00:00Z) — Draft PO for crm:opp_k07.  
  `{"acv_usd_cents": 3000000, "bill_to": "finance:ent_k3", "deploy_at": "finance:ent_k7", "pipeline_ref": "crm:opp_k07", "references": ["crm:opp_k07"]}`
- **finance:rsl_k1** [reseller_agreement] _Halcyon Distribution - authorised reseller_ (2025-01-11T10:00:00Z) — Halcyon Distribution Ltd (finance:ent_k5) is an authorised reseller to Kestrel Hotels UK Ltd (finance:ent_k2).  
  `{"references": ["finance:ent_k5", "finance:ent_k2"], "registered_end_customers": ["finance:ent_k2"], "reseller": "finance:ent_k5"}`
