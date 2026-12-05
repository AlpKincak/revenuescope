# Failure audit (Alp, DATA-04) — audit view, not the official score

## Summary (cross-check only; official numbers come from Luc's grader)

| model | split | condition | runs | valid submissions | exact scope | right total, wrong records |
|---|---|---|---:|---:|---:|---:|
| deepseek-ai/DeepSeek-V4.1-Flash | heldout | B | 24 | 23 | 12 | 0 |
| deepseek-ai/DeepSeek-V4.1-Flash | heldout | C | 24 | 24 | 11 | 0 |

## heldout_cobalt_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $190,000 vs correct $190,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_c2 owns finance:le_c6; finance:le_c2 owns finance:le_c5 [2026-07-01, None)
- Key rationale: On 2026-10-01 the division is Cobalt Imaging, Bayview and Riverbend. Northside now belongs to Cobalt Labs (out); Cobalt Labs and Cobalt Medical Supply are out; the Bayview portal is closed-lost.

## heldout_cobalt_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $310,000 vs correct $190,000; gross scope error $120,000 (29% of eligible universe)
- Extra: D002 opportunity Northside Imaging Center LLC $45,000 [open]
- Extra: D003 opportunity Northside Imaging Center LLC $25,000 [open]
- Extra: D006 opportunity Cobalt Labs LLC $50,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E004 [None, 2026-05-01); E002 owns E005 [2026-07-01, None); E002 owns E006; E003 owns E004 [2026-05-01, None); E002 contracting_party_of D008; E003 contracting_party_of D006; E004 contracting_party_of D002; E004 contracting_party_of D003; E005 contracting_party_of D004; E005 contracting_party_of D005; E006 contracting_party_of D001; E002 end_customer_of D008; E003 end_customer_of D006; E004 end_customer_of D002; E004 end_customer_of D003; E005 end_customer_of D004; E005 end_customer_of D005; E006 end_customer_of D001
- Key rationale: On 2026-10-01 the division is Cobalt Imaging, Bayview and Riverbend. Northside now belongs to Cobalt Labs (out); Cobalt Labs and Cobalt Medical Supply are out; the Bayview portal is closed-lost.

## heldout_cobalt_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $190,000 vs correct $155,000; gross scope error $125,000 (30% of eligible universe)
- Missing: D002 opportunity Northside Imaging Center LLC $45,000 [open]
- Extra: D004 opportunity Riverbend Radiology PC $80,000 [open]
- Asserted relationships: finance:le_c1 owns finance:le_c2; finance:le_c1 owns finance:le_c3; finance:le_c2 owns finance:le_c6; finance:le_c2 owns finance:le_c4 [None, 2026-05-01); finance:le_c3 owns finance:le_c4 [2026-05-01, None); finance:le_c2 owns finance:le_c5 [2026-07-01, None)
- Key rationale: D002 (Northside, 2026-03-20) was created while Imaging owned Northside: in. D003 created on the 2026-05-01 transfer date: out. D004 (Riverbend, 2026-06-30) predates the 2026-07-01 acquisition: out. D005 created on the completion date: in.

## heldout_cobalt_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $330,000 vs correct $155,000; gross scope error $155,000 (37% of eligible universe)
- Extra: D003 opportunity Northside Imaging Center LLC $25,000 [open]
- Extra: D004 opportunity Riverbend Radiology PC $80,000 [open]
- Extra: D006 opportunity Cobalt Labs LLC $50,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E004 [None, 2026-05-01); E002 owns E005 [2026-07-01, None); E002 owns E006; E003 owns E004 [2026-05-01, None); E006 contracting_party_of D001; E006 end_customer_of D001; E004 contracting_party_of D002; E004 end_customer_of D002; E004 contracting_party_of D003; E004 end_customer_of D003; E005 contracting_party_of D004; E005 end_customer_of D004; E005 contracting_party_of D005; E005 end_customer_of D005; E003 contracting_party_of D006; E003 end_customer_of D006; E002 contracting_party_of D008; E002 end_customer_of D008
- Key rationale: D002 (Northside, 2026-03-20) was created while Imaging owned Northside: in. D003 created on the 2026-05-01 transfer date: out. D004 (Riverbend, 2026-06-30) predates the 2026-07-01 acquisition: out. D005 created on the completion date: in.

## heldout_cobalt_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $70,000 vs correct $45,000; gross scope error $25,000 (6% of eligible universe)
- Extra: D003 opportunity Northside Imaging Center LLC $25,000 [open]
- Asserted relationships: finance:le_c2 owns finance:le_c4 [None, 2026-05-01); finance:le_c3 owns finance:le_c4 [2026-05-01, None)
- Key rationale: Only the Northside PACS deal (created 2026-03-20 under Imaging) left the division with the 2026-05-01 transfer. The Northside add-on was created on the transfer date, so never Imaging's.

## heldout_cobalt_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $240,000 vs correct $45,000; gross scope error $195,000 (47% of eligible universe)
- Extra: D001 opportunity Bayview MRI LLC $60,000 [open]
- Extra: D003 opportunity Northside Imaging Center LLC $25,000 [open]
- Extra: D004 opportunity Riverbend Radiology PC $80,000 [open]
- Extra: D005 opportunity Riverbend Radiology PC $30,000 [open]
- Asserted relationships: E002 owns E004 [None, 2026-05-01); E002 owns E005 [2026-07-01, None); E002 owns E006; E003 owns E004 [2026-05-01, None); E006 contracting_party_of D001; E004 contracting_party_of D002; E004 contracting_party_of D003; E005 contracting_party_of D004; E005 contracting_party_of D005; E006 end_customer_of D001; E004 end_customer_of D002; E004 end_customer_of D003; E005 end_customer_of D004; E005 end_customer_of D005
- Key rationale: Only the Northside PACS deal (created 2026-03-20 under Imaging) left the division with the 2026-05-01 transfer. The Northside add-on was created on the transfer date, so never Imaging's.

## heldout_granite_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $175,000 vs correct $175,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_g1 owns finance:le_g2; finance:le_g1 owns finance:le_g3 [2026-03-15, None); finance:le_g3 owns finance:le_g4 [None, 2026-08-01); finance:le_g5 owns finance:le_g4 [2026-08-01, None)
- Key rationale: On 2026-10-01 the group is Granite, Granite Cement and QuarryTech Holdings; Labs was sold on 2026-08-01. Granite State Paving is unrelated; the emissions deal is closed-won.

