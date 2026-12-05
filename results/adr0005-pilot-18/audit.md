# Failure audit (Alp, DATA-04) — audit view, not the official score

## Summary (cross-check only; official numbers come from Luc's grader)

| model | split | condition | runs | valid submissions | exact scope | right total, wrong records |
|---|---|---|---:|---:|---:|---:|
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | B | 9 | 9 | 7 | 0 |
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | C | 9 | 9 | 2 | 0 |

## pilot_helix_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $280,000 vs correct $280,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_01 owns finance:le_02; finance:le_01 owns finance:le_07; finance:le_02 owns finance:le_03; crm:opp_2101 end_customer_is finance:le_02; crm:opp_2102 end_customer_is finance:le_03; crm:opp_2103 end_customer_is finance:le_03; crm:opp_2104 end_customer_is finance:le_05; crm:opp_2105 end_customer_is finance:le_04; crm:opp_2106 end_customer_is finance:le_06; crm:opp_2107 end_customer_is finance:le_02
- Key rationale: D001 Helix Diagnostics; D002 and D003 deploy at Helix Labs GmbH (owned via Helix Diagnostics). D004 Helix Health Partners is unrelated; D005/D006 are Northbridge's own and Corvane's deals; D007 is closed-lost.

## pilot_helix_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $450,000 vs correct $280,000; gross scope error $170,000 (30% of eligible universe)
- Extra: D004 opportunity Helix Health Partners LLC $110,000 [open]
- Extra: D005 opportunity Northbridge Systems AG $60,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E007; E002 owns E003; E002 end_customer_of D001; E003 end_customer_of D002; E003 end_customer_of D003; E005 end_customer_of D004; E004 end_customer_of D005; E006 end_customer_of D006; E002 end_customer_of D007; E002 contracting_party_of D001; E004 contracting_party_of D002; E007 contracting_party_of D003; E005 contracting_party_of D004; E004 contracting_party_of D005; E004 contracting_party_of D006; E002 contracting_party_of D007; E004 reseller_for E003; E004 reseller_for E006
- Key rationale: D001 Helix Diagnostics; D002 and D003 deploy at Helix Labs GmbH (owned via Helix Diagnostics). D004 Helix Health Partners is unrelated; D005/D006 are Northbridge's own and Corvane's deals; D007 is closed-lost.

## pilot_helix_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $190,000 vs correct $190,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_01 owns finance:le_02; finance:le_01 owns finance:le_07; finance:le_02 owns finance:le_03; crm:opp_2101 end_customer_is finance:le_02; crm:opp_2101 contracting_party_is finance:le_02; crm:opp_2103 end_customer_is finance:le_03; crm:opp_2103 contracting_party_is finance:le_07
- Key rationale: D003 stays in: Brightpath is a wholly owned group company (finance:own_01) even though CRM shows no parent. D002 exits: contracted through outside distributor Northbridge.

## pilot_helix_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $300,000 vs correct $190,000; gross scope error $110,000 (19% of eligible universe)
- Extra: D004 opportunity Helix Health Partners LLC $110,000 [open]
- Asserted relationships: E002 contracting_party_of D001; E002 end_customer_of D001; E007 contracting_party_of D003; E003 end_customer_of D003; E005 contracting_party_of D004; E005 end_customer_of D004; E001 owns E002; E001 owns E007; E002 owns E003; E004 reseller_for E003; E004 reseller_for E006
- Key rationale: D003 stays in: Brightpath is a wholly owned group company (finance:own_01) even though CRM shows no parent. D002 exits: contracted through outside distributor Northbridge.

## pilot_helix_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $90,000 vs correct $90,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_01 owns finance:le_02; finance:le_01 owns finance:le_07; finance:le_02 owns finance:le_03; finance:le_04 authorised_reseller_to finance:le_03; finance:le_04 authorised_reseller_to finance:le_06; crm:opp_2102 contracting_party finance:le_04; crm:opp_2102 end_customer finance:le_03
- Key rationale: Only D002 is a Helix end-customer deal contracted via Northbridge, an authorised reseller to Helix Labs. D003 exits (Brightpath is a group company, so direct). D006 is a Northbridge resale to Corvane.

## pilot_helix_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $90,000 vs correct $90,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: E001 owns E002; E002 owns E003; E004 contracting_party_of D002; E003 end_customer_of D002; E004 reseller_for E003
- Key rationale: Only D002 is a Helix end-customer deal contracted via Northbridge, an authorised reseller to Helix Labs. D003 exits (Brightpath is a group company, so direct). D006 is a Northbridge resale to Corvane.

