# Review packet — pilot_helix_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task pilot_helix_001_t01

- family: commercial | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Helix Holdings group end-customer open pipeline: include every open opportunity whose end customer is a Helix Holdings group company, regardless of who the contracting party is (direct, group shared-service centre, or outside distributor). Exclude opportunities whose end customer is outside the group. Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: annual contract value (ACV) of open pipeline in USD cents (pipeline value, not recognized revenue). Count each underlying opportunity once even if several systems reference it. 'Helix Holdings group' means Helix Holdings plc and every company it owns directly or indirectly on the reporting date. The end customer is the company that deploys the product; the contracting party is the company that signs and is billed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_helix_001_t02

- family: commercial | difficulty: 4 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Helix Holdings group direct-sales open pipeline: include open opportunities whose end customer is a Helix Holdings group company AND whose contracting party is also a Helix Holdings group company (the same company or another group company, such as a group shared-service centre). Exclude deals contracted through any outside distributor or reseller. Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: annual contract value (ACV) of open pipeline in USD cents (pipeline value, not recognized revenue). Count each underlying opportunity once even if several systems reference it. 'Helix Holdings group' means Helix Holdings plc and every company it owns directly or indirectly on the reporting date. The end customer is the company that deploys the product; the contracting party is the company that signs and is billed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task pilot_helix_001_t03

- family: commercial | difficulty: 3 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: opportunity

> Report the Helix Holdings group indirect-sales open pipeline: include only open opportunities whose end customer is a Helix Holdings group company, whose contracting party is an outside distributor or reseller (not a group company), and where that distributor is an authorised reseller to that end customer. Reporting date 2026-10-01. Include only opportunities whose status is open on the reporting date. Metric: annual contract value (ACV) of open pipeline in USD cents (pipeline value, not recognized revenue). Count each underlying opportunity once even if several systems reference it. 'Helix Holdings group' means Helix Holdings plc and every company it owns directly or indirectly on the reporting date. The end customer is the company that deploys the product; the contracting party is the company that signs and is billed.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_bss** [account] _Brightpath SSC_ (2026-01-14T09:00:00Z) — Shared service centre, Leeds.  
  `{"account_name": "Brightpath SSC", "account_type": "customer", "owner": "Tom Okafor", "parent_account": null}`
- **crm:acct_cvl** [account] _Corvane Logistics_ (2026-06-03T11:00:00Z) — Logistics operator, Rotterdam.  
  `{"account_name": "Corvane Logistics", "account_type": "customer", "owner": "Lena Vogt", "parent_account": null}`
- **crm:acct_hdx** [account] _Helix Diagnostics_ (2025-09-01T10:05:00Z) — US diagnostics business.  
  `{"account_name": "Helix Diagnostics", "account_type": "customer", "owner": "Sofia Marchetti", "parent_account": "crm:acct_hhd"}`
- **crm:acct_hhd** [account] _Helix Holdings_ (2025-09-01T10:00:00Z) — UK-listed parent company.  
  `{"account_name": "Helix Holdings", "account_type": "customer", "owner": "Sofia Marchetti", "parent_account": null}`
- **crm:acct_hhp** [account] _Helix Health Partners_ (2026-05-20T15:30:00Z) — Clinic network, Denver CO.  
  `{"account_name": "Helix Health Partners", "account_type": "customer", "owner": "Ray Dominguez", "parent_account": null}`
- **crm:acct_nbs** [account] _Northbridge Systems_ (2025-04-02T08:00:00Z) — DACH channel partner (distributor).  
  `{"account_name": "Northbridge Systems", "account_type": "partner", "owner": "Lena Vogt", "parent_account": null}`
- **crm:opp_2101** [opportunity] _Helix Diagnostics - Assay QC Suite_ (2026-06-10T14:00:00Z) — Enterprise QC analytics for US assay lines.  
  `{"account": "crm:acct_hdx", "acv_usd_cents": 15000000, "owner": "Sofia Marchetti", "stage": "Proposal", "status": "open"}`
- **crm:opp_2102** [opportunity] _Northbridge - DACH Lab Analytics_ (2026-07-22T09:15:00Z) — Partner-registered deal. End user per partner registration: HLG.  
  `{"account": "crm:acct_nbs", "acv_usd_cents": 9000000, "owner": "Lena Vogt", "stage": "Negotiation", "status": "open"}`
- **crm:opp_2103** [opportunity] _Brightpath - Lab Automation Seats_ (2026-08-05T13:40:00Z) — Seats for lab automation module. Ordered centrally by Brightpath.  
  `{"account": "crm:acct_bss", "acv_usd_cents": 4000000, "owner": "Tom Okafor", "stage": "Proposal", "status": "open"}`