## heldout_granite_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $175,000 vs correct $175,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-03-15, None); E003 owns E004 [None, 2026-08-01); E005 owns E004 [2026-08-01, None); E002 contracting_party_of D001; E003 contracting_party_of D002; E003 contracting_party_of D003; E002 end_customer_of D001; E003 end_customer_of D002; E003 end_customer_of D003
- Key rationale: On 2026-10-01 the group is Granite, Granite Cement and QuarryTech Holdings; Labs was sold on 2026-08-01. Granite State Paving is unrelated; the emissions deal is closed-won.

## heldout_granite_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $230,000 vs correct $135,000; gross scope error $165,000 (44% of eligible universe)
- Missing: D005 opportunity QuarryTech Labs LLC $35,000 [open]
- Extra: D002 opportunity QuarryTech Holdings Inc. $75,000 [open]
- Extra: D004 opportunity QuarryTech Labs LLC $55,000 [open]
- Asserted relationships: finance:le_g1 owns finance:le_g2; finance:le_g3 owns finance:le_g4 [None, 2026-08-01); finance:le_g1 owns finance:le_g3 [2026-03-15, None); finance:le_g5 owns finance:le_g4 [2026-08-01, None)
- Key rationale: Created 2026-03-15 (on completion): in. Labs simulation workbench created 2026-05-10 inside the ownership window: in. Pre-acquisition opportunities (02-20, 02-25) and the Labs deal created on the 2026-08-01 sale date: out.

## heldout_granite_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $265,000 vs correct $135,000; gross scope error $130,000 (35% of eligible universe)
- Extra: D002 opportunity QuarryTech Holdings Inc. $75,000 [open]
- Extra: D004 opportunity QuarryTech Labs LLC $55,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-03-15, None); E003 owns E004 [None, 2026-08-01); E005 owns E004 [2026-08-01, None)
- Key rationale: Created 2026-03-15 (on completion): in. Labs simulation workbench created 2026-05-10 inside the ownership window: in. Pre-acquisition opportunities (02-20, 02-25) and the Labs deal created on the 2026-08-01 sale date: out.

## heldout_granite_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $230,000 vs correct $110,000; gross scope error $120,000 (32% of eligible universe)
- Extra: D003 opportunity QuarryTech Holdings Inc. $40,000 [open]
- Extra: D004 opportunity QuarryTech Labs LLC $55,000 [open]
- Extra: D006 opportunity QuarryTech Labs LLC $25,000 [open]
- Asserted relationships: finance:le_g1 owns finance:le_g2; finance:le_g3 owns finance:le_g4 [None, 2026-08-01); finance:le_g1 owns finance:le_g3 [2026-03-15, None); finance:le_g5 owns finance:le_g4 [2026-08-01, None)
- Key rationale: Fleet telematics (created before the acquisition, owned now) and the Labs simulation workbench (owned at creation, sold since). Everything else is attributed the same way under both bases.

## heldout_granite_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $225,000 vs correct $110,000; gross scope error $120,000 (32% of eligible universe)
- Extra: D003 opportunity QuarryTech Holdings Inc. $40,000 [open]
- Extra: D004 opportunity QuarryTech Labs LLC $55,000 [open]
- Extra: D006 opportunity QuarryTech Labs LLC $25,000 [open]
- Asserted relationships: E001 owns E003 [2026-03-15, None); E003 owns E004 [None, 2026-08-01); E005 owns E004 [2026-08-01, None)
- Key rationale: Fleet telematics (created before the acquisition, owned now) and the Labs simulation workbench (owned at creation, sold since). Everything else is attributed the same way under both bases.

## heldout_harbor_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $265,000 vs correct $205,000; gross scope error $60,000 (16% of eligible universe)
- Extra: D003 opportunity Seaside Grocers Inc. (via Harbor Trading Co. Ltd) $60,000 [open]
- Asserted relationships: finance:le_h1 owns finance:le_h2; finance:le_h1 owns finance:le_h3; finance:le_h2 owns finance:le_h6; finance:le_h5 reseller_for finance:le_h6; finance:le_h3 reseller_for finance:le_h4; finance:le_h2 end_customer_of crm:opp_h01; finance:le_h2 contracting_party_of crm:opp_h01; finance:le_h6 end_customer_of crm:opp_h02; finance:le_h5 contracting_party_of crm:opp_h02; finance:le_h4 end_customer_of crm:opp_h03; finance:le_h3 contracting_party_of crm:opp_h03; finance:le_h2 end_customer_of crm:opp_h04; finance:le_h3 contracting_party_of crm:opp_h04; finance:le_h1 end_customer_of crm:opp_h08; finance:le_h1 contracting_party_of crm:opp_h08
- Key rationale: Retail (direct and via Harbor Trading), Harbor Kitchens via Northwind, and the group finance deal. The Harbor Trading resale to Seaside deploys outside the group; Northwind's internal deal and Harborview are excluded; the Kitchens food-safety deal is closed-lost.

## heldout_harbor_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $290,000 vs correct $205,000; gross scope error $85,000 (23% of eligible universe)
- Extra: D003 opportunity Seaside Grocers Inc. (via Harbor Trading Co. Ltd) $60,000 [open]
- Extra: D005 opportunity Northwind Distributors Ltd $25,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E006; E003 reseller_for E004; E005 reseller_for E006; E001 contracting_party_of D008; E002 contracting_party_of D001; E003 contracting_party_of D003; E003 contracting_party_of D004; E005 contracting_party_of D002; E005 contracting_party_of D005; E001 end_customer_of D008; E002 end_customer_of D001; E002 end_customer_of D004; E004 end_customer_of D003; E005 end_customer_of D005; E006 end_customer_of D002
- Key rationale: Retail (direct and via Harbor Trading), Harbor Kitchens via Northwind, and the group finance deal. The Harbor Trading resale to Seaside deploys outside the group; Northwind's internal deal and Harborview are excluded; the Kitchens food-safety deal is closed-lost.

## heldout_harbor_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $160,000 vs correct $160,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_h1 owns finance:le_h2; finance:le_h1 owns finance:le_h3; finance:le_h2 owns finance:le_h6; finance:le_h3 reseller_for finance:le_h4; finance:le_h5 reseller_for finance:le_h6; crm:acct_hfr end_customer_of crm:opp_h01; crm:acct_hfr contracting_party_of crm:opp_h01; crm:acct_hfr end_customer_of crm:opp_h04; crm:acct_htc contracting_party_of crm:opp_h04; crm:acct_hfg end_customer_of crm:opp_h08; crm:acct_hfg contracting_party_of crm:opp_h08
- Key rationale: The Harbor Trading pricing-engine deal stays in: Harbor Trading is group-owned, so it is direct even though Harbor Trading is a distributor. Northwind's Kitchens deal exits.

