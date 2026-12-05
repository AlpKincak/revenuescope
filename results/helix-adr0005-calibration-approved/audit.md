# Failure audit (Alp, DATA-04) — audit view, not the official score

## Summary (cross-check only; official numbers come from Luc's grader)

| model | split | condition | runs | valid submissions | exact scope | right total, wrong records |
|---|---|---|---:|---:|---:|---:|
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | B | 1 | 1 | 1 | 0 |
| deepseek-ai/DeepSeek-V4.1-Flash | pilot | C | 1 | 1 | 0 | 0 |

## pilot_helix_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition B | status completed

- **EXACT SCOPE**; submitted total $190,000 vs correct $190,000; gross scope error $0 (0% of eligible universe)
- Asserted relationships: finance:le_01 owns finance:le_02; finance:le_01 owns finance:le_07; finance:le_02 owns finance:le_03; crm:opp_2101 end_customer_is finance:le_02; crm:opp_2101 contracting_party_is finance:le_02; crm:opp_2103 end_customer_is finance:le_03; crm:opp_2103 contracting_party_is finance:le_07
- Key rationale: D003 stays in: Brightpath is a wholly owned group company (finance:own_01) even though CRM shows no parent. D002 exits: contracted through outside distributor Northbridge.

## pilot_helix_001_t02 | deepseek-ai/DeepSeek-V4.1-Flash | condition C | status completed

- **WRONG SCOPE**; submitted total $300,000 vs correct $190,000; gross scope error $110,000 (19% of eligible universe)
- Extra: D004 opportunity Helix Health Partners LLC $110,000 [open]
- Asserted relationships: E001 owns E002; E001 owns E007; E002 owns E003; E002 contracting_party_of D001; E002 end_customer_of D001; E007 contracting_party_of D003; E003 end_customer_of D003; E005 contracting_party_of D004; E005 end_customer_of D004; E004 reseller_for E003; E004 reseller_for E006
- Key rationale: D003 stays in: Brightpath is a wholly owned group company (finance:own_01) even though CRM shows no parent. D002 exits: contracted through outside distributor Northbridge.

# Objective-conditioned transitions (predicted vs correct membership)