- **crm:opp_2104** [opportunity] _Helix Health Partners - Clinic Scheduling_ (2026-07-01T16:20:00Z) — Scheduling analytics for 14 clinics.  
  `{"account": "crm:acct_hhp", "acv_usd_cents": 11000000, "owner": "Ray Dominguez", "stage": "Discovery", "status": "open"}`
- **crm:opp_2105** [opportunity] _Northbridge - Internal Service Desk_ (2026-08-12T10:10:00Z) — Northbridge's own service desk team.  
  `{"account": "crm:acct_nbs", "acv_usd_cents": 6000000, "owner": "Lena Vogt", "stage": "Discovery", "status": "open"}`
- **crm:opp_2106** [opportunity] _Northbridge - Warehouse Analytics (CVL)_ (2026-09-01T08:45:00Z) — Partner-registered deal. End user per partner registration: CVL.  
  `{"account": "crm:acct_nbs", "acv_usd_cents": 7500000, "owner": "Lena Vogt", "stage": "Proposal", "status": "open"}`
- **crm:opp_2107** [opportunity] _Helix Diagnostics - Field Service Add-on_ (2026-03-15T12:00:00Z) — Lost to competitor on price.  
  `{"account": "crm:acct_hdx", "acv_usd_cents": 5000000, "owner": "Sofia Marchetti", "stage": "Closed Lost", "status": "closed_lost"}`

## SLACK records

- **slack:msg_301** [message] _#dach-partners_ (2026-07-23T07:55:00Z) — Northbridge registered the DACH lab analytics deal (crm:opp_2102). HLG = Helix Labs GmbH, the Heidelberg lab. Northbridge is their authorised reseller, so the order comes through Northbridge.  
  `{"author": "Lena Vogt", "channel": "#dach-partners", "references": ["crm:opp_2102"]}`
- **slack:msg_302** [message] _#uk-accounts_ (2026-08-06T09:12:00Z) — Context on crm:opp_2103: Brightpath is Helix's in-house shared service centre, they sign software orders on behalf of group companies. These lab automation seats are for the Heidelberg lab.  
  `{"author": "Tom Okafor", "channel": "#uk-accounts", "references": ["crm:opp_2103"]}`
- **slack:msg_303** [message] _#us-healthcare_ (2026-07-02T18:01:00Z) — Helix Health Partners pinged again about scheduling. For the record: they are a Denver clinic network with no relation to Helix Holdings or Helix Diagnostics. Same word in the name, different company.  
  `{"author": "Ray Dominguez", "channel": "#us-healthcare", "references": ["crm:acct_hhp"]}`
- **slack:msg_304** [message] _#dach-partners_ (2026-09-02T10:30:00Z) — CVL on crm:opp_2106 is Corvane Logistics in Rotterdam. Another Northbridge resale, nothing to do with Helix.  
  `{"author": "Lena Vogt", "channel": "#dach-partners", "references": ["crm:opp_2106"]}`
- **slack:msg_305** [message] _#dach-partners_ (2026-08-12T11:00:00Z) — crm:opp_2105 is Northbridge buying service desk seats for their own staff, not a resale.  
  `{"author": "Lena Vogt", "channel": "#dach-partners", "references": ["crm:opp_2105"]}`
- **slack:msg_306** [message] _#us-healthcare_ (2026-03-16T15:00:00Z) — Bad news, we lost the Helix Diagnostics field service add-on (crm:opp_2107). Marking closed lost.  
  `{"author": "Sofia Marchetti", "channel": "#us-healthcare", "references": ["crm:opp_2107"]}`

## FINANCE records

- **finance:le_01** [legal_entity] _Helix Holdings plc_ (2025-09-02T09:00:00Z)  
  `{"country": "GB", "crm_account": "crm:acct_hhd", "legal_name": "Helix Holdings plc"}`
- **finance:le_02** [legal_entity] _Helix Diagnostics Inc._ (2025-09-02T09:00:00Z)  
  `{"country": "US", "crm_account": "crm:acct_hdx", "legal_name": "Helix Diagnostics Inc."}`
- **finance:le_03** [legal_entity] _Helix Labs GmbH_ (2026-07-24T09:00:00Z)  
  `{"country": "DE", "crm_account": null, "legal_name": "Helix Labs GmbH"}`
- **finance:le_04** [legal_entity] _Northbridge Systems AG_ (2025-04-03T09:00:00Z)  
  `{"country": "CH", "crm_account": "crm:acct_nbs", "legal_name": "Northbridge Systems AG"}`