## heldout_harbor_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $160,000 vs correct $160,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E006; E002 contracting_party_of D001; E002 end_customer_of D001; E003 contracting_party_of D004; E002 end_customer_of D004; E001 contracting_party_of D008; E001 end_customer_of D008
- Key rationale: The Harbor Trading pricing-engine deal stays in: Harbor Trading is group-owned, so it is direct even though Harbor Trading is a distributor. Northwind's Kitchens deal exits.

## heldout_harbor_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $45,000 vs correct $45,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_h1 owns finance:le_h2; finance:le_h1 owns finance:le_h3; finance:le_h2 owns finance:le_h6; finance:le_h5 reseller_for finance:le_h6; finance:le_h3 reseller_for finance:le_h4; crm:acct_nwd contracting_party_of crm:opp_h02; crm:acct_hk end_customer_of crm:opp_h02
- Key rationale: Only Northwind's Kitchens deal. Harbor Trading deals are not indirect (group-owned contracting party), and its Seaside resale is not Harbor end-customer pipeline at all.

## heldout_harbor_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $45,000 vs correct $45,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E005 contracting_party_of D002; E006 end_customer_of D002; E005 reseller_for E006; E001 owns E002; E002 owns E006
- Key rationale: Only Northwind's Kitchens deal. Harbor Trading deals are not indirect (group-owned contracting party), and its Seaside resale is not Harbor end-customer pipeline at all.

## heldout_kestrel_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $195,000 vs correct $195,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:ent_k1 owns finance:ent_k2; finance:ent_k1 owns finance:ent_k3; finance:ent_k2 owns finance:ent_k7; finance:ent_k5 reseller_for finance:ent_k2; finance:ent_k2 end_customer_of crm:opp_k01; finance:ent_k3 contracting_party_of crm:opp_k02; finance:ent_k3 contracting_party_of crm:opp_k03; finance:ent_k3 contracting_party_of crm:opp_k07
- Key rationale: Kestrel Hotels UK signs D001; Kestrel Procurement (owned) signs D002, D003 and D007. D004 is billed to Halcyon (outside), D006 to Brightwater (not owned), D005 is unrelated, D008 closed-lost.

## heldout_kestrel_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $285,000 vs correct $195,000; gross scope error $90,000 (23% of eligible universe)
- Extra: D005 opportunity Kestrel Air Charter Ltd $90,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E007; E002 contracting_party_of D001; E003 contracting_party_of D002; E003 contracting_party_of D003; E003 contracting_party_of D007; E006 contracting_party_of D005
- Key rationale: Kestrel Hotels UK signs D001; Kestrel Procurement (owned) signs D002, D003 and D007. D004 is billed to Halcyon (outside), D006 to Brightwater (not owned), D005 is unrelated, D008 closed-lost.

## heldout_kestrel_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $255,000 vs correct $215,000; gross scope error $40,000 (10% of eligible universe)
- Extra: D003 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $40,000 [open]
- Asserted relationships: finance:ent_k1 owns finance:ent_k2; finance:ent_k1 owns finance:ent_k3; finance:ent_k2 owns finance:ent_k7; finance:ent_k5 reseller_for finance:ent_k2; finance:ent_k2 end_customer_of crm:opp_k01; finance:ent_k2 end_customer_of crm:opp_k02; finance:ent_k4 end_customer_of crm:opp_k03; finance:ent_k2 end_customer_of crm:opp_k04; finance:ent_k7 end_customer_of crm:opp_k07; finance:ent_k2 contracting_party_of crm:opp_k01; finance:ent_k3 contracting_party_of crm:opp_k02; finance:ent_k3 contracting_party_of crm:opp_k03; finance:ent_k5 contracting_party_of crm:opp_k04; finance:ent_k3 contracting_party_of crm:opp_k07
- Key rationale: D003 exits: deployed at Brightwater, a non-owned franchisee. D004 enters: Halcyon resale deployed at Kestrel Hotels UK. D007 deploys at Kestrel Resorts Spain (owned via Hotels UK).

## heldout_kestrel_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $280,000 vs correct $215,000; gross scope error $65,000 (17% of eligible universe)
- Extra: D003 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $40,000 [open]
- Extra: D006 opportunity Brightwater Inns Ltd $25,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E007; E005 reseller_for E002; E002 contracting_party_of D001; E003 contracting_party_of D002; E003 contracting_party_of D003; E003 contracting_party_of D007; E004 contracting_party_of D006; E005 contracting_party_of D004; E002 end_customer_of D001; E002 end_customer_of D002; E002 end_customer_of D004; E004 end_customer_of D003; E004 end_customer_of D006; E007 end_customer_of D007
- Key rationale: D003 exits: deployed at Brightwater, a non-owned franchisee. D004 enters: Halcyon resale deployed at Kestrel Hotels UK. D007 deploys at Kestrel Resorts Spain (owned via Hotels UK).

## heldout_kestrel_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $125,000 vs correct $40,000; gross scope error $85,000 (22% of eligible universe)
- Extra: D002 opportunity Kestrel Hotels UK Ltd (via Kestrel Procurement Services LLC) $55,000 [open]
- Extra: D007 opportunity Kestrel Resorts Spain SL (via Kestrel Procurement Services LLC) $30,000 [open]
- Asserted relationships: finance:ent_k1 owns finance:ent_k2; finance:ent_k1 owns finance:ent_k3; finance:ent_k2 owns finance:ent_k7; finance:ent_k3 contracting_party_of finance:po_k02; finance:ent_k3 contracting_party_of finance:po_k03; finance:ent_k3 contracting_party_of finance:po_k07; finance:po_k02 covered_by crm:opp_k02; finance:po_k03 covered_by crm:opp_k03; finance:po_k07 covered_by crm:opp_k07
- Key rationale: Only the Brightwater Wi-Fi deal is bought by a group company (Kestrel Procurement) for a non-group company. D007 deploys at an owned resort, so it is not on-behalf-of.