## pilot_orion_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $225,000 vs correct $225,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:ent_01 owns finance:ent_02; finance:ent_01 owns finance:ent_03 [2026-06-15, None); finance:ent_01 owns finance:ent_04 [None, 2026-04-01)
- Key rationale: On 2026-10-01 Orion owns Robotics and Vantage, not Keel (sold 2026-04-01). D001, D002, D003 qualify; D004/D005 Keel excluded; D006 Orionis unrelated; D007 closed-won.

## pilot_orion_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $280,000 vs correct $225,000; gross scope error $55,000 (13% of eligible universe)
- Extra: D006 opportunity Orionis Software GmbH $55,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-06-15, None); E001 owns E004 [None, 2026-04-01); E005 owns E004 [2026-04-01, None); E002 end_customer_of D001; E003 end_customer_of D002; E003 end_customer_of D003; E006 end_customer_of D006
- Key rationale: On 2026-10-01 Orion owns Robotics and Vantage, not Keel (sold 2026-04-01). D001, D002, D003 qualify; D004/D005 Keel excluded; D006 Orionis unrelated; D007 closed-won.

## pilot_orion_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $225,000 vs correct $215,000; gross scope error $150,000 (36% of eligible universe)
- Missing: D004 opportunity Keel Marine Controls AS $70,000 [open]
- Extra: D002 opportunity Vantage Sensors Inc. $80,000 [open]
- Asserted relationships: finance:ent_01 owns finance:ent_02; finance:ent_01 owns finance:ent_03 [2026-06-15, None)
- Key rationale: D002 (created 2026-03-05) predates the Vantage acquisition: out. D003 created on the completion date 2026-06-15: in (inclusive). D004 created 2026-01-20 while Orion owned Keel: in. D005 created on the sale completion date 2026-04-01: out.

## pilot_orion_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $385,000 vs correct $215,000; gross scope error $165,000 (39% of eligible universe)
- Extra: D002 opportunity Vantage Sensors Inc. $80,000 [open]
- Extra: D005 opportunity Keel Marine Controls AS $30,000 [open]
- Extra: D006 opportunity Orionis Software GmbH $55,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E003 [2026-06-15, None); E001 owns E004 [None, 2026-04-01); E005 owns E004 [2026-04-01, None); E002 end_customer_of D001; E003 end_customer_of D002; E003 end_customer_of D003; E004 end_customer_of D004; E004 end_customer_of D005; E006 end_customer_of D006; E002 end_customer_of D007
- Key rationale: D002 (created 2026-03-05) predates the Vantage acquisition: out. D003 created on the completion date 2026-06-15: in (inclusive). D004 created 2026-01-20 while Orion owned Keel: in. D005 created on the sale completion date 2026-04-01: out.

## pilot_orion_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **WRONG SCOPE**; submitted total $125,000 vs correct $80,000; gross scope error $45,000 (11% of eligible universe)
- Extra: D003 opportunity Vantage Sensors Inc. $45,000 [open]
- Asserted relationships: finance:ent_01 owns finance:ent_03 [2026-06-15, None); finance:ent_01 owns finance:ent_04 [None, 2026-04-01); finance:ent_05 owns finance:ent_04 [2026-04-01, None)
- Key rationale: Only D002 is owned now but was created before the 2026-06-15 completion. D003 was created on the completion date and is therefore organic (owned at creation).

## pilot_orion_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $125,000 vs correct $80,000; gross scope error $45,000 (11% of eligible universe)
- Extra: D003 opportunity Vantage Sensors Inc. $45,000 [open]
- Asserted relationships: E001 owns E003 [2026-06-15, None); E003 end_customer_of D002; E003 end_customer_of D003
- Key rationale: Only D002 is owned now but was created before the 2026-06-15 completion. D003 was created on the completion date and is therefore organic (owned at creation).

## pilot_quanta_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $305,000 vs correct $305,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:cust_qfc subsidiary_of finance:cust_qf; finance:ctr_118_a1 replaces finance:ctr_118_v1 [2026-03-01, None); finance:ctr_118_a3 replaces finance:ctr_118_a1 [2026-11-01, None); finance:ctr_118_a2 amends finance:msa_118 [2026-07-01, None); finance:ctr_118_a1 amends finance:msa_118 [2026-03-01, None); finance:ctr_118_a3 amends finance:msa_118 [2026-11-01, None); finance:ctr_118_v1 amends finance:msa_118 [2025-01-01, 2026-03-01); finance:ctr_031_v1 amends finance:msa_031 [2025-12-01, None); finance:ctr_077_v1 amends finance:msa_077 [2025-06-01, None); crm:opp_q2027b duplicate_of crm:opp_q2027
- Key rationale: Amendment 1 (21.0M) replaced v1 from 2026-03-01; Amendment 2 adds 3.5M; Amendment 3 is signed but not effective until 2026-11-01; Canadian order form 6.0M is active until 2026-12-01. Quantum Freightworks is unrelated; renewals are not committed.