- **finance:le_05** [legal_entity] _Helix Health Partners LLC_ (2026-05-21T09:00:00Z)  
  `{"country": "US", "crm_account": "crm:acct_hhp", "legal_name": "Helix Health Partners LLC"}`
- **finance:le_06** [legal_entity] _Corvane Logistics SE_ (2026-06-04T09:00:00Z)  
  `{"country": "NL", "crm_account": "crm:acct_cvl", "legal_name": "Corvane Logistics SE"}`
- **finance:le_07** [legal_entity] _Brightpath Shared Services Ltd._ (2026-01-15T09:00:00Z)  
  `{"country": "GB", "crm_account": "crm:acct_bss", "legal_name": "Brightpath Shared Services Ltd."}`
- **finance:own_01** [ownership_register] _Helix Holdings plc - group register_ (2026-01-15T10:00:00Z) — Direct subsidiaries of Helix Holdings plc (100%): Helix Diagnostics Inc. (finance:le_02) and Brightpath Shared Services Ltd. (finance:le_07). No other direct holdings.  
  `{"parent": "finance:le_01", "references": ["finance:le_01", "finance:le_02", "finance:le_07"], "subsidiaries": ["finance:le_02", "finance:le_07"]}`
- **finance:own_02** [ownership_register] _Helix Diagnostics Inc. - subsidiaries_ (2026-01-15T10:05:00Z) — Helix Diagnostics Inc. (finance:le_02) holds 100% of Helix Labs GmbH (finance:le_03), Heidelberg.  
  `{"parent": "finance:le_02", "references": ["finance:le_02", "finance:le_03"], "subsidiaries": ["finance:le_03"]}`
- **finance:qte_11** [quote_draft] _Q-11 Assay QC Suite_ (2026-06-12T09:00:00Z) — Draft quote for pipeline opportunity crm:opp_2101.  
  `{"acv_usd_cents": 15000000, "bill_to": "finance:le_02", "deployment_entity": "finance:le_02", "pipeline_ref": "crm:opp_2101", "references": ["crm:opp_2101"]}`
- **finance:qte_12** [quote_draft] _Q-12 DACH Lab Analytics_ (2026-07-24T09:30:00Z) — Draft quote for pipeline opportunity crm:opp_2102. Billed to the reseller.  
  `{"acv_usd_cents": 9000000, "bill_to": "finance:le_04", "deployment_entity": "finance:le_03", "pipeline_ref": "crm:opp_2102", "references": ["crm:opp_2102"]}`
- **finance:qte_13** [quote_draft] _Q-13 Lab Automation Seats_ (2026-08-06T09:30:00Z) — Draft quote for pipeline opportunity crm:opp_2103.  
  `{"acv_usd_cents": 4000000, "bill_to": "finance:le_07", "deployment_entity": "finance:le_03", "pipeline_ref": "crm:opp_2103", "references": ["crm:opp_2103"]}`
- **finance:qte_14** [quote_draft] _Q-14 Clinic Scheduling_ (2026-07-03T09:30:00Z) — Draft quote for pipeline opportunity crm:opp_2104.  
  `{"acv_usd_cents": 11000000, "bill_to": "finance:le_05", "deployment_entity": "finance:le_05", "pipeline_ref": "crm:opp_2104", "references": ["crm:opp_2104"]}`
- **finance:qte_15** [quote_draft] _Q-15 Internal Service Desk_ (2026-08-13T09:30:00Z) — Draft quote for pipeline opportunity crm:opp_2105.  
  `{"acv_usd_cents": 6000000, "bill_to": "finance:le_04", "deployment_entity": "finance:le_04", "pipeline_ref": "crm:opp_2105", "references": ["crm:opp_2105"]}`
- **finance:qte_16** [quote_draft] _Q-16 Warehouse Analytics_ (2026-09-02T09:30:00Z) — Draft quote for pipeline opportunity crm:opp_2106. Billed to the reseller.  
  `{"acv_usd_cents": 7500000, "bill_to": "finance:le_04", "deployment_entity": "finance:le_06", "pipeline_ref": "crm:opp_2106", "references": ["crm:opp_2106"]}`
- **finance:rsl_01** [reseller_agreement] _Northbridge Systems AG - authorised reseller_ (2025-04-03T10:00:00Z) — Northbridge Systems AG (finance:le_04) is authorised to resell to registered end customers: Helix Labs GmbH (finance:le_03) and Corvane Logistics SE (finance:le_06).  
  `{"references": ["finance:le_04", "finance:le_03", "finance:le_06"], "registered_end_customers": ["finance:le_03", "finance:le_06"], "reseller": "finance:le_04"}`