## heldout_kestrel_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $85,000 vs correct $40,000; gross scope error $125,000 (32% of eligible universe)
- Missing: D003 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $40,000 [open]
- Extra: D002 opportunity Kestrel Hotels UK Ltd (via Kestrel Procurement Services LLC) $55,000 [open]
- Extra: D007 opportunity Kestrel Resorts Spain SL (via Kestrel Procurement Services LLC) $30,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E007; E003 contracting_party_of D002; E003 contracting_party_of D007; E002 end_customer_of D002; E007 end_customer_of D007
- Key rationale: Only the Brightwater Wi-Fi deal is bought by a group company (Kestrel Procurement) for a non-group company. D007 deploys at an owned resort, so it is not on-behalf-of.

## heldout_lumen_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $835,000 vs correct $515,000; gross scope error $300,000 (17% of eligible universe)
- Extra: D001 contract_version Lumen Retail Co. $300,000 [signed]
- Asserted relationships: finance:cust_lrc owns finance:cust_lol; finance:cust_lrc contracting_party_of finance:of_l1_v1; finance:cust_lrc contracting_party_of finance:am_l1_1; finance:cust_lrc contracting_party_of finance:am_l1_2; finance:cust_lol contracting_party_of finance:of_l2_v2; finance:of_l1_v1 covered_by finance:agr_l1; finance:am_l1_1 covered_by finance:agr_l1; finance:am_l1_2 covered_by finance:agr_l1; finance:of_l2_v2 covered_by finance:agr_l2; finance:am_l1_2 supersedes finance:of_l1_v1 [2026-10-01, None)
- Key rationale: Amendment 2 (34.0M) takes effect on the reporting date and replaces the 30.0M stores order form; Amendment 1 adds 4.0M; Amendment 3 is a draft. The 2024-26 online order form ends on 2026-10-01 (exclusive) and the 13.5M successor starts that day. Lumina is unrelated.

## heldout_lumen_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $515,000 vs correct $515,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 contracting_party_of D002; E001 contracting_party_of D003; E002 contracting_party_of D006; D002 covered_by E003; D003 covered_by E003; D006 covered_by E004; D002 supersedes D001 [2026-10-01, None)
- Key rationale: Amendment 2 (34.0M) takes effect on the reporting date and replaces the 30.0M stores order form; Amendment 1 adds 4.0M; Amendment 3 is a draft. The 2024-26 online order form ends on 2026-10-01 (exclusive) and the 13.5M successor starts that day. Lumina is unrelated.

## heldout_lumen_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $360,000 vs correct $360,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:cust_lrc owns finance:cust_lol; crm:opp_l101 contracting_party_of finance:agr_l1
- Key rationale: Only the FY28 stores renewal is open. The online renewal is closed-won; Lumina's renewal is for an unrelated company.

## heldout_lumen_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $360,000 vs correct $360,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 contracting_party_of D007; E001 end_customer_of D007; D007 covered_by E003
- Key rationale: Only the FY28 stores renewal is open. The online renewal is closed-won; Lumina's renewal is for an unrelated company.

## heldout_lumen_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $135,000 vs correct $135,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:cust_lrc owns finance:cust_lol; finance:cust_lol contracting_party_of finance:of_l2_v2; finance:of_l2_v2 covered_by finance:agr_l2
- Key rationale: Under MSA-L2 only the successor order form is in effect on 2026-10-01; the prior one ended that day (exclusive). Counting both would double count the online subscription.

## heldout_lumen_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $135,000 vs correct $135,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E002 contracting_party_of D006; E002 end_customer_of D006; D006 covered_by E004
- Key rationale: Under MSA-L2 only the successor order form is in effect on 2026-10-01; the prior one ended that day (exclusive). Counting both would double count the online subscription.

## heldout_marlin_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status invalid_output

- No valid submission (Provider stopped at the output token limit).

## heldout_marlin_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $445,000 vs correct $355,000; gross scope error $90,000 (16% of eligible universe)
- Extra: D003 contract_version Marlin Clinics West LLC (via Pacific Health VAR Inc.) $90,000 [signed]
- Asserted relationships: E001 owns E002; E003 reseller_for E002; E001 contracting_party_of D001; E001 contracting_party_of D002; E003 contracting_party_of D003; E003 contracting_party_of D004; E001 end_customer_of D001; E002 end_customer_of D002; E002 end_customer_of D003; E002 end_customer_of D004; D001 covered_by E004; D002 covered_by E004; D003 covered_by E005; D004 covered_by E005; D004 supersedes D003 [2026-08-01, None)
- Key rationale: Direct order form 20.0M + parent-signed Clinics West amendment 5.0M + restated reseller order 10.5M (replaced the 9.0M original from 2026-08-01). Cancelled amendment and Marlinspike documents excluded.

## heldout_marlin_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $250,000 vs correct $250,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_m1 owns finance:le_m2; finance:le_m3 reseller_for finance:le_m2; finance:le_m3 reseller_for finance:le_m6; finance:le_m2 end_customer_of finance:doc_mh1_a1; finance:le_m1 contracting_party_of finance:doc_mh1_v1; finance:le_m1 contracting_party_of finance:doc_mh1_a1; finance:doc_mh1_v1 covered_by finance:agr_mh1; finance:doc_mh1_a1 covered_by finance:agr_mh1
- Key rationale: The Clinics West rollout amendment is direct paper (billed to the parent). The Pacific VAR order exits.

## heldout_marlin_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $250,000 vs correct $250,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 contracting_party_of D001; E001 contracting_party_of D002; E001 end_customer_of D001; E002 end_customer_of D002
- Key rationale: The Clinics West rollout amendment is direct paper (billed to the parent). The Pacific VAR order exits.

## heldout_marlin_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $105,000 vs correct $105,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_m1 owns finance:le_m2; finance:le_m3 reseller_for finance:le_m2; finance:le_m3 reseller_for finance:le_m6; finance:le_m2 end_customer_of finance:doc_pv22_a1; finance:le_m3 contracting_party_of finance:doc_pv22_a1; finance:doc_pv22_a1 covered_by finance:agr_pv22; finance:doc_pv22_a1 supersedes finance:doc_pv22_v1 [2026-08-01, None)
- Key rationale: Only the restated Pacific VAR order for Clinics West. The Pacific VAR order for Marlinspike is for an unrelated company; the original order is superseded; the extra-seats amendment is cancelled.

## heldout_marlin_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $105,000 vs correct $105,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E003 contracting_party_of D004; E002 end_customer_of D004; E003 reseller_for E002; E001 owns E002; D004 covered_by E005; D004 supersedes D003 [2026-08-01, None)
- Key rationale: Only the restated Pacific VAR order for Clinics West. The Pacific VAR order for Marlinspike is for an unrelated company; the original order is superseded; the extra-seats amendment is cancelled.