## pilot_quanta_001_t01 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $395,000 vs correct $305,000; gross scope error $90,000 (7% of eligible universe)
- Extra: D007 contract_version Quantum Freightworks LLC $90,000 [signed]
- Asserted relationships: D002 supersedes D001 [2026-03-01, None); D008 supersedes D002 [2026-11-01, None); E001 owns E002
- Key rationale: Amendment 1 (21.0M) replaced v1 from 2026-03-01; Amendment 2 adds 3.5M; Amendment 3 is signed but not effective until 2026-11-01; Canadian order form 6.0M is active until 2026-12-01. Quantum Freightworks is unrelated; renewals are not committed.

## pilot_quanta_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $315,000 vs correct $315,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:cust_qfc subsidiary_of finance:cust_qf; crm:opp_q2027b duplicate_of crm:opp_q2027; crm:opp_q2027 renewal_of finance:msa_118; crm:opp_qc2027 renewal_of finance:msa_031; crm:opp_qw2027 renewal_of finance:msa_077
- Key rationale: US 2027 renewal 25.0M (crm:opp_q2027b is a duplicate of crm:opp_q2027) plus Canadian renewal 6.5M. Quantum Freightworks renewal excluded.

## pilot_quanta_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $410,000 vs correct $315,000; gross scope error $95,000 (8% of eligible universe)
- Extra: D009 renewal Quantum Freightworks LLC $95,000 [open]
- Asserted relationships: E001 owns E002; E001 contracting_party_of D004; E002 contracting_party_of D006; E005 contracting_party_of D009; D004 covered_by E003; D006 covered_by E004; D009 covered_by E006
- Key rationale: US 2027 renewal 25.0M (crm:opp_q2027b is a duplicate of crm:opp_q2027) plus Canadian renewal 6.5M. Quantum Freightworks renewal excluded.

## pilot_quanta_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $245,000 vs correct $245,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:ctr_118_a1 replaces finance:ctr_118_v1 [2026-03-01, None); finance:ctr_118_a3 replaces finance:ctr_118_a1 [2026-11-01, None); finance:ctr_118_a2 amends finance:ctr_118_a1 [2026-07-01, None); finance:ctr_118_v1 under_agreement finance:msa_118; finance:ctr_118_a1 under_agreement finance:msa_118; finance:ctr_118_a2 under_agreement finance:msa_118; finance:ctr_118_a3 under_agreement finance:msa_118; finance:msa_118 with_customer finance:cust_qf; finance:cust_qfc owned_by finance:cust_qf
- Key rationale: Same as t01 but the Canadian order form (MSA-2025-031) exits: Amendment 1 + Amendment 2.

## pilot_quanta_001_t03 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **EXACT SCOPE**; submitted total $245,000 vs correct $245,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: D002 supersedes D001 [2026-03-01, None); D008 supersedes D002 [2026-11-01, None); D001 covered_by E003; D002 covered_by E003; D003 covered_by E003; D008 covered_by E003
- Key rationale: Same as t01 but the Canadian order form (MSA-2025-031) exits: Amendment 1 + Amendment 2.

# Objective-conditioned transitions (predicted vs correct membership)

## pilot_helix_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Helix Diagnostics Inc. $150,000 [open] | in/in | in/in | out/out |
| D002 opportunity Helix Labs GmbH (via Northbridge Systems AG) $90,000 [open] | in/in | out/out | in/in |
| D003 opportunity Helix Labs GmbH (via Brightpath Shared Services Ltd.) $40,000 [open] | in/in | in/in | out/out |
| D004 opportunity Helix Health Partners LLC $110,000 [open] | out/out | out/out | out/out |
| D005 opportunity Northbridge Systems AG $60,000 [open] | out/out | out/out | out/out |
| D006 opportunity Corvane Logistics SE (via Northbridge Systems AG) $75,000 [open] | out/out | out/out | out/out |
| D007 opportunity Helix Diagnostics Inc. $50,000 [closed_lost] | out/out | out/out | out/out |

