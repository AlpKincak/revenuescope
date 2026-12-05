# Review packet — heldout_lumen_001

Solve each task from the records below only (no answer key). For each task record: selected record IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on (source, type, target, dates), the evidence IDs, and anything ambiguous.

## Task heldout_lumen_001_t01

- family: contracts | difficulty: 4 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report the Lumen group's committed ACV as of 2026-10-01 across all of its agreements. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01. A document is in effect when effective_from is on or before the reporting date and effective_to is after it (effective_to is exclusive). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Drafts and renewal opportunities are not committed ACV. 'Lumen group' means Lumen Retail Co. and every company it owns on the reporting date. Count each underlying record once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_lumen_001_t02

- family: contracts | difficulty: 2 | metric: open_pipeline_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report the Lumen group's open renewal pipeline as of 2026-10-01: the ACV of renewal opportunities whose status is open. Renewals already won or lost are not open pipeline, and signed order forms and amendments are excluded. 'Lumen group' means Lumen Retail Co. and every company it owns on the reporting date. Count each underlying record once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## Task heldout_lumen_001_t03

- family: contracts | difficulty: 3 | metric: committed_acv | reporting_date: 2026-10-01 | date_basis: current_as_of | allowed_record_types: contract_version, amendment, renewal

> Report committed ACV as of 2026-10-01 under agreement MSA-L2 Online only (Lumen Online's master subscription agreement); exclude documents under any other agreement. Committed ACV = annual value of SIGNED order forms and SIGNED amendments in effect on the reporting date 2026-10-01. A document is in effect when effective_from is on or before the reporting date and effective_to is after it (effective_to is exclusive). A replacement amendment replaces the document it names from and including its own effective date; an incremental amendment adds to it. Drafts and renewal opportunities are not committed ACV. 'Lumen group' means Lumen Retail Co. and every company it owns on the reporting date. Count each underlying record once. Amounts in USD cents.

| field | your answer |
|---|---|
| included record IDs | |
| total_usd_cents | |
| relationships relied on | |
| evidence IDs | |
| ambiguity / realism notes (1-5) | |

## CRM records

- **crm:acct_lol** [account] _Lumen Online_ (2024-09-01T09:00:00Z) — E-commerce business.  
  `{"account_name": "Lumen Online", "owner": "Owen Patel", "parent_account": null}`
- **crm:acct_lrc** [account] _Lumen Retail_ (2025-08-01T09:00:00Z) — Department-store chain, Minneapolis.  
  `{"account_name": "Lumen Retail", "owner": "Grace Kim", "parent_account": null}`
- **crm:acct_lrg** [account] _Lumina Retail Group_ (2025-01-20T09:00:00Z) — Specialty retailer, Phoenix AZ.  
  `{"account_name": "Lumina Retail Group", "owner": "Grace Kim", "parent_account": null}`
- **crm:opp_l101** [renewal_opportunity] _Lumen Stores - FY28 Renewal_ (2026-09-01T10:00:00Z) — Renewal of the stores subscription from 2027-10-01.  
  `{"account": "crm:acct_lrc", "acv_usd_cents": 36000000, "agreement_ref": "finance:agr_l1", "status": "open", "term_start": "2027-10-01"}`
- **crm:opp_l102** [renewal_opportunity] _Lumen Online - Renewal Oct 2026_ (2026-06-01T10:00:00Z) — Won. New order form signed (finance:of_l2_v2).  
  `{"account": "crm:acct_lol", "acv_usd_cents": 13500000, "agreement_ref": "finance:agr_l2", "references": ["finance:of_l2_v2"], "status": "closed_won", "term_start": "2026-10-01"}`
- **crm:opp_l103** [renewal_opportunity] _Lumina - Renewal Mar 2027_ (2026-08-01T10:00:00Z)  
  `{"account": "crm:acct_lrg", "acv_usd_cents": 15000000, "agreement_ref": "finance:agr_lr7", "status": "open", "term_start": "2027-03-01"}`

## SLACK records

- **slack:msg_l1** [message] _#retail-deals_ (2026-09-21T15:00:00Z) — Lumen signed Amendment 2 on the stores MSA. It restates the whole stores order form at the new price, effective October 1.  
  `{"author": "Grace Kim", "channel": "#retail-deals", "references": ["finance:am_l1_2"]}`
- **slack:msg_l2** [message] _#retail-deals_ (2026-09-29T11:00:00Z) — Amendment 3 (extra regions) is still a draft. Legal hasn't sent it for signature.  
  `{"author": "Grace Kim", "channel": "#retail-deals", "references": ["finance:am_l1_3"]}`
- **slack:msg_l3** [message] _#retail-deals_ (2026-09-13T09:30:00Z) — Lumen Online renewal is done, new order form starts Oct 1 when the old one ends. Lumen Online is Lumen Retail's e-commerce subsidiary.  
  `{"author": "Owen Patel", "channel": "#retail-deals", "references": ["finance:of_l2_v2", "finance:of_l2_v1"]}`
- **slack:msg_l4** [message] _#retail-deals_ (2026-08-02T14:00:00Z) — Reminder: Lumina Retail Group is a different company from Lumen Retail. No corporate link.  
  `{"author": "Grace Kim", "channel": "#retail-deals", "references": ["crm:acct_lrg"]}`

## FINANCE records

- **finance:agr_l1** [agreement] _MSA-L1 Stores_ (2025-09-15T12:00:00Z) — Master subscription agreement for Lumen Retail stores.  
  `{"customer": "finance:cust_lrc"}`
- **finance:agr_l2** [agreement] _MSA-L2 Online_ (2024-09-20T12:00:00Z) — Master subscription agreement for Lumen Online.  
  `{"customer": "finance:cust_lol"}`
- **finance:agr_lr7** [agreement] _MSA-LR7_ (2025-02-10T12:00:00Z) — Master subscription agreement for Lumina Retail Group.  
  `{"customer": "finance:cust_lrg"}`
- **finance:am_l1_1** [amendment] _MSA-L1 Amendment 1 - Loss Prevention Module_ (2026-04-01T12:00:00Z) — Incremental add-on to the stores order form; all other terms unchanged. Signed.  
  `{"agreement": "finance:agr_l1", "amendment_kind": "incremental", "annual_value_usd_cents": 4000000, "customer": "finance:cust_lrc", "effective_from": "2026-04-15", "effective_to": "2027-10-01", "replaces": null, "status": "signed"}`
- **finance:am_l1_2** [amendment] _MSA-L1 Amendment 2 - Restated Stores Order Form_ (2026-09-20T12:00:00Z) — Replaces the stores order form (finance:of_l1_v1) in its entirety from the effective date. Does not affect Amendment 1. Signed.  
  `{"agreement": "finance:agr_l1", "amendment_kind": "replacement", "annual_value_usd_cents": 34000000, "customer": "finance:cust_lrc", "effective_from": "2026-10-01", "effective_to": "2027-10-01", "replaces": "finance:of_l1_v1", "status": "signed"}`
- **finance:am_l1_3** [amendment] _MSA-L1 Amendment 3 - Additional Regions (DRAFT)_ (2026-09-28T12:00:00Z) — Draft, not signed.  
  `{"agreement": "finance:agr_l1", "amendment_kind": "incremental", "annual_value_usd_cents": 6000000, "customer": "finance:cust_lrc", "effective_from": "2026-11-01", "effective_to": "2027-10-01", "replaces": null, "status": "draft"}`
- **finance:cust_lol** [legal_entity] _Lumen Online LLC_ (2024-09-02T09:00:00Z)  
  `{"crm_account": "crm:acct_lol", "legal_name": "Lumen Online LLC"}`
- **finance:cust_lrc** [legal_entity] _Lumen Retail Co._ (2025-08-02T09:00:00Z)  
  `{"crm_account": "crm:acct_lrc", "legal_name": "Lumen Retail Co."}`
- **finance:cust_lrg** [legal_entity] _Lumina Retail Group Inc._ (2025-01-21T09:00:00Z)  
  `{"crm_account": "crm:acct_lrg", "legal_name": "Lumina Retail Group Inc."}`
- **finance:of_l1_v1** [order_form] _MSA-L1 Stores Order Form_ (2025-09-15T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_l1", "annual_value_usd_cents": 30000000, "customer": "finance:cust_lrc", "effective_from": "2025-10-01", "effective_to": "2027-10-01", "status": "signed"}`
- **finance:of_l2_v1** [order_form] _MSA-L2 Online Order Form 2024-26_ (2024-09-20T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_l2", "annual_value_usd_cents": 12000000, "customer": "finance:cust_lol", "effective_from": "2024-10-01", "effective_to": "2026-10-01", "status": "signed"}`
- **finance:of_l2_v2** [order_form] _MSA-L2 Online Order Form 2026-27_ (2026-09-12T12:30:00Z) — Signed renewal order form.  
  `{"agreement": "finance:agr_l2", "annual_value_usd_cents": 13500000, "customer": "finance:cust_lol", "effective_from": "2026-10-01", "effective_to": "2027-10-01", "references": ["crm:opp_l102"], "status": "signed"}`
- **finance:of_lr7_v1** [order_form] _MSA-LR7 Order Form_ (2025-02-10T12:30:00Z) — Signed.  
  `{"agreement": "finance:agr_lr7", "annual_value_usd_cents": 14000000, "customer": "finance:cust_lrg", "effective_from": "2025-03-01", "effective_to": "2027-03-01", "status": "signed"}`
- **finance:own_lrc** [ownership_register] _Lumen Retail Co. - subsidiaries_ (2025-08-02T10:00:00Z) — Lumen Online LLC (finance:cust_lol) is a wholly owned subsidiary of Lumen Retail Co. (finance:cust_lrc).  
  `{"parent": "finance:cust_lrc", "references": ["finance:cust_lrc", "finance:cust_lol"], "subsidiaries": ["finance:cust_lol"]}`