## heldout_ridgeway_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $295,000 vs correct $295,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_r1 owns finance:le_r2; finance:le_r1 owns finance:le_r3 [2026-05-01, None); finance:le_r3 owns finance:le_r4; finance:le_r3 contracting_party_of finance:fd_ff_v1; finance:le_r3 contracting_party_of finance:fd_ff_a1; finance:le_r3 contracting_party_of finance:fd_ff_a2; finance:le_r4 contracting_party_of finance:fd_fcc_v2; finance:le_r2 contracting_party_of finance:fd_rw_v1; finance:fd_ff_v1 covered_by finance:agr_ff; finance:fd_ff_a1 covered_by finance:agr_ff; finance:fd_ff_a2 covered_by finance:agr_ff; finance:fd_fcc_v2 covered_by finance:agr_fcc; finance:fd_rw_v1 covered_by finance:agr_rw; finance:fd_ff_a2 supersedes finance:fd_ff_v1 [2026-06-01, None)
- Key rationale: Warehousing 8.0M; Fennel Freight Amendment 2 (14.0M, replaced the 12.0M order form) plus Amendment 1 add-on 2.5M; Fennel Cold Chain 2026-27 order form 5.0M. The 2025-26 cold chain order form expired; Fennel & Co is unrelated; the Warehousing amendment is a draft.

## heldout_ridgeway_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $355,000 vs correct $295,000; gross scope error $60,000 (12% of eligible universe)
- Extra: D007 contract_version Fennel & Co Brokerage LLC $60,000 [signed]
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-05-01, None); E003 owns E004; D003 supersedes D002 [2026-06-01, None)
- Key rationale: Warehousing 8.0M; Fennel Freight Amendment 2 (14.0M, replaced the 12.0M order form) plus Amendment 1 add-on 2.5M; Fennel Cold Chain 2026-27 order form 5.0M. The 2025-26 cold chain order form expired; Fennel & Co is unrelated; the Warehousing amendment is a draft.

## heldout_ridgeway_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $245,000 vs correct $270,000; gross scope error $75,000 (15% of eligible universe)
- Missing: D005 contract_version Fennel Cold Chain LLC $50,000 [signed]
- Extra: D004 amendment Fennel Freight Inc. $25,000 [signed]
- Asserted relationships: finance:le_r1 owns finance:le_r2; finance:le_r3 owns finance:le_r4; finance:le_r1 owns finance:le_r3 [2026-05-01, None); finance:le_r3 contracting_party_of finance:fd_ff_v1; finance:le_r3 contracting_party_of finance:fd_ff_a1; finance:le_r3 contracting_party_of finance:fd_ff_a2; finance:le_r2 contracting_party_of finance:fd_rw_v1; finance:fd_ff_v1 covered_by finance:agr_ff; finance:fd_ff_a1 covered_by finance:agr_ff; finance:fd_ff_a2 covered_by finance:agr_ff; finance:fd_rw_v1 covered_by finance:agr_rw; finance:fd_ff_a2 supersedes finance:fd_ff_v1 [2026-06-01, None)
- Key rationale: Amendment 1 (signed 2026-04-10) predates the 2026-05-01 completion: out. The cold chain order form signed on 2026-05-01 is in (inclusive, owned via Fennel Freight). Amendment 2 signed 2026-05-20: in.

## heldout_ridgeway_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $355,000 vs correct $270,000; gross scope error $85,000 (17% of eligible universe)
- Extra: D004 amendment Fennel Freight Inc. $25,000 [signed]
- Extra: D007 contract_version Fennel & Co Brokerage LLC $60,000 [signed]
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-05-01, None); E003 owns E004; D003 supersedes D002 [2026-06-01, None)
- Key rationale: Amendment 1 (signed 2026-04-10) predates the 2026-05-01 completion: out. The cold chain order form signed on 2026-05-01 is in (inclusive, owned via Fennel Freight). Amendment 2 signed 2026-05-20: in.

## heldout_ridgeway_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $165,000 vs correct $25,000; gross scope error $140,000 (27% of eligible universe)
- Extra: D003 amendment Fennel Freight Inc. $140,000 [signed]
- Asserted relationships: finance:le_r1 owns finance:le_r3 [2026-05-01, None); finance:le_r3 owns finance:le_r4; finance:le_r1 owns finance:le_r2; finance:le_r3 contracting_party_of finance:fd_ff_a1; finance:le_r3 contracting_party_of finance:fd_ff_a2; finance:fd_ff_a1 covered_by finance:agr_ff; finance:fd_ff_a2 covered_by finance:agr_ff; finance:fd_ff_a2 supersedes finance:fd_ff_v1 [2026-06-01, None)
- Key rationale: Only the route-planning add-on was signed before the acquisition and is still in effect. The original Fennel Freight order form was also signed pre-acquisition but was replaced on 2026-06-01.

## heldout_ridgeway_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $250,000 vs correct $25,000; gross scope error $275,000 (53% of eligible universe)
- Missing: D004 amendment Fennel Freight Inc. $25,000 [signed]
- Extra: D003 amendment Fennel Freight Inc. $140,000 [signed]
- Extra: D005 contract_version Fennel Cold Chain LLC $50,000 [signed]
- Extra: D007 contract_version Fennel & Co Brokerage LLC $60,000 [signed]
- Asserted relationships: E001 owns E003 [2026-05-01, None); E003 owns E004; E001 owns E002; E003 contracting_party_of D003; E004 contracting_party_of D005; E005 contracting_party_of D007; E003 end_customer_of D003; E004 end_customer_of D005; E005 end_customer_of D007; D003 covered_by E007; D005 covered_by E008; D007 covered_by E009; D003 supersedes D002 [2026-06-01, None)
- Key rationale: Only the route-planning add-on was signed before the acquisition and is still in effect. The original Fennel Freight order form was also signed pre-acquisition but was replaced on 2026-06-01.