## pilot_helix_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Helix Diagnostics Inc. $150,000 [open] | in/in | in/in | out/out |
| D002 opportunity Helix Labs GmbH (via Northbridge Systems AG) $90,000 [open] | in/in | out/out | in/in |
| D003 opportunity Helix Labs GmbH (via Brightpath Shared Services Ltd.) $40,000 [open] | in/in | in/in | out/out |
| D004 opportunity Helix Health Partners LLC $110,000 [open] | in/out ❌ | in/out ❌ | out/out |
| D005 opportunity Northbridge Systems AG $60,000 [open] | in/out ❌ | out/out | out/out |
| D006 opportunity Corvane Logistics SE (via Northbridge Systems AG) $75,000 [open] | out/out | out/out | out/out |
| D007 opportunity Helix Diagnostics Inc. $50,000 [closed_lost] | out/out | out/out | out/out |

## pilot_orion_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Orion Robotics Ltd. $100,000 [open] | in/in | in/in | out/out |
| D002 opportunity Vantage Sensors Inc. $80,000 [open] | in/in | in/out ❌ | in/in |
| D003 opportunity Vantage Sensors Inc. $45,000 [open] | in/in | in/in | in/out ❌ |
| D004 opportunity Keel Marine Controls AS $70,000 [open] | out/out | out/in ❌ | out/out |
| D005 opportunity Keel Marine Controls AS $30,000 [open] | out/out | out/out | out/out |
| D006 opportunity Orionis Software GmbH $55,000 [open] | out/out | out/out | out/out |
| D007 opportunity Orion Robotics Ltd. $40,000 [closed_won] | out/out | out/out | out/out |

## pilot_orion_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 opportunity Orion Robotics Ltd. $100,000 [open] | in/in | in/in | out/out |
| D002 opportunity Vantage Sensors Inc. $80,000 [open] | in/in | in/out ❌ | in/in |
| D003 opportunity Vantage Sensors Inc. $45,000 [open] | in/in | in/in | in/out ❌ |
| D004 opportunity Keel Marine Controls AS $70,000 [open] | out/out | in/in | out/out |
| D005 opportunity Keel Marine Controls AS $30,000 [open] | out/out | in/out ❌ | out/out |
| D006 opportunity Orionis Software GmbH $55,000 [open] | in/out ❌ | in/out ❌ | out/out |
| D007 opportunity Orion Robotics Ltd. $40,000 [closed_won] | out/out | out/out | out/out |

## pilot_quanta_001 | deepseek-ai/DeepSeek-V4.1-Flash | B | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Quanta Freight Inc. $180,000 [signed] | out/out | out/out | out/out |
| D002 amendment Quanta Freight Inc. $210,000 [signed] | in/in | out/out | in/in |
| D003 amendment Quanta Freight Inc. $35,000 [signed] | in/in | out/out | in/in |
| D004 renewal Quanta Freight Inc. $250,000 [open] | out/out | in/in | out/out |
| D005 contract_version Quanta Freight Canada ULC $60,000 [signed] | in/in | out/out | out/out |
| D006 renewal Quanta Freight Canada ULC $65,000 [open] | out/out | in/in | out/out |
| D007 contract_version Quantum Freightworks LLC $90,000 [signed] | out/out | out/out | out/out |
| D008 amendment Quanta Freight Inc. $240,000 [signed] | out/out | out/out | out/out |
| D009 renewal Quantum Freightworks LLC $95,000 [open] | out/out | out/out | out/out |

## pilot_quanta_001 | deepseek-ai/DeepSeek-V4.1-Flash | C | repeat 0

| record | t01 pred/gold | t02 pred/gold | t03 pred/gold |
|---|---|---|---|
| D001 contract_version Quanta Freight Inc. $180,000 [signed] | out/out | out/out | out/out |
| D002 amendment Quanta Freight Inc. $210,000 [signed] | in/in | out/out | in/in |
| D003 amendment Quanta Freight Inc. $35,000 [signed] | in/in | out/out | in/in |
| D004 renewal Quanta Freight Inc. $250,000 [open] | out/out | in/in | out/out |
| D005 contract_version Quanta Freight Canada ULC $60,000 [signed] | in/in | out/out | out/out |
| D006 renewal Quanta Freight Canada ULC $65,000 [open] | out/out | in/in | out/out |
| D007 contract_version Quantum Freightworks LLC $90,000 [signed] | in/out ❌ | out/out | out/out |
| D008 amendment Quanta Freight Inc. $240,000 [signed] | out/out | out/out | out/out |
| D009 renewal Quantum Freightworks LLC $95,000 [open] | out/out | in/out ❌ | out/out |

