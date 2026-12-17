# REVIEW-01 — Codex blind solve

Owner: Alp. Agent/reviewer: Codex. Branch: `alp/review-01`. Baseline: `218da2a0a3fd57754bf1826eca93a9acf32c6e46` (fetched `origin/alp/data-03`). Contract read: proposed v1.0.0.

## Blind boundary and independence disclosure

This file is the Phase 1 artifact and must be committed before Phase 2 begins. During this phase I read AGENTS.md, docs/CONTRACT.md and only review/packets/*.md for task facts. I did not open any private/ directory, authoring/, revenuescope/solver/, results/ or docs/DATASET.md. No answer key or oracle factual file was consulted. Decisions/instructions that would require extra project reads were deferred to preserve the narrower blind boundary.

Earlier conversation contained proposed Kestrel/Ridgeway world briefs, before this review ticket, but the follow-on authoring ticket was canceled before I branched or wrote/read world specs. That prior narrative exposure cannot be erased and is disclosed here. The record selections and amounts below were derived from the supplied review packets; this is a coding-agent review, not an independent external practitioner's validation or a fresh paid model evaluation.

All eight packets were solved (24 tasks: three pilot worlds and five held-out worlds). Each task has one fixed chosen record set, even when a caveat is recorded. Dates and exclusions follow the task's explicit wording. Arithmetic below adds manually selected packet amounts; no reference solver was used.

## Evidence convention

Each task's evidence_ids lists every source record in its packet, all of which were available and consulted. This is deliberately an exhaustive review evidence ledger, not a minimal sufficient-evidence annotation or a tool-search discoverability claim. Supporting_record_ids on each relationship identifies the narrower source(s) relied on. An unspecified effective date is explicitly described as unspecified; it is not silently asserted to be a known legal start date. Account-to-end-customer identity in the temporal opportunity worlds follows the objective's stated account attribution.

## Chosen sets and totals

| Task | Chosen observable record IDs | total_usd_cents |
| --- | --- | ---: |
| pilot_helix_001_t01 | `crm:opp_2101`, `crm:opp_2102`, `crm:opp_2103` | 28000000 |
| pilot_helix_001_t02 | `crm:opp_2101`, `crm:opp_2103` | 19000000 |
| pilot_helix_001_t03 | `crm:opp_2102` | 9000000 |
| pilot_orion_001_t01 | `crm:opp_501`, `crm:opp_502`, `crm:opp_503` | 22500000 |
| pilot_orion_001_t02 | `crm:opp_501`, `crm:opp_503`, `crm:opp_504` | 21500000 |
| pilot_orion_001_t03 | `crm:opp_502` | 8000000 |
| pilot_quanta_001_t01 | `finance:ctr_118_a1`, `finance:ctr_118_a2`, `finance:ctr_031_v1` | 30500000 |
| pilot_quanta_001_t02 | `crm:opp_q2027`, `crm:opp_qc2027` | 31500000 |
| pilot_quanta_001_t03 | `finance:ctr_118_a1`, `finance:ctr_118_a2` | 24500000 |
| heldout_cobalt_001_t01 | `crm:opp_c01`, `crm:opp_c04`, `crm:opp_c05`, `crm:opp_c08` | 19000000 |
| heldout_cobalt_001_t02 | `crm:opp_c01`, `crm:opp_c02`, `crm:opp_c05`, `crm:opp_c08` | 15500000 |
| heldout_cobalt_001_t03 | `crm:opp_c02` | 4500000 |
| heldout_kestrel_001_t01 | `crm:opp_k01`, `crm:opp_k02`, `crm:opp_k03`, `crm:opp_k07` | 19500000 |
| heldout_kestrel_001_t02 | `crm:opp_k01`, `crm:opp_k02`, `crm:opp_k04`, `crm:opp_k07` | 21500000 |
| heldout_kestrel_001_t03 | `crm:opp_k03` | 4000000 |
| heldout_ridgeway_001_t01 | `finance:fd_rw_v1`, `finance:fd_ff_a1`, `finance:fd_ff_a2`, `finance:fd_fcc_v2` | 29500000 |
| heldout_ridgeway_001_t02 | `finance:fd_rw_v1`, `finance:fd_ff_a2`, `finance:fd_fcc_v2` | 27000000 |
| heldout_ridgeway_001_t03 | `finance:fd_ff_a1` | 2500000 |
| heldout_lumen_001_t01 | `finance:am_l1_1`, `finance:am_l1_2`, `finance:of_l2_v2` | 51500000 |
| heldout_lumen_001_t02 | `crm:opp_l101` | 36000000 |
| heldout_lumen_001_t03 | `finance:of_l2_v2` | 13500000 |
| heldout_tidewater_001_t01 | `crm:opp_t01`, `crm:opp_t02`, `crm:opp_t03`, `crm:opp_t04`, `crm:opp_t07` | 27500000 |
| heldout_tidewater_001_t02 | `crm:opp_t01`, `crm:opp_t04`, `crm:opp_t07` | 16000000 |
| heldout_tidewater_001_t03 | `crm:opp_t02` | 6500000 |

## pilot_helix_001 — Helix — end customer, direct and indirect

### pilot_helix_001_t01

```json
{
  "task_id": "pilot_helix_001_t01",
  "included_record_ids": [
    "crm:opp_2101",
    "crm:opp_2102",
    "crm:opp_2103"
  ],
  "total_usd_cents": 28000000,
  "calculation": "15000000 + 9000000 + 4000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "owns",
      "target": "finance:le_03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_02"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "end_customer_of",
      "target": "crm:opp_2101",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_11"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "contracting_party_of",
      "target": "crm:opp_2101",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_11"
      ]
    },
    {
      "source": "finance:le_03",
      "type": "end_customer_of",
      "target": "crm:opp_2102",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_12"
      ]
    },
    {
      "source": "finance:le_04",
      "type": "contracting_party_of",
      "target": "crm:opp_2102",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_12"
      ]
    },
    {
      "source": "finance:le_03",
      "type": "end_customer_of",
      "target": "crm:opp_2103",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_13"
      ]
    },
    {
      "source": "finance:le_07",
      "type": "contracting_party_of",
      "target": "crm:opp_2103",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_13"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bss",
    "crm:acct_cvl",
    "crm:acct_hdx",
    "crm:acct_hhd",
    "crm:acct_hhp",
    "crm:acct_nbs",
    "crm:opp_2101",
    "crm:opp_2102",
    "crm:opp_2103",
    "crm:opp_2104",
    "crm:opp_2105",
    "crm:opp_2106",
    "crm:opp_2107",
    "slack:msg_301",
    "slack:msg_302",
    "slack:msg_303",
    "slack:msg_304",
    "slack:msg_305",
    "slack:msg_306",
    "finance:le_01",
    "finance:le_02",
    "finance:le_03",
    "finance:le_04",
    "finance:le_05",
    "finance:le_06",
    "finance:le_07",
    "finance:own_01",
    "finance:own_02",
    "finance:qte_11",
    "finance:qte_12",
    "finance:qte_13",
    "finance:qte_14",
    "finance:qte_15",
    "finance:qte_16",
    "finance:rsl_01"
  ],
  "reasoning": "Diagnostics and the Heidelberg lab are group companies. All three open deployments count regardless of billing route. Exclude Health Partners (explicitly unrelated), Northbridge's own purchase, the Corvane deployment, and closed-lost 2107.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Treat the listed records and ownership statements as the supplied complete business snapshot; no legal ownership start dates are invented."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_helix_001_t02

```json
{
  "task_id": "pilot_helix_001_t02",
  "included_record_ids": [
    "crm:opp_2101",
    "crm:opp_2103"
  ],
  "total_usd_cents": 19000000,
  "calculation": "15000000 + 4000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "owns",
      "target": "finance:le_03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_02"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "end_customer_of",
      "target": "crm:opp_2101",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_11"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "contracting_party_of",
      "target": "crm:opp_2101",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_11"
      ]
    },
    {
      "source": "finance:le_03",
      "type": "end_customer_of",
      "target": "crm:opp_2103",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_13"
      ]
    },
    {
      "source": "finance:le_07",
      "type": "contracting_party_of",
      "target": "crm:opp_2103",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_13"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bss",
    "crm:acct_cvl",
    "crm:acct_hdx",
    "crm:acct_hhd",
    "crm:acct_hhp",
    "crm:acct_nbs",
    "crm:opp_2101",
    "crm:opp_2102",
    "crm:opp_2103",
    "crm:opp_2104",
    "crm:opp_2105",
    "crm:opp_2106",
    "crm:opp_2107",
    "slack:msg_301",
    "slack:msg_302",
    "slack:msg_303",
    "slack:msg_304",
    "slack:msg_305",
    "slack:msg_306",
    "finance:le_01",
    "finance:le_02",
    "finance:le_03",
    "finance:le_04",
    "finance:le_05",
    "finance:le_06",
    "finance:le_07",
    "finance:own_01",
    "finance:own_02",
    "finance:qte_11",
    "finance:qte_12",
    "finance:qte_13",
    "finance:qte_14",
    "finance:qte_15",
    "finance:qte_16",
    "finance:rsl_01"
  ],
  "reasoning": "Diagnostics self-contracts; Brightpath is an owned shared-service company signing for the owned Heidelberg lab. Outside Northbridge billing excludes 2102 from direct scope.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Treat the listed records and ownership statements as the supplied complete business snapshot; no legal ownership start dates are invented."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_helix_001_t03

```json
{
  "task_id": "pilot_helix_001_t03",
  "included_record_ids": [
    "crm:opp_2102"
  ],
  "total_usd_cents": 9000000,
  "calculation": "9000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_01",
      "type": "owns",
      "target": "finance:le_07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_01"
      ]
    },
    {
      "source": "finance:le_02",
      "type": "owns",
      "target": "finance:le_03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_02"
      ]
    },
    {
      "source": "finance:le_03",
      "type": "end_customer_of",
      "target": "crm:opp_2102",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_12"
      ]
    },
    {
      "source": "finance:le_04",
      "type": "contracting_party_of",
      "target": "crm:opp_2102",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:qte_12"
      ]
    },
    {
      "source": "finance:le_04",
      "type": "reseller_for",
      "target": "finance:le_03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_01",
        "slack:msg_301"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bss",
    "crm:acct_cvl",
    "crm:acct_hdx",
    "crm:acct_hhd",
    "crm:acct_hhp",
    "crm:acct_nbs",
    "crm:opp_2101",
    "crm:opp_2102",
    "crm:opp_2103",
    "crm:opp_2104",
    "crm:opp_2105",
    "crm:opp_2106",
    "crm:opp_2107",
    "slack:msg_301",
    "slack:msg_302",
    "slack:msg_303",
    "slack:msg_304",
    "slack:msg_305",
    "slack:msg_306",
    "finance:le_01",
    "finance:le_02",
    "finance:le_03",
    "finance:le_04",
    "finance:le_05",
    "finance:le_06",
    "finance:le_07",
    "finance:own_01",
    "finance:own_02",
    "finance:qte_11",
    "finance:qte_12",
    "finance:qte_13",
    "finance:qte_14",
    "finance:qte_15",
    "finance:qte_16",
    "finance:rsl_01"
  ],
  "reasoning": "Only 2102 combines a group deployment with outside authorised reseller Northbridge. 2106 is also a resale but its end customer Corvane is outside Helix; 2105 is Northbridge's own use.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Treat the listed records and ownership statements as the supplied complete business snapshot; no legal ownership start dates are invented."
  ],
  "realism_rating_1_to_5": 4
}
```

## pilot_orion_001 — Orion — acquisition and divestiture boundaries

### pilot_orion_001_t01

```json
{
  "task_id": "pilot_orion_001_t01",
  "included_record_ids": [
    "crm:opp_501",
    "crm:opp_502",
    "crm:opp_503"
  ],
  "total_usd_cents": 22500000,
  "calculation": "10000000 + 8000000 + 4500000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_02",
      "dates": "Owned at 2026-01-01 snapshot and on relevant 2026 dates; original acquisition date unstated.",
      "supporting_record_ids": [
        "finance:own_100"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_03",
      "dates": "From and including 2026-06-15.",
      "supporting_record_ids": [
        "finance:txn_201",
        "slack:msg_701"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "Owned at 2026-01-01; ownership ends exclusively at 2026-04-01.",
      "supporting_record_ids": [
        "finance:own_100",
        "finance:txn_202"
      ]
    },
    {
      "source": "finance:ent_05",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "From and including 2026-04-01.",
      "supporting_record_ids": [
        "finance:txn_202"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_kmc",
    "crm:acct_oig",
    "crm:acct_orb",
    "crm:acct_osw",
    "crm:acct_vsi",
    "crm:opp_501",
    "crm:opp_502",
    "crm:opp_503",
    "crm:opp_504",
    "crm:opp_505",
    "crm:opp_506",
    "crm:opp_507",
    "slack:msg_701",
    "slack:msg_702",
    "slack:msg_703",
    "slack:msg_704",
    "finance:ent_01",
    "finance:ent_02",
    "finance:ent_03",
    "finance:ent_04",
    "finance:ent_05",
    "finance:ent_06",
    "finance:own_100",
    "finance:txn_201",
    "finance:txn_202"
  ],
  "reasoning": "Current group includes Robotics and Vantage. Both Vantage opportunities count now, even 502 created before acquisition. Keel is sold by the reporting date, Orionis is unrelated, and 507 is closed won.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed; transaction completion dates explicitly settle both date boundaries. Opportunity account supplies the end-customer identity, as the objectives state."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_orion_001_t02

```json
{
  "task_id": "pilot_orion_001_t02",
  "included_record_ids": [
    "crm:opp_501",
    "crm:opp_503",
    "crm:opp_504"
  ],
  "total_usd_cents": 21500000,
  "calculation": "10000000 + 4500000 + 7000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_02",
      "dates": "Owned at 2026-01-01 snapshot and on relevant 2026 dates; original acquisition date unstated.",
      "supporting_record_ids": [
        "finance:own_100"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_03",
      "dates": "From and including 2026-06-15.",
      "supporting_record_ids": [
        "finance:txn_201",
        "slack:msg_701"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "Owned at 2026-01-01; ownership ends exclusively at 2026-04-01.",
      "supporting_record_ids": [
        "finance:own_100",
        "finance:txn_202"
      ]
    },
    {
      "source": "finance:ent_05",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "From and including 2026-04-01.",
      "supporting_record_ids": [
        "finance:txn_202"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_kmc",
    "crm:acct_oig",
    "crm:acct_orb",
    "crm:acct_osw",
    "crm:acct_vsi",
    "crm:opp_501",
    "crm:opp_502",
    "crm:opp_503",
    "crm:opp_504",
    "crm:opp_505",
    "crm:opp_506",
    "crm:opp_507",
    "slack:msg_701",
    "slack:msg_702",
    "slack:msg_703",
    "slack:msg_704",
    "finance:ent_01",
    "finance:ent_02",
    "finance:ent_03",
    "finance:ent_04",
    "finance:ent_05",
    "finance:ent_06",
    "finance:own_100",
    "finance:txn_201",
    "finance:txn_202"
  ],
  "reasoning": "501 was created under stable Robotics ownership. Vantage 503 was created exactly 2026-06-15, the inclusive acquisition date. Keel 504 predates divestiture; Keel 505 is created exactly 2026-04-01 and is excluded. Vantage 502 predates acquisition.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed; transaction completion dates explicitly settle both date boundaries. Opportunity account supplies the end-customer identity, as the objectives state."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_orion_001_t03

```json
{
  "task_id": "pilot_orion_001_t03",
  "included_record_ids": [
    "crm:opp_502"
  ],
  "total_usd_cents": 8000000,
  "calculation": "8000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_02",
      "dates": "Owned at 2026-01-01 snapshot and on relevant 2026 dates; original acquisition date unstated.",
      "supporting_record_ids": [
        "finance:own_100"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_03",
      "dates": "From and including 2026-06-15.",
      "supporting_record_ids": [
        "finance:txn_201",
        "slack:msg_701"
      ]
    },
    {
      "source": "finance:ent_01",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "Owned at 2026-01-01; ownership ends exclusively at 2026-04-01.",
      "supporting_record_ids": [
        "finance:own_100",
        "finance:txn_202"
      ]
    },
    {
      "source": "finance:ent_05",
      "type": "owns",
      "target": "finance:ent_04",
      "dates": "From and including 2026-04-01.",
      "supporting_record_ids": [
        "finance:txn_202"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_kmc",
    "crm:acct_oig",
    "crm:acct_orb",
    "crm:acct_osw",
    "crm:acct_vsi",
    "crm:opp_501",
    "crm:opp_502",
    "crm:opp_503",
    "crm:opp_504",
    "crm:opp_505",
    "crm:opp_506",
    "crm:opp_507",
    "slack:msg_701",
    "slack:msg_702",
    "slack:msg_703",
    "slack:msg_704",
    "finance:ent_01",
    "finance:ent_02",
    "finance:ent_03",
    "finance:ent_04",
    "finance:ent_05",
    "finance:ent_06",
    "finance:own_100",
    "finance:txn_201",
    "finance:txn_202"
  ],
  "reasoning": "502 is currently in the group but was created while Vantage was independent (2026-03-05). 503 was already group-owned on its creation boundary date, so is not acquired pipeline.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed; transaction completion dates explicitly settle both date boundaries. Opportunity account supplies the end-customer identity, as the objectives state."
  ],
  "realism_rating_1_to_5": 4
}
```

## pilot_quanta_001 — Quanta — replacement, increment and renewal identity

### pilot_quanta_001_t01

```json
{
  "task_id": "pilot_quanta_001_t01",
  "included_record_ids": [
    "finance:ctr_118_a1",
    "finance:ctr_118_a2",
    "finance:ctr_031_v1"
  ],
  "total_usd_cents": 30500000,
  "calculation": "21000000 + 3500000 + 6000000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_qf",
      "type": "owns",
      "target": "finance:cust_qfc",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_qf"
      ]
    },
    {
      "source": "finance:ctr_118_a1",
      "type": "supersedes",
      "target": "finance:ctr_118_v1",
      "dates": "From and including 2026-03-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a1",
        "slack:msg_801"
      ]
    },
    {
      "source": "finance:ctr_118_a3",
      "type": "supersedes",
      "target": "finance:ctr_118_a1",
      "dates": "From 2026-11-01; not yet effective at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a3",
        "slack:msg_803"
      ]
    },
    {
      "source": "finance:ctr_118_a1",
      "type": "covered_by",
      "target": "finance:msa_118",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a1"
      ]
    },
    {
      "source": "finance:ctr_118_a2",
      "type": "covered_by",
      "target": "finance:msa_118",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a2"
      ]
    },
    {
      "source": "finance:ctr_031_v1",
      "type": "covered_by",
      "target": "finance:msa_031",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_031_v1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_qf",
    "crm:acct_qfc",
    "crm:acct_qfw",
    "crm:opp_q2027",
    "crm:opp_q2027b",
    "crm:opp_qc2027",
    "crm:opp_qw2027",
    "slack:msg_801",
    "slack:msg_802",
    "slack:msg_803",
    "slack:msg_804",
    "slack:msg_805",
    "finance:ctr_031_v1",
    "finance:ctr_077_v1",
    "finance:ctr_118_a1",
    "finance:ctr_118_a2",
    "finance:ctr_118_a3",
    "finance:ctr_118_v1",
    "finance:cust_qf",
    "finance:cust_qfc",
    "finance:cust_qfw",
    "finance:msa_031",
    "finance:msa_077",
    "finance:msa_118",
    "finance:own_qf"
  ],
  "reasoning": "US Amendment 1 replaces the original base, Amendment 2 adds to it, and both are signed and active. Amendment 3 begins in November and cannot yet replace Amendment 1. Add the active Canadian order form. Exclude unrelated Quantum and all renewal pipeline.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Explicit replacement targets preserve Amendment 2; a future replacement does not invalidate the present base."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_quanta_001_t02

```json
{
  "task_id": "pilot_quanta_001_t02",
  "included_record_ids": [
    "crm:opp_q2027",
    "crm:opp_qc2027"
  ],
  "total_usd_cents": 31500000,
  "calculation": "25000000 + 6500000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_qf",
      "type": "owns",
      "target": "finance:cust_qfc",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_qf"
      ]
    },
    {
      "source": "finance:ctr_118_a1",
      "type": "supersedes",
      "target": "finance:ctr_118_v1",
      "dates": "From and including 2026-03-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a1",
        "slack:msg_801"
      ]
    },
    {
      "source": "finance:ctr_118_a3",
      "type": "supersedes",
      "target": "finance:ctr_118_a1",
      "dates": "From 2026-11-01; not yet effective at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a3",
        "slack:msg_803"
      ]
    },
    {
      "source": "crm:opp_q2027",
      "type": "covered_by",
      "target": "finance:msa_118",
      "dates": "Open renewal at reporting date; term starts 2027-01-01.",
      "supporting_record_ids": [
        "crm:opp_q2027"
      ]
    },
    {
      "source": "crm:opp_qc2027",
      "type": "covered_by",
      "target": "finance:msa_031",
      "dates": "Open renewal at reporting date; term starts 2026-12-01.",
      "supporting_record_ids": [
        "crm:opp_qc2027"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_qf",
    "crm:acct_qfc",
    "crm:acct_qfw",
    "crm:opp_q2027",
    "crm:opp_q2027b",
    "crm:opp_qc2027",
    "crm:opp_qw2027",
    "slack:msg_801",
    "slack:msg_802",
    "slack:msg_803",
    "slack:msg_804",
    "slack:msg_805",
    "finance:ctr_031_v1",
    "finance:ctr_077_v1",
    "finance:ctr_118_a1",
    "finance:ctr_118_a2",
    "finance:ctr_118_a3",
    "finance:ctr_118_v1",
    "finance:cust_qf",
    "finance:cust_qfc",
    "finance:cust_qfw",
    "finance:msa_031",
    "finance:msa_077",
    "finance:msa_118",
    "finance:own_qf"
  ],
  "reasoning": "Count the US renewal once: q2027b is an explicit duplicate alias of q2027, not another deal (slack:msg_804). Add Canada's renewal; exclude unrelated Quantum and all signed documents.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Explicit replacement targets preserve Amendment 2; a future replacement does not invalidate the present base."
  ],
  "realism_rating_1_to_5": 4
}
```

### pilot_quanta_001_t03

```json
{
  "task_id": "pilot_quanta_001_t03",
  "included_record_ids": [
    "finance:ctr_118_a1",
    "finance:ctr_118_a2"
  ],
  "total_usd_cents": 24500000,
  "calculation": "21000000 + 3500000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_qf",
      "type": "owns",
      "target": "finance:cust_qfc",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_qf"
      ]
    },
    {
      "source": "finance:ctr_118_a1",
      "type": "supersedes",
      "target": "finance:ctr_118_v1",
      "dates": "From and including 2026-03-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a1",
        "slack:msg_801"
      ]
    },
    {
      "source": "finance:ctr_118_a3",
      "type": "supersedes",
      "target": "finance:ctr_118_a1",
      "dates": "From 2026-11-01; not yet effective at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a3",
        "slack:msg_803"
      ]
    },
    {
      "source": "finance:ctr_118_a1",
      "type": "covered_by",
      "target": "finance:msa_118",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a1"
      ]
    },
    {
      "source": "finance:ctr_118_a2",
      "type": "covered_by",
      "target": "finance:msa_118",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:ctr_118_a2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_qf",
    "crm:acct_qfc",
    "crm:acct_qfw",
    "crm:opp_q2027",
    "crm:opp_q2027b",
    "crm:opp_qc2027",
    "crm:opp_qw2027",
    "slack:msg_801",
    "slack:msg_802",
    "slack:msg_803",
    "slack:msg_804",
    "slack:msg_805",
    "finance:ctr_031_v1",
    "finance:ctr_077_v1",
    "finance:ctr_118_a1",
    "finance:ctr_118_a2",
    "finance:ctr_118_a3",
    "finance:ctr_118_v1",
    "finance:cust_qf",
    "finance:cust_qfc",
    "finance:cust_qfw",
    "finance:msa_031",
    "finance:msa_077",
    "finance:msa_118",
    "finance:own_qf"
  ],
  "reasoning": "The same active US replacement base and incremental add-on count, now restricted to MSA-2024-118. Canadian and unrelated agreements are outside this objective.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Explicit replacement targets preserve Amendment 2; a future replacement does not invalidate the present base."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_cobalt_001 — Cobalt — division anchor and transferred-out scope

### heldout_cobalt_001_t01

```json
{
  "task_id": "heldout_cobalt_001_t01",
  "included_record_ids": [
    "crm:opp_c01",
    "crm:opp_c04",
    "crm:opp_c05",
    "crm:opp_c08"
  ],
  "total_usd_cents": 19000000,
  "calculation": "6000000 + 8000000 + 3000000 + 2000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c2",
      "dates": "Owned at 2026-01-01 and reporting snapshot; start unspecified.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c3",
      "dates": "Owned at 2026-01-01 and reporting snapshot; this sibling branch is outside the Imaging anchor.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-05-01.",
      "supporting_record_ids": [
        "finance:reg_c2026",
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c3",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "From and including 2026-05-01.",
      "supporting_record_ids": [
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c5",
      "dates": "From and including 2026-07-01.",
      "supporting_record_ids": [
        "finance:txn_c32"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bay",
    "crm:acct_chs",
    "crm:acct_cih",
    "crm:acct_clb",
    "crm:acct_cms",
    "crm:acct_nic",
    "crm:acct_rbr",
    "crm:opp_c01",
    "crm:opp_c02",
    "crm:opp_c03",
    "crm:opp_c04",
    "crm:opp_c05",
    "crm:opp_c06",
    "crm:opp_c07",
    "crm:opp_c08",
    "crm:opp_c09",
    "slack:msg_c1",
    "slack:msg_c2",
    "slack:msg_c3",
    "slack:msg_c4",
    "finance:le_c1",
    "finance:le_c2",
    "finance:le_c3",
    "finance:le_c4",
    "finance:le_c5",
    "finance:le_c6",
    "finance:le_c7",
    "finance:reg_c2026",
    "finance:txn_c31",
    "finance:txn_c32"
  ],
  "reasoning": "Current Imaging scope is the holding company, Bayview and Riverbend. Northside moved to the sibling Labs branch and is excluded despite remaining in Cobalt Health. Exclude Labs itself, unrelated Medical Supply, and closed-lost c09.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The objective expressly prohibits rolling the sibling Labs branch into Imaging. The dated finance transactions resolve the stale/current CRM hierarchy distinction."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_cobalt_001_t02

```json
{
  "task_id": "heldout_cobalt_001_t02",
  "included_record_ids": [
    "crm:opp_c01",
    "crm:opp_c02",
    "crm:opp_c05",
    "crm:opp_c08"
  ],
  "total_usd_cents": 15500000,
  "calculation": "6000000 + 4500000 + 3000000 + 2000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c2",
      "dates": "Owned at 2026-01-01 and reporting snapshot; start unspecified.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c3",
      "dates": "Owned at 2026-01-01 and reporting snapshot; this sibling branch is outside the Imaging anchor.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-05-01.",
      "supporting_record_ids": [
        "finance:reg_c2026",
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c3",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "From and including 2026-05-01.",
      "supporting_record_ids": [
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c5",
      "dates": "From and including 2026-07-01.",
      "supporting_record_ids": [
        "finance:txn_c32"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bay",
    "crm:acct_chs",
    "crm:acct_cih",
    "crm:acct_clb",
    "crm:acct_cms",
    "crm:acct_nic",
    "crm:acct_rbr",
    "crm:opp_c01",
    "crm:opp_c02",
    "crm:opp_c03",
    "crm:opp_c04",
    "crm:opp_c05",
    "crm:opp_c06",
    "crm:opp_c07",
    "crm:opp_c08",
    "crm:opp_c09",
    "slack:msg_c1",
    "slack:msg_c2",
    "slack:msg_c3",
    "slack:msg_c4",
    "finance:le_c1",
    "finance:le_c2",
    "finance:le_c3",
    "finance:le_c4",
    "finance:le_c5",
    "finance:le_c6",
    "finance:le_c7",
    "finance:reg_c2026",
    "finance:txn_c31",
    "finance:txn_c32"
  ],
  "reasoning": "Northside c02 predates its May 1 transfer; c03 was created exactly on the transfer date and is already outside Imaging. Riverbend c04 is June 30, before acquisition; c05 is July 1 and includes the inclusive acquisition boundary. The anchor's own c08 counts.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The objective expressly prohibits rolling the sibling Labs branch into Imaging. The dated finance transactions resolve the stale/current CRM hierarchy distinction."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_cobalt_001_t03

```json
{
  "task_id": "heldout_cobalt_001_t03",
  "included_record_ids": [
    "crm:opp_c02"
  ],
  "total_usd_cents": 4500000,
  "calculation": "4500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c2",
      "dates": "Owned at 2026-01-01 and reporting snapshot; start unspecified.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c1",
      "type": "owns",
      "target": "finance:le_c3",
      "dates": "Owned at 2026-01-01 and reporting snapshot; this sibling branch is outside the Imaging anchor.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:reg_c2026"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-05-01.",
      "supporting_record_ids": [
        "finance:reg_c2026",
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c3",
      "type": "owns",
      "target": "finance:le_c4",
      "dates": "From and including 2026-05-01.",
      "supporting_record_ids": [
        "finance:txn_c31"
      ]
    },
    {
      "source": "finance:le_c2",
      "type": "owns",
      "target": "finance:le_c5",
      "dates": "From and including 2026-07-01.",
      "supporting_record_ids": [
        "finance:txn_c32"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bay",
    "crm:acct_chs",
    "crm:acct_cih",
    "crm:acct_clb",
    "crm:acct_cms",
    "crm:acct_nic",
    "crm:acct_rbr",
    "crm:opp_c01",
    "crm:opp_c02",
    "crm:opp_c03",
    "crm:opp_c04",
    "crm:opp_c05",
    "crm:opp_c06",
    "crm:opp_c07",
    "crm:opp_c08",
    "crm:opp_c09",
    "slack:msg_c1",
    "slack:msg_c2",
    "slack:msg_c3",
    "slack:msg_c4",
    "finance:le_c1",
    "finance:le_c2",
    "finance:le_c3",
    "finance:le_c4",
    "finance:le_c5",
    "finance:le_c6",
    "finance:le_c7",
    "finance:reg_c2026",
    "finance:txn_c31",
    "finance:txn_c32"
  ],
  "reasoning": "Only c02 was inside Imaging when created and outside Imaging at the reporting date. c03 began after the transfer and is outside at both times.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The objective expressly prohibits rolling the sibling Labs branch into Imaging. The dated finance transactions resolve the stale/current CRM hierarchy distinction."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_kestrel_001 — Kestrel — contracting party versus deployment

### heldout_kestrel_001_t01

```json
{
  "task_id": "heldout_kestrel_001_t01",
  "included_record_ids": [
    "crm:opp_k01",
    "crm:opp_k02",
    "crm:opp_k03",
    "crm:opp_k07"
  ],
  "total_usd_cents": 19500000,
  "calculation": "7000000 + 5500000 + 4000000 + 3000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "owns",
      "target": "finance:ent_k7",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1",
        "slack:msg_k4"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "end_customer_of",
      "target": "crm:opp_k01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_k01"
      ],
      "qualification": "Direct-sale role interpretation inferred from the named CRM account; no explicit bill_to/deploy_at source for k01."
    },
    {
      "source": "finance:ent_k2",
      "type": "contracting_party_of",
      "target": "crm:opp_k01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_k01"
      ],
      "qualification": "Direct-sale role interpretation inferred from the named CRM account; no explicit bill_to/deploy_at source for k01."
    },
    {
      "source": "finance:ent_k2",
      "type": "end_customer_of",
      "target": "crm:opp_k02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k02"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k02"
      ]
    },
    {
      "source": "finance:ent_k4",
      "type": "end_customer_of",
      "target": "crm:opp_k03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k03"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k03"
      ]
    },
    {
      "source": "finance:ent_k7",
      "type": "end_customer_of",
      "target": "crm:opp_k07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k07"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k07"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bwi",
    "crm:acct_hal",
    "crm:acct_kac",
    "crm:acct_khg",
    "crm:acct_khu",
    "crm:acct_kps",
    "crm:acct_krs",
    "crm:opp_k01",
    "crm:opp_k02",
    "crm:opp_k03",
    "crm:opp_k04",
    "crm:opp_k05",
    "crm:opp_k06",
    "crm:opp_k07",
    "crm:opp_k08",
    "slack:msg_k1",
    "slack:msg_k2",
    "slack:msg_k3",
    "slack:msg_k4",
    "finance:ent_k1",
    "finance:ent_k2",
    "finance:ent_k3",
    "finance:ent_k4",
    "finance:ent_k5",
    "finance:ent_k6",
    "finance:ent_k7",
    "finance:own_k1",
    "finance:po_k02",
    "finance:po_k03",
    "finance:po_k04",
    "finance:po_k07",
    "finance:rsl_k1"
  ],
  "reasoning": "Group billing includes Procurement's purchase for the independent Brightwater franchisee. Halcyon is outside, so its resale is excluded from contracting-party scope. k08 is closed lost.",
  "ambiguity_notes": [
    "Potential role-evidence gap: k01 supplies only account crm:acct_khu and its product title, without an explicit contracting-party/bill_to or deployment field. I include it as a direct Kestrel Hotels UK sale, but this interpretation is an assumption rather than a separately evidenced role pair.",
    "Record consistency: crm:opp_k06 says 'Signed and paid by Brightwater directly.' but its fields say status open and stage Discovery. Brightwater is outside the group so this does not alter any chosen set; it is a realism/status inconsistency worth reviewing.",
    "Brightwater's negative ownership fact is explicit in finance:own_k1 and slack:msg_k1, so branding alone does not create group membership."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_kestrel_001_t02

```json
{
  "task_id": "heldout_kestrel_001_t02",
  "included_record_ids": [
    "crm:opp_k01",
    "crm:opp_k02",
    "crm:opp_k04",
    "crm:opp_k07"
  ],
  "total_usd_cents": 21500000,
  "calculation": "7000000 + 5500000 + 6000000 + 3000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "owns",
      "target": "finance:ent_k7",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1",
        "slack:msg_k4"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "end_customer_of",
      "target": "crm:opp_k01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_k01"
      ],
      "qualification": "Direct-sale role interpretation inferred from the named CRM account; no explicit bill_to/deploy_at source for k01."
    },
    {
      "source": "finance:ent_k2",
      "type": "contracting_party_of",
      "target": "crm:opp_k01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_k01"
      ],
      "qualification": "Direct-sale role interpretation inferred from the named CRM account; no explicit bill_to/deploy_at source for k01."
    },
    {
      "source": "finance:ent_k2",
      "type": "end_customer_of",
      "target": "crm:opp_k02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k02"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k02"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "end_customer_of",
      "target": "crm:opp_k04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k04"
      ]
    },
    {
      "source": "finance:ent_k5",
      "type": "contracting_party_of",
      "target": "crm:opp_k04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k04"
      ]
    },
    {
      "source": "finance:ent_k7",
      "type": "end_customer_of",
      "target": "crm:opp_k07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k07"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k07"
      ]
    },
    {
      "source": "finance:ent_k5",
      "type": "reseller_for",
      "target": "finance:ent_k2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_k1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bwi",
    "crm:acct_hal",
    "crm:acct_kac",
    "crm:acct_khg",
    "crm:acct_khu",
    "crm:acct_kps",
    "crm:acct_krs",
    "crm:opp_k01",
    "crm:opp_k02",
    "crm:opp_k03",
    "crm:opp_k04",
    "crm:opp_k05",
    "crm:opp_k06",
    "crm:opp_k07",
    "crm:opp_k08",
    "slack:msg_k1",
    "slack:msg_k2",
    "slack:msg_k3",
    "slack:msg_k4",
    "finance:ent_k1",
    "finance:ent_k2",
    "finance:ent_k3",
    "finance:ent_k4",
    "finance:ent_k5",
    "finance:ent_k6",
    "finance:ent_k7",
    "finance:own_k1",
    "finance:po_k02",
    "finance:po_k03",
    "finance:po_k04",
    "finance:po_k07",
    "finance:rsl_k1"
  ],
  "reasoning": "UK hotel and owned Spanish resort deployments count, including Halcyon's resale. Exclude Procurement's Brightwater deployment because the franchisee is not owned, its own direct purchase, unrelated Air Charter and lost k08.",
  "ambiguity_notes": [
    "Potential role-evidence gap: k01 supplies only account crm:acct_khu and its product title, without an explicit contracting-party/bill_to or deployment field. I include it as a direct Kestrel Hotels UK sale, but this interpretation is an assumption rather than a separately evidenced role pair.",
    "Record consistency: crm:opp_k06 says 'Signed and paid by Brightwater directly.' but its fields say status open and stage Discovery. Brightwater is outside the group so this does not alter any chosen set; it is a realism/status inconsistency worth reviewing.",
    "Brightwater's negative ownership fact is explicit in finance:own_k1 and slack:msg_k1, so branding alone does not create group membership."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_kestrel_001_t03

```json
{
  "task_id": "heldout_kestrel_001_t03",
  "included_record_ids": [
    "crm:opp_k03"
  ],
  "total_usd_cents": 4000000,
  "calculation": "4000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k1",
      "type": "owns",
      "target": "finance:ent_k3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1"
      ]
    },
    {
      "source": "finance:ent_k2",
      "type": "owns",
      "target": "finance:ent_k7",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_k1",
        "slack:msg_k4"
      ]
    },
    {
      "source": "finance:ent_k4",
      "type": "end_customer_of",
      "target": "crm:opp_k03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k03"
      ]
    },
    {
      "source": "finance:ent_k3",
      "type": "contracting_party_of",
      "target": "crm:opp_k03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:po_k03"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_bwi",
    "crm:acct_hal",
    "crm:acct_kac",
    "crm:acct_khg",
    "crm:acct_khu",
    "crm:acct_kps",
    "crm:acct_krs",
    "crm:opp_k01",
    "crm:opp_k02",
    "crm:opp_k03",
    "crm:opp_k04",
    "crm:opp_k05",
    "crm:opp_k06",
    "crm:opp_k07",
    "crm:opp_k08",
    "slack:msg_k1",
    "slack:msg_k2",
    "slack:msg_k3",
    "slack:msg_k4",
    "finance:ent_k1",
    "finance:ent_k2",
    "finance:ent_k3",
    "finance:ent_k4",
    "finance:ent_k5",
    "finance:ent_k6",
    "finance:ent_k7",
    "finance:own_k1",
    "finance:po_k02",
    "finance:po_k03",
    "finance:po_k04",
    "finance:po_k07",
    "finance:rsl_k1"
  ],
  "reasoning": "k03 is billed to group Procurement but deployed at independent Brightwater. Other group-billed open records deploy inside the group; k08 is lost.",
  "ambiguity_notes": [
    "Potential role-evidence gap: k01 supplies only account crm:acct_khu and its product title, without an explicit contracting-party/bill_to or deployment field. I include it as a direct Kestrel Hotels UK sale, but this interpretation is an assumption rather than a separately evidenced role pair.",
    "Record consistency: crm:opp_k06 says 'Signed and paid by Brightwater directly.' but its fields say status open and stage Discovery. Brightwater is outside the group so this does not alter any chosen set; it is a realism/status inconsistency worth reviewing.",
    "Brightwater's negative ownership fact is explicit in finance:own_k1 and slack:msg_k1, so branding alone does not create group membership."
  ],
  "realism_rating_1_to_5": 3
}
```

## heldout_ridgeway_001 — Ridgeway — current/signature ownership and acquired documents

### heldout_ridgeway_001_t01

```json
{
  "task_id": "heldout_ridgeway_001_t01",
  "included_record_ids": [
    "finance:fd_rw_v1",
    "finance:fd_ff_a1",
    "finance:fd_ff_a2",
    "finance:fd_fcc_v2"
  ],
  "total_usd_cents": 29500000,
  "calculation": "8000000 + 2500000 + 14000000 + 5000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r2",
      "dates": "Explicit finance snapshot at 2026-01-01; CRM account with parent dated 2025-06-01 supports, but does not expressly date, earlier ownership.",
      "supporting_record_ids": [
        "finance:own_r1",
        "crm:acct_rwh"
      ]
    },
    {
      "source": "finance:le_r3",
      "type": "owns",
      "target": "finance:le_r4",
      "dates": "Ownership stated by 2025-10-21; used through the reporting date.",
      "supporting_record_ids": [
        "finance:own_r2"
      ]
    },
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r3",
      "dates": "From and including 2026-05-01, including the acquired company's subsidiaries.",
      "supporting_record_ids": [
        "finance:txn_r1",
        "slack:msg_r1"
      ]
    },
    {
      "source": "finance:fd_ff_a2",
      "type": "supersedes",
      "target": "finance:fd_ff_v1",
      "dates": "From and including 2026-06-01; Amendment 1 is unaffected.",
      "supporting_record_ids": [
        "finance:fd_ff_a2",
        "slack:msg_r2"
      ]
    },
    {
      "source": "finance:fd_rw_v1",
      "type": "covered_by",
      "target": "finance:agr_rw",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_rw_v1"
      ]
    },
    {
      "source": "finance:fd_ff_a1",
      "type": "covered_by",
      "target": "finance:agr_ff",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_ff_a1"
      ]
    },
    {
      "source": "finance:fd_ff_a2",
      "type": "covered_by",
      "target": "finance:agr_ff",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_ff_a2"
      ]
    },
    {
      "source": "finance:fd_fcc_v2",
      "type": "covered_by",
      "target": "finance:agr_fcc",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_fcc_v2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_fcb",
    "crm:acct_fcc",
    "crm:acct_ffi",
    "crm:acct_rwh",
    "crm:acct_rwl",
    "slack:msg_r1",
    "slack:msg_r2",
    "slack:msg_r3",
    "slack:msg_r4",
    "finance:agr_fb",
    "finance:agr_fcc",
    "finance:agr_ff",
    "finance:agr_rw",
    "finance:fd_fb_v1",
    "finance:fd_fcc_v1",
    "finance:fd_fcc_v2",
    "finance:fd_ff_a1",
    "finance:fd_ff_a2",
    "finance:fd_ff_v1",
    "finance:fd_rw_a1",
    "finance:fd_rw_v1",
    "finance:le_r1",
    "finance:le_r2",
    "finance:le_r3",
    "finance:le_r4",
    "finance:le_r5",
    "finance:own_r1",
    "finance:own_r2",
    "finance:txn_r1"
  ],
  "reasoning": "All four are signed and active at October 1 under current group ownership. The replaced Fennel base, expired Cold Chain v1, unrelated Brokerage and draft Warehousing add-on are excluded.",
  "ambiguity_notes": [
    "The public objective uses each document's signed_date, despite the generic metadata label date_basis at_creation on t02. I follow the explicit objective; the relationship between signed_date and the contract's canonical created_date is not visible during this blind solve."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_ridgeway_001_t02

```json
{
  "task_id": "heldout_ridgeway_001_t02",
  "included_record_ids": [
    "finance:fd_rw_v1",
    "finance:fd_ff_a2",
    "finance:fd_fcc_v2"
  ],
  "total_usd_cents": 27000000,
  "calculation": "8000000 + 14000000 + 5000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r2",
      "dates": "Explicit finance snapshot at 2026-01-01; CRM account with parent dated 2025-06-01 supports, but does not expressly date, earlier ownership.",
      "supporting_record_ids": [
        "finance:own_r1",
        "crm:acct_rwh"
      ]
    },
    {
      "source": "finance:le_r3",
      "type": "owns",
      "target": "finance:le_r4",
      "dates": "Ownership stated by 2025-10-21; used through the reporting date.",
      "supporting_record_ids": [
        "finance:own_r2"
      ]
    },
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r3",
      "dates": "From and including 2026-05-01, including the acquired company's subsidiaries.",
      "supporting_record_ids": [
        "finance:txn_r1",
        "slack:msg_r1"
      ]
    },
    {
      "source": "finance:fd_ff_a2",
      "type": "supersedes",
      "target": "finance:fd_ff_v1",
      "dates": "From and including 2026-06-01; Amendment 1 is unaffected.",
      "supporting_record_ids": [
        "finance:fd_ff_a2",
        "slack:msg_r2"
      ]
    },
    {
      "source": "finance:fd_rw_v1",
      "type": "covered_by",
      "target": "finance:agr_rw",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_rw_v1"
      ]
    },
    {
      "source": "finance:fd_ff_a2",
      "type": "covered_by",
      "target": "finance:agr_ff",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_ff_a2"
      ]
    },
    {
      "source": "finance:fd_fcc_v2",
      "type": "covered_by",
      "target": "finance:agr_fcc",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_fcc_v2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_fcb",
    "crm:acct_fcc",
    "crm:acct_ffi",
    "crm:acct_rwh",
    "crm:acct_rwl",
    "slack:msg_r1",
    "slack:msg_r2",
    "slack:msg_r3",
    "slack:msg_r4",
    "finance:agr_fb",
    "finance:agr_fcc",
    "finance:agr_ff",
    "finance:agr_rw",
    "finance:fd_fb_v1",
    "finance:fd_fcc_v1",
    "finance:fd_fcc_v2",
    "finance:fd_ff_a1",
    "finance:fd_ff_a2",
    "finance:fd_ff_v1",
    "finance:fd_rw_a1",
    "finance:fd_rw_v1",
    "finance:le_r1",
    "finance:le_r2",
    "finance:le_r3",
    "finance:le_r4",
    "finance:le_r5",
    "finance:own_r1",
    "finance:own_r2",
    "finance:txn_r1"
  ],
  "reasoning": "Fennel Amendment 2 was signed May 20, after acquisition; Cold Chain v2 was signed exactly on May 1 and is in scope inclusively through the ownership chain. Amendment 1 was signed April 10 and is excluded. Include Warehousing's December 1, 2025 order under the stable-parent interpretation noted below.",
  "ambiguity_notes": [
    "The public objective uses each document's signed_date, despite the generic metadata label date_basis at_creation on t02. I follow the explicit objective; the relationship between signed_date and the contract's canonical created_date is not visible during this blind solve.",
    "Potential historical ownership gap for fd_rw_v1: finance:own_r1 is only a 2026-01-01 snapshot, later than signed_date 2025-12-01. I infer earlier ownership from the CRM account's parent field dated 2025-06-01, but no explicit ownership-effective date is supplied. If the timestamp only means account creation and the parent is a current field, pre-signature ownership is not uniquely established."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_ridgeway_001_t03

```json
{
  "task_id": "heldout_ridgeway_001_t03",
  "included_record_ids": [
    "finance:fd_ff_a1"
  ],
  "total_usd_cents": 2500000,
  "calculation": "2500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r2",
      "dates": "Explicit finance snapshot at 2026-01-01; CRM account with parent dated 2025-06-01 supports, but does not expressly date, earlier ownership.",
      "supporting_record_ids": [
        "finance:own_r1",
        "crm:acct_rwh"
      ]
    },
    {
      "source": "finance:le_r3",
      "type": "owns",
      "target": "finance:le_r4",
      "dates": "Ownership stated by 2025-10-21; used through the reporting date.",
      "supporting_record_ids": [
        "finance:own_r2"
      ]
    },
    {
      "source": "finance:le_r1",
      "type": "owns",
      "target": "finance:le_r3",
      "dates": "From and including 2026-05-01, including the acquired company's subsidiaries.",
      "supporting_record_ids": [
        "finance:txn_r1",
        "slack:msg_r1"
      ]
    },
    {
      "source": "finance:fd_ff_a2",
      "type": "supersedes",
      "target": "finance:fd_ff_v1",
      "dates": "From and including 2026-06-01; Amendment 1 is unaffected.",
      "supporting_record_ids": [
        "finance:fd_ff_a2",
        "slack:msg_r2"
      ]
    },
    {
      "source": "finance:fd_ff_a1",
      "type": "covered_by",
      "target": "finance:agr_ff",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:fd_ff_a1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_fcb",
    "crm:acct_fcc",
    "crm:acct_ffi",
    "crm:acct_rwh",
    "crm:acct_rwl",
    "slack:msg_r1",
    "slack:msg_r2",
    "slack:msg_r3",
    "slack:msg_r4",
    "finance:agr_fb",
    "finance:agr_fcc",
    "finance:agr_ff",
    "finance:agr_rw",
    "finance:fd_fb_v1",
    "finance:fd_fcc_v1",
    "finance:fd_fcc_v2",
    "finance:fd_ff_a1",
    "finance:fd_ff_a2",
    "finance:fd_ff_v1",
    "finance:fd_rw_a1",
    "finance:fd_rw_v1",
    "finance:le_r1",
    "finance:le_r2",
    "finance:le_r3",
    "finance:le_r4",
    "finance:le_r5",
    "finance:own_r1",
    "finance:own_r2",
    "finance:txn_r1"
  ],
  "reasoning": "Only the still-active incremental Amendment 1 was signed before Ridgeway acquired its customer. The original pre-acquisition order is superseded and no longer active, while its replacement was signed after acquisition.",
  "ambiguity_notes": [
    "The public objective uses each document's signed_date, despite the generic metadata label date_basis at_creation on t02. I follow the explicit objective; the relationship between signed_date and the contract's canonical created_date is not visible during this blind solve."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_lumen_001 — Lumen — exact effective-date boundaries

### heldout_lumen_001_t01

```json
{
  "task_id": "heldout_lumen_001_t01",
  "included_record_ids": [
    "finance:am_l1_1",
    "finance:am_l1_2",
    "finance:of_l2_v2"
  ],
  "total_usd_cents": 51500000,
  "calculation": "4000000 + 34000000 + 13500000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_lrc",
      "type": "owns",
      "target": "finance:cust_lol",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_lrc",
        "slack:msg_l3"
      ]
    },
    {
      "source": "finance:am_l1_2",
      "type": "supersedes",
      "target": "finance:of_l1_v1",
      "dates": "From and including 2026-10-01; does not replace Amendment 1.",
      "supporting_record_ids": [
        "finance:am_l1_2",
        "slack:msg_l1"
      ]
    },
    {
      "source": "finance:am_l1_1",
      "type": "covered_by",
      "target": "finance:agr_l1",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:am_l1_1"
      ]
    },
    {
      "source": "finance:am_l1_2",
      "type": "covered_by",
      "target": "finance:agr_l1",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:am_l1_2"
      ]
    },
    {
      "source": "finance:of_l2_v2",
      "type": "covered_by",
      "target": "finance:agr_l2",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:of_l2_v2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_lol",
    "crm:acct_lrc",
    "crm:acct_lrg",
    "crm:opp_l101",
    "crm:opp_l102",
    "crm:opp_l103",
    "slack:msg_l1",
    "slack:msg_l2",
    "slack:msg_l3",
    "slack:msg_l4",
    "finance:agr_l1",
    "finance:agr_l2",
    "finance:agr_lr7",
    "finance:am_l1_1",
    "finance:am_l1_2",
    "finance:am_l1_3",
    "finance:cust_lol",
    "finance:cust_lrc",
    "finance:cust_lrg",
    "finance:of_l1_v1",
    "finance:of_l2_v1",
    "finance:of_l2_v2",
    "finance:of_lr7_v1",
    "finance:own_lrc"
  ],
  "reasoning": "At October 1 the new stores replacement and unchanged incremental add-on count. The old stores base is replaced that day; Online v1 expires exclusively that day and Online v2 starts inclusively. Exclude draft Amendment 3, all renewal opportunities and unrelated Lumina.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Boundary inclusivity/exclusivity and the replacement target are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_lumen_001_t02

```json
{
  "task_id": "heldout_lumen_001_t02",
  "included_record_ids": [
    "crm:opp_l101"
  ],
  "total_usd_cents": 36000000,
  "calculation": "36000000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_lrc",
      "type": "owns",
      "target": "finance:cust_lol",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_lrc",
        "slack:msg_l3"
      ]
    },
    {
      "source": "finance:am_l1_2",
      "type": "supersedes",
      "target": "finance:of_l1_v1",
      "dates": "From and including 2026-10-01; does not replace Amendment 1.",
      "supporting_record_ids": [
        "finance:am_l1_2",
        "slack:msg_l1"
      ]
    },
    {
      "source": "crm:opp_l101",
      "type": "covered_by",
      "target": "finance:agr_l1",
      "dates": "Open renewal at 2026-10-01; future term start is not an exclusion for pipeline.",
      "supporting_record_ids": [
        "crm:opp_l101"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_lol",
    "crm:acct_lrc",
    "crm:acct_lrg",
    "crm:opp_l101",
    "crm:opp_l102",
    "crm:opp_l103",
    "slack:msg_l1",
    "slack:msg_l2",
    "slack:msg_l3",
    "slack:msg_l4",
    "finance:agr_l1",
    "finance:agr_l2",
    "finance:agr_lr7",
    "finance:am_l1_1",
    "finance:am_l1_2",
    "finance:am_l1_3",
    "finance:cust_lol",
    "finance:cust_lrc",
    "finance:cust_lrg",
    "finance:of_l1_v1",
    "finance:of_l2_v1",
    "finance:of_l2_v2",
    "finance:of_lr7_v1",
    "finance:own_lrc"
  ],
  "reasoning": "Only l101 is an open group renewal. l102 is closed won, so its signed order form contributes to committed ACV but the renewal opportunity does not remain open pipeline. l103 belongs to unrelated Lumina.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Boundary inclusivity/exclusivity and the replacement target are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_lumen_001_t03

```json
{
  "task_id": "heldout_lumen_001_t03",
  "included_record_ids": [
    "finance:of_l2_v2"
  ],
  "total_usd_cents": 13500000,
  "calculation": "13500000",
  "relationships_relied_on": [
    {
      "source": "finance:cust_lrc",
      "type": "owns",
      "target": "finance:cust_lol",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_lrc",
        "slack:msg_l3"
      ]
    },
    {
      "source": "finance:am_l1_2",
      "type": "supersedes",
      "target": "finance:of_l1_v1",
      "dates": "From and including 2026-10-01; does not replace Amendment 1.",
      "supporting_record_ids": [
        "finance:am_l1_2",
        "slack:msg_l1"
      ]
    },
    {
      "source": "finance:of_l2_v2",
      "type": "covered_by",
      "target": "finance:agr_l2",
      "dates": "Agreement reference in the source; document activity evaluated separately at 2026-10-01.",
      "supporting_record_ids": [
        "finance:of_l2_v2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_lol",
    "crm:acct_lrc",
    "crm:acct_lrg",
    "crm:opp_l101",
    "crm:opp_l102",
    "crm:opp_l103",
    "slack:msg_l1",
    "slack:msg_l2",
    "slack:msg_l3",
    "slack:msg_l4",
    "finance:agr_l1",
    "finance:agr_l2",
    "finance:agr_lr7",
    "finance:am_l1_1",
    "finance:am_l1_2",
    "finance:am_l1_3",
    "finance:cust_lol",
    "finance:cust_lrc",
    "finance:cust_lrg",
    "finance:of_l1_v1",
    "finance:of_l2_v1",
    "finance:of_l2_v2",
    "finance:of_lr7_v1",
    "finance:own_lrc"
  ],
  "reasoning": "Only the newly effective Online order form is active under MSA-L2 Online on October 1. The predecessor's effective_to is exclusive; stores documents have a different agreement.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Boundary inclusivity/exclusivity and the replacement target are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_tidewater_001 — Tidewater — authorised reseller versus EPC procurement

### heldout_tidewater_001_t01

```json
{
  "task_id": "heldout_tidewater_001_t01",
  "included_record_ids": [
    "crm:opp_t01",
    "crm:opp_t02",
    "crm:opp_t03",
    "crm:opp_t04",
    "crm:opp_t07"
  ],
  "total_usd_cents": 27500000,
  "calculation": "9000000 + 6500000 + 5000000 + 3000000 + 4000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "owns",
      "target": "finance:ent_t6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t4",
      "type": "reseller_for",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_t1",
        "slack:msg_t2"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "end_customer_of",
      "target": "crm:opp_t01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t01"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "contracting_party_of",
      "target": "crm:opp_t01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t01"
      ]
    },
    {
      "source": "finance:ent_t3",
      "type": "end_customer_of",
      "target": "crm:opp_t02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t02"
      ]
    },
    {
      "source": "finance:ent_t4",
      "type": "contracting_party_of",
      "target": "crm:opp_t02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t02"
      ]
    },
    {
      "source": "finance:ent_t6",
      "type": "end_customer_of",
      "target": "crm:opp_t03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t03"
      ]
    },
    {
      "source": "finance:ent_t5",
      "type": "contracting_party_of",
      "target": "crm:opp_t03",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t03"
      ]
    },
    {
      "source": "finance:ent_t6",
      "type": "end_customer_of",
      "target": "crm:opp_t04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t04"
      ]
    },
    {
      "source": "finance:ent_t6",
      "type": "contracting_party_of",
      "target": "crm:opp_t04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t04"
      ]
    },
    {
      "source": "finance:ent_t3",
      "type": "end_customer_of",
      "target": "crm:opp_t07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t07"
      ]
    },
    {
      "source": "finance:ent_t1",
      "type": "contracting_party_of",
      "target": "crm:opp_t07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t07"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_cal",
    "crm:acct_mar",
    "crm:acct_tan",
    "crm:acct_tec",
    "crm:acct_tof",
    "crm:acct_trn",
    "crm:acct_tso",
    "crm:opp_t01",
    "crm:opp_t02",
    "crm:opp_t03",
    "crm:opp_t04",
    "crm:opp_t05",
    "crm:opp_t06",
    "crm:opp_t07",
    "crm:opp_t08",
    "slack:msg_t1",
    "slack:msg_t2",
    "slack:msg_t3",
    "slack:msg_t4",
    "finance:bk_t01",
    "finance:bk_t02",
    "finance:bk_t03",
    "finance:bk_t04",
    "finance:bk_t06",
    "finance:bk_t07",
    "finance:ent_t1",
    "finance:ent_t2",
    "finance:ent_t3",
    "finance:ent_t4",
    "finance:ent_t5",
    "finance:ent_t6",
    "finance:ent_t7",
    "finance:own_t1",
    "finance:rsl_t1"
  ],
  "reasoning": "All five deploy to owned entities, including Solar Ops through the Renewables chain. Marlow's EPC procurement counts for total end-customer scope even though it is neither direct nor authorised indirect. Exclude unrelated Analytics, Calder's own purchase and lost t08.",
  "ambiguity_notes": [
    "Record consistency: crm:opp_t07 says 'Contract signed centrally by group procurement' but fields say status open/stage Proposal, while the next-day Slack says procurement 'is signing'. I use the explicit open status for the chosen set, but actual signature versus an open opportunity is not reconciled in the record text. No alternate ownership/channel interpretation is needed."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_tidewater_001_t02

```json
{
  "task_id": "heldout_tidewater_001_t02",
  "included_record_ids": [
    "crm:opp_t01",
    "crm:opp_t04",
    "crm:opp_t07"
  ],
  "total_usd_cents": 16000000,
  "calculation": "9000000 + 3000000 + 4000000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "owns",
      "target": "finance:ent_t6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t4",
      "type": "reseller_for",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_t1",
        "slack:msg_t2"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "end_customer_of",
      "target": "crm:opp_t01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t01"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "contracting_party_of",
      "target": "crm:opp_t01",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t01"
      ]
    },
    {
      "source": "finance:ent_t6",
      "type": "end_customer_of",
      "target": "crm:opp_t04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t04"
      ]
    },
    {
      "source": "finance:ent_t6",
      "type": "contracting_party_of",
      "target": "crm:opp_t04",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t04"
      ]
    },
    {
      "source": "finance:ent_t3",
      "type": "end_customer_of",
      "target": "crm:opp_t07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t07"
      ]
    },
    {
      "source": "finance:ent_t1",
      "type": "contracting_party_of",
      "target": "crm:opp_t07",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t07"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_cal",
    "crm:acct_mar",
    "crm:acct_tan",
    "crm:acct_tec",
    "crm:acct_tof",
    "crm:acct_trn",
    "crm:acct_tso",
    "crm:opp_t01",
    "crm:opp_t02",
    "crm:opp_t03",
    "crm:opp_t04",
    "crm:opp_t05",
    "crm:opp_t06",
    "crm:opp_t07",
    "crm:opp_t08",
    "slack:msg_t1",
    "slack:msg_t2",
    "slack:msg_t3",
    "slack:msg_t4",
    "finance:bk_t01",
    "finance:bk_t02",
    "finance:bk_t03",
    "finance:bk_t04",
    "finance:bk_t06",
    "finance:bk_t07",
    "finance:ent_t1",
    "finance:ent_t2",
    "finance:ent_t3",
    "finance:ent_t4",
    "finance:ent_t5",
    "finance:ent_t6",
    "finance:ent_t7",
    "finance:own_t1",
    "finance:rsl_t1"
  ],
  "reasoning": "Self-billed Renewables and Solar Ops plus parent-billed Offshore are direct. Calder and Marlow are outside contractors and do not qualify.",
  "ambiguity_notes": [
    "Record consistency: crm:opp_t07 says 'Contract signed centrally by group procurement' but fields say status open/stage Proposal, while the next-day Slack says procurement 'is signing'. I use the explicit open status for the chosen set, but actual signature versus an open opportunity is not reconciled in the record text. No alternate ownership/channel interpretation is needed."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_tidewater_001_t03

```json
{
  "task_id": "heldout_tidewater_001_t03",
  "included_record_ids": [
    "crm:opp_t02"
  ],
  "total_usd_cents": 6500000,
  "calculation": "6500000",
  "relationships_relied_on": [
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t2",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t1",
      "type": "owns",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t2",
      "type": "owns",
      "target": "finance:ent_t6",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_t1"
      ]
    },
    {
      "source": "finance:ent_t4",
      "type": "reseller_for",
      "target": "finance:ent_t3",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_t1",
        "slack:msg_t2"
      ]
    },
    {
      "source": "finance:ent_t3",
      "type": "end_customer_of",
      "target": "crm:opp_t02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t02"
      ]
    },
    {
      "source": "finance:ent_t4",
      "type": "contracting_party_of",
      "target": "crm:opp_t02",
      "dates": "Applies at 2026-10-01; effective start/end not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_t02"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_cal",
    "crm:acct_mar",
    "crm:acct_tan",
    "crm:acct_tec",
    "crm:acct_tof",
    "crm:acct_trn",
    "crm:acct_tso",
    "crm:opp_t01",
    "crm:opp_t02",
    "crm:opp_t03",
    "crm:opp_t04",
    "crm:opp_t05",
    "crm:opp_t06",
    "crm:opp_t07",
    "crm:opp_t08",
    "slack:msg_t1",
    "slack:msg_t2",
    "slack:msg_t3",
    "slack:msg_t4",
    "finance:bk_t01",
    "finance:bk_t02",
    "finance:bk_t03",
    "finance:bk_t04",
    "finance:bk_t06",
    "finance:bk_t07",
    "finance:ent_t1",
    "finance:ent_t2",
    "finance:ent_t3",
    "finance:ent_t4",
    "finance:ent_t5",
    "finance:ent_t6",
    "finance:ent_t7",
    "finance:own_t1",
    "finance:rsl_t1"
  ],
  "reasoning": "Calder is expressly authorised to resell to Offshore. Marlow's Solar Ops purchase is excluded because slack:msg_t1 explicitly says Marlow is not a reseller; t08 is a lost resale.",
  "ambiguity_notes": [
    "Record consistency: crm:opp_t07 says 'Contract signed centrally by group procurement' but fields say status open/stage Proposal, while the next-day Slack says procurement 'is signing'. I use the explicit open status for the chosen set, but actual signature versus an open opportunity is not reconciled in the record text. No alternate ownership/channel interpretation is needed."
  ],
  "realism_rating_1_to_5": 3
}
```

## Packet hashes at the blind baseline

SHA-256, computed before opening keys:

```text
2f8db700c3ea636be97027cc6b7e023c8e4829e48ef1334a1ed358d4f68f08f7  review/packets/heldout_cobalt_001.md
233e70f51b4c1f76af3f0f32dee2fb9a15c94dcc2c41a1e4612c4b207ed894ba  review/packets/heldout_kestrel_001.md
cf8e2e6d73dbbe1e81e1017869c4c9cf614c97ba6938d17d7e427f806e099e04  review/packets/heldout_lumen_001.md
0384328a8af4d330759f30dd605f93ac6563af026977409fa0ecd4880f257936  review/packets/heldout_ridgeway_001.md
1004d7f64c819655c8ef38c105eaeb78444654764e2804a937711c14e26e663f  review/packets/heldout_tidewater_001.md
7adf3dba1eadee4b27956fa91aaae818cccb2b3e106efbc8b055d584e42a69dc  review/packets/pilot_helix_001.md
c91b75af16f438ed9d93eaf720cf01505be9e4bdfcca0c2b290b598bb9a3f88f  review/packets/pilot_orion_001.md
ff84eb2cad6b2b510935577ea0c921038563381cc718b38b72083bd4d73c0f88  review/packets/pilot_quanta_001.md
```

No comparison with private answers has occurred in this artifact. Any later disagreement, corrected interpretation or key defect belongs in codex_review.md; this file's original answers must remain unchanged.