## heldout_tidewater_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $225,000 vs correct $275,000; gross scope error $50,000 (13% of eligible universe)
- Missing: D003 opportunity Tidewater Solar Ops LLC (via Marlow EPC Contractors Inc.) $50,000 [open]
- Asserted relationships: finance:ent_t1 owns finance:ent_t2; finance:ent_t1 owns finance:ent_t3; finance:ent_t2 owns finance:ent_t6; finance:ent_t4 reseller_for finance:ent_t3; finance:ent_t2 end_customer_of finance:bk_t01; finance:ent_t2 contracting_party_of finance:bk_t01; finance:ent_t3 end_customer_of finance:bk_t02; finance:ent_t4 contracting_party_of finance:bk_t02; finance:ent_t6 end_customer_of finance:bk_t04; finance:ent_t6 contracting_party_of finance:bk_t04; finance:ent_t3 end_customer_of finance:bk_t07; finance:ent_t1 contracting_party_of finance:bk_t07
- Key rationale: Renewables, Offshore (via Calder and via the parent) and Solar Ops (direct and via Marlow) deals count. Tidewater Analytics is unrelated; Calder's internal BI deal is Calder's own; the Calder pilot is closed-lost.

## heldout_tidewater_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $275,000 vs correct $275,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E006; E004 reseller_for E003; E002 contracting_party_of D001; E002 end_customer_of D001; E004 contracting_party_of D002; E003 end_customer_of D002; E005 contracting_party_of D003; E006 end_customer_of D003; E006 contracting_party_of D004; E006 end_customer_of D004; E001 contracting_party_of D007; E003 end_customer_of D007
- Key rationale: Renewables, Offshore (via Calder and via the parent) and Solar Ops (direct and via Marlow) deals count. Tidewater Analytics is unrelated; Calder's internal BI deal is Calder's own; the Calder pilot is closed-lost.

## heldout_tidewater_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $160,000 vs correct $160,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:ent_t1 owns finance:ent_t2; finance:ent_t1 owns finance:ent_t3; finance:ent_t2 owns finance:ent_t6; finance:ent_t4 reseller_for finance:ent_t3; finance:ent_t2 end_customer_of finance:bk_t01; finance:ent_t2 contracting_party_of finance:bk_t01; finance:ent_t6 end_customer_of finance:bk_t04; finance:ent_t6 contracting_party_of finance:bk_t04; finance:ent_t3 end_customer_of finance:bk_t07; finance:ent_t1 contracting_party_of finance:bk_t07
- Key rationale: Renewables suite, Solar Ops inverter analytics, and the offshore safety deal signed by the parent for Offshore. Calder (distributor) and Marlow (contractor) deals exit.

## heldout_tidewater_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $160,000 vs correct $160,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E001 owns E003; E002 owns E006; E002 contracting_party_of D001; E002 end_customer_of D001; E006 contracting_party_of D004; E006 end_customer_of D004; E001 contracting_party_of D007; E003 end_customer_of D007
- Key rationale: Renewables suite, Solar Ops inverter analytics, and the offshore safety deal signed by the parent for Offshore. Calder (distributor) and Marlow (contractor) deals exit.

## heldout_tidewater_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $65,000 vs correct $65,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:ent_t1 owns finance:ent_t2; finance:ent_t1 owns finance:ent_t3; finance:ent_t2 owns finance:ent_t6; finance:ent_t4 reseller_for finance:ent_t3; finance:ent_t4 contracting_party_of crm:opp_t02; finance:ent_t3 end_customer_of crm:opp_t02
- Key rationale: Only the Calder North Sea deal. Marlow is not an authorised reseller, so its Solar Ops deal is neither direct nor indirect (direct + indirect = 22.5M != 27.5M total).

## heldout_tidewater_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $65,000 vs correct $65,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E003; E004 reseller_for E003; E003 end_customer_of D002; E004 contracting_party_of D002
- Key rationale: Only the Calder North Sea deal. Marlow is not an authorised reseller, so its Solar Ops deal is neither direct nor indirect (direct + indirect = 22.5M != 27.5M total).

# Objective-conditioned transitions (predicted vs correct membership)

## heldout_cobalt_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Bayview MRI LLC $60,000 [open] | in/in | in/in | out/out |
| D002 opportunity Northside Imaging Center LLC $45,000 [open] | out/out | out/in ❌ | in/in |
| D003 opportunity Northside Imaging Center LLC $25,000 [open] | out/out | out/out | in/out ❌ |
| D004 opportunity Riverbend Radiology PC $80,000 [open] | in/in | in/out ❌ | out/out |
| D005 opportunity Riverbend Radiology PC $30,000 [open] | in/in | in/in | out/out |
| D006 opportunity Cobalt Labs LLC $50,000 [open] | out/out | out/out | out/out |
| D007 opportunity Cobalt Medical Supply Co. $70,000 [open] | out/out | out/out | out/out |
| D008 opportunity Cobalt Imaging Holdings LLC $20,000 [open] | in/in | in/in | out/out |
| D009 opportunity Bayview MRI LLC $35,000 [closed_lost] | out/out | out/out | out/out |

## heldout_cobalt_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Bayview MRI LLC $60,000 [open] | in/in | in/in | in/out ❌ |
| D002 opportunity Northside Imaging Center LLC $45,000 [open] | in/out ❌ | in/in | in/in |
| D003 opportunity Northside Imaging Center LLC $25,000 [open] | in/out ❌ | in/out ❌ | in/out ❌ |
| D004 opportunity Riverbend Radiology PC $80,000 [open] | in/in | in/out ❌ | in/out ❌ |
| D005 opportunity Riverbend Radiology PC $30,000 [open] | in/in | in/in | in/out ❌ |
| D006 opportunity Cobalt Labs LLC $50,000 [open] | in/out ❌ | in/out ❌ | out/out |
| D007 opportunity Cobalt Medical Supply Co. $70,000 [open] | out/out | out/out | out/out |
| D008 opportunity Cobalt Imaging Holdings LLC $20,000 [open] | in/in | in/in | out/out |
| D009 opportunity Bayview MRI LLC $35,000 [closed_lost] | out/out | out/out | out/out |

## heldout_granite_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Granite Cement LLC $60,000 [open] | in/in | in/in | out/out |
| D002 opportunity QuarryTech Holdings Inc. $75,000 [open] | in/in | in/out ❌ | in/in |
| D003 opportunity QuarryTech Holdings Inc. $40,000 [open] | in/in | in/in | in/out ❌ |
| D004 opportunity QuarryTech Labs LLC $55,000 [open] | out/out | in/out ❌ | in/out ❌ |
| D005 opportunity QuarryTech Labs LLC $35,000 [open] | out/out | out/in ❌ | in/in |
| D006 opportunity QuarryTech Labs LLC $25,000 [open] | out/out | out/out | in/out ❌ |
| D007 opportunity Granite State Paving Co. $65,000 [open] | out/out | out/out | out/out |
| D008 opportunity Granite Cement LLC $20,000 [closed_won] | out/out | out/out | out/out |

## heldout_granite_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Granite Cement LLC $60,000 [open] | in/in | in/in | out/out |
| D002 opportunity QuarryTech Holdings Inc. $75,000 [open] | in/in | in/out ❌ | in/in |
| D003 opportunity QuarryTech Holdings Inc. $40,000 [open] | in/in | in/in | in/out ❌ |
| D004 opportunity QuarryTech Labs LLC $55,000 [open] | out/out | in/out ❌ | in/out ❌ |
| D005 opportunity QuarryTech Labs LLC $35,000 [open] | out/out | in/in | in/in |
| D006 opportunity QuarryTech Labs LLC $25,000 [open] | out/out | out/out | in/out ❌ |
| D007 opportunity Granite State Paving Co. $65,000 [open] | out/out | out/out | out/out |
| D008 opportunity Granite Cement LLC $20,000 [closed_won] | out/out | out/out | out/out |

## heldout_harbor_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Harbor Foods Retail Ltd $80,000 [open] | in/in | in/in | out/out |
| D002 opportunity Harbor Kitchens Ltd (via Northwind Distributors Ltd) $45,000 [open] | in/in | out/out | in/in |
| D003 opportunity Seaside Grocers Inc. (via Harbor Trading Co. Ltd) $60,000 [open] | in/out ❌ | out/out | out/out |
| D004 opportunity Harbor Foods Retail Ltd (via Harbor Trading Co. Ltd) $30,000 [open] | in/in | in/in | out/out |
| D005 opportunity Northwind Distributors Ltd $25,000 [open] | out/out | out/out | out/out |
| D006 opportunity Harborview Capital LLP $70,000 [open] | out/out | out/out | out/out |
| D007 opportunity Harbor Kitchens Ltd $15,000 [closed_lost] | out/out | out/out | out/out |
| D008 opportunity Harbor Foods Group plc $50,000 [open] | in/in | in/in | out/out |

## heldout_harbor_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Harbor Foods Retail Ltd $80,000 [open] | in/in | in/in | out/out |
| D002 opportunity Harbor Kitchens Ltd (via Northwind Distributors Ltd) $45,000 [open] | in/in | out/out | in/in |
| D003 opportunity Seaside Grocers Inc. (via Harbor Trading Co. Ltd) $60,000 [open] | in/out ❌ | out/out | out/out |
| D004 opportunity Harbor Foods Retail Ltd (via Harbor Trading Co. Ltd) $30,000 [open] | in/in | in/in | out/out |
| D005 opportunity Northwind Distributors Ltd $25,000 [open] | in/out ❌ | out/out | out/out |
| D006 opportunity Harborview Capital LLP $70,000 [open] | out/out | out/out | out/out |
| D007 opportunity Harbor Kitchens Ltd $15,000 [closed_lost] | out/out | out/out | out/out |
| D008 opportunity Harbor Foods Group plc $50,000 [open] | in/in | in/in | out/out |

## heldout_kestrel_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Kestrel Hotels UK Ltd $70,000 [open] | in/in | in/in | out/out |
| D002 opportunity Kestrel Hotels UK Ltd (via Kestrel Procurement Services LLC) $55,000 [open] | in/in | in/in | in/out ❌ |
| D003 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $40,000 [open] | in/in | in/out ❌ | in/in |
| D004 opportunity Kestrel Hotels UK Ltd (via Halcyon Distribution Ltd) $60,000 [open] | out/out | in/in | out/out |
| D005 opportunity Kestrel Air Charter Ltd $90,000 [open] | out/out | out/out | out/out |
| D006 opportunity Brightwater Inns Ltd $25,000 [open] | out/out | out/out | out/out |
| D007 opportunity Kestrel Resorts Spain SL (via Kestrel Procurement Services LLC) $30,000 [open] | in/in | in/in | in/out ❌ |
| D008 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $18,000 [closed_lost] | out/out | out/out | out/out |

## heldout_kestrel_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Kestrel Hotels UK Ltd $70,000 [open] | in/in | in/in | out/out |
| D002 opportunity Kestrel Hotels UK Ltd (via Kestrel Procurement Services LLC) $55,000 [open] | in/in | in/in | in/out ❌ |
| D003 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $40,000 [open] | in/in | in/out ❌ | out/in ❌ |
| D004 opportunity Kestrel Hotels UK Ltd (via Halcyon Distribution Ltd) $60,000 [open] | out/out | in/in | out/out |
| D005 opportunity Kestrel Air Charter Ltd $90,000 [open] | in/out ❌ | out/out | out/out |
| D006 opportunity Brightwater Inns Ltd $25,000 [open] | out/out | in/out ❌ | out/out |
| D007 opportunity Kestrel Resorts Spain SL (via Kestrel Procurement Services LLC) $30,000 [open] | in/in | in/in | in/out ❌ |
| D008 opportunity Brightwater Inns Ltd (via Kestrel Procurement Services LLC) $18,000 [closed_lost] | out/out | out/out | out/out |

## heldout_lumen_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Lumen Retail Co. $300,000 [signed] | in/out ❌ | out/out | out/out |
| D002 amendment Lumen Retail Co. $340,000 [signed] | in/in | out/out | out/out |
| D003 amendment Lumen Retail Co. $40,000 [signed] | in/in | out/out | out/out |
| D004 amendment Lumen Retail Co. $60,000 [draft] | out/out | out/out | out/out |
| D005 contract_version Lumen Online LLC $120,000 [signed] | out/out | out/out | out/out |
| D006 contract_version Lumen Online LLC $135,000 [signed] | in/in | out/out | in/in |
| D007 renewal Lumen Retail Co. $360,000 [open] | out/out | in/in | out/out |
| D008 renewal Lumen Online LLC $135,000 [closed_won] | out/out | out/out | out/out |
| D009 renewal Lumina Retail Group Inc. $150,000 [open] | out/out | out/out | out/out |
| D010 contract_version Lumina Retail Group Inc. $140,000 [signed] | out/out | out/out | out/out |

## heldout_lumen_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Lumen Retail Co. $300,000 [signed] | out/out | out/out | out/out |
| D002 amendment Lumen Retail Co. $340,000 [signed] | in/in | out/out | out/out |
| D003 amendment Lumen Retail Co. $40,000 [signed] | in/in | out/out | out/out |
| D004 amendment Lumen Retail Co. $60,000 [draft] | out/out | out/out | out/out |
| D005 contract_version Lumen Online LLC $120,000 [signed] | out/out | out/out | out/out |
| D006 contract_version Lumen Online LLC $135,000 [signed] | in/in | out/out | in/in |
| D007 renewal Lumen Retail Co. $360,000 [open] | out/out | in/in | out/out |
| D008 renewal Lumen Online LLC $135,000 [closed_won] | out/out | out/out | out/out |
| D009 renewal Lumina Retail Group Inc. $150,000 [open] | out/out | out/out | out/out |
| D010 contract_version Lumina Retail Group Inc. $140,000 [signed] | out/out | out/out | out/out |

## heldout_marlin_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Marlin Health Network $200,000 [signed] | ?/in | in/in | out/out |
| D002 amendment Marlin Clinics West LLC (via Marlin Health Network) $50,000 [signed] | ?/in | in/in | out/out |
| D003 contract_version Marlin Clinics West LLC (via Pacific Health VAR Inc.) $90,000 [signed] | ?/out | out/out | out/out |
| D004 amendment Marlin Clinics West LLC (via Pacific Health VAR Inc.) $105,000 [signed] | ?/in | out/out | in/in |
| D005 amendment Marlin Clinics West LLC (via Pacific Health VAR Inc.) $20,000 [cancelled] | ?/out | out/out | out/out |
| D006 contract_version Marlinspike Dental Group $70,000 [signed] | ?/out | out/out | out/out |
| D007 contract_version Marlinspike Dental Group (via Pacific Health VAR Inc.) $30,000 [signed] | ?/out | out/out | out/out |

## heldout_marlin_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Marlin Health Network $200,000 [signed] | in/in | in/in | out/out |
| D002 amendment Marlin Clinics West LLC (via Marlin Health Network) $50,000 [signed] | in/in | in/in | out/out |
| D003 contract_version Marlin Clinics West LLC (via Pacific Health VAR Inc.) $90,000 [signed] | in/out ❌ | out/out | out/out |
| D004 amendment Marlin Clinics West LLC (via Pacific Health VAR Inc.) $105,000 [signed] | in/in | out/out | in/in |
| D005 amendment Marlin Clinics West LLC (via Pacific Health VAR Inc.) $20,000 [cancelled] | out/out | out/out | out/out |
| D006 contract_version Marlinspike Dental Group $70,000 [signed] | out/out | out/out | out/out |
| D007 contract_version Marlinspike Dental Group (via Pacific Health VAR Inc.) $30,000 [signed] | out/out | out/out | out/out |

## heldout_ridgeway_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Ridgeway Warehousing LLC $80,000 [signed] | in/in | in/in | out/out |
| D002 contract_version Fennel Freight Inc. $120,000 [signed] | out/out | out/out | out/out |
| D003 amendment Fennel Freight Inc. $140,000 [signed] | in/in | in/in | in/out ❌ |
| D004 amendment Fennel Freight Inc. $25,000 [signed] | in/in | in/out ❌ | in/in |
| D005 contract_version Fennel Cold Chain LLC $50,000 [signed] | in/in | out/in ❌ | out/out |
| D006 contract_version Fennel Cold Chain LLC $30,000 [signed] | out/out | out/out | out/out |
| D007 contract_version Fennel & Co Brokerage LLC $60,000 [signed] | out/out | out/out | out/out |
| D008 amendment Ridgeway Warehousing LLC $10,000 [draft] | out/out | out/out | out/out |

## heldout_ridgeway_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Ridgeway Warehousing LLC $80,000 [signed] | in/in | in/in | out/out |
| D002 contract_version Fennel Freight Inc. $120,000 [signed] | out/out | out/out | out/out |
| D003 amendment Fennel Freight Inc. $140,000 [signed] | in/in | in/in | in/out ❌ |
| D004 amendment Fennel Freight Inc. $25,000 [signed] | in/in | in/out ❌ | out/in ❌ |
| D005 contract_version Fennel Cold Chain LLC $50,000 [signed] | in/in | in/in | in/out ❌ |
| D006 contract_version Fennel Cold Chain LLC $30,000 [signed] | out/out | out/out | out/out |
| D007 contract_version Fennel & Co Brokerage LLC $60,000 [signed] | in/out ❌ | in/out ❌ | in/out ❌ |
| D008 amendment Ridgeway Warehousing LLC $10,000 [draft] | out/out | out/out | out/out |

## heldout_tidewater_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Tidewater Renewables LLC $90,000 [open] | in/in | in/in | out/out |
| D002 opportunity Tidewater Offshore AS (via Calder Industrial Supply Ltd.) $65,000 [open] | in/in | out/out | in/in |
| D003 opportunity Tidewater Solar Ops LLC (via Marlow EPC Contractors Inc.) $50,000 [open] | out/in ❌ | out/out | out/out |
| D004 opportunity Tidewater Solar Ops LLC $30,000 [open] | in/in | in/in | out/out |
| D005 opportunity Tidewater Analytics Inc. $80,000 [open] | out/out | out/out | out/out |
| D006 opportunity Calder Industrial Supply Ltd. $20,000 [open] | out/out | out/out | out/out |
| D007 opportunity Tidewater Offshore AS (via Tidewater Energy Corp) $40,000 [open] | in/in | in/in | out/out |
| D008 opportunity Tidewater Offshore AS (via Calder Industrial Supply Ltd.) $15,000 [closed_lost] | out/out | out/out | out/out |

## heldout_tidewater_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Tidewater Renewables LLC $90,000 [open] | in/in | in/in | out/out |
| D002 opportunity Tidewater Offshore AS (via Calder Industrial Supply Ltd.) $65,000 [open] | in/in | out/out | in/in |
| D003 opportunity Tidewater Solar Ops LLC (via Marlow EPC Contractors Inc.) $50,000 [open] | in/in | out/out | out/out |
| D004 opportunity Tidewater Solar Ops LLC $30,000 [open] | in/in | in/in | out/out |
| D005 opportunity Tidewater Analytics Inc. $80,000 [open] | out/out | out/out | out/out |
| D006 opportunity Calder Industrial Supply Ltd. $20,000 [open] | out/out | out/out | out/out |
| D007 opportunity Tidewater Offshore AS (via Tidewater Energy Corp) $40,000 [open] | in/in | in/in | out/out |
| D008 opportunity Tidewater Offshore AS (via Calder Industrial Supply Ltd.) $15,000 [closed_lost] | out/out | out/out | out/out |

