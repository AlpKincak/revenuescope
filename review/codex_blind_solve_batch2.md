# REVIEW-01 — Codex blind solve, batch 2

Owner: Alp. Agent/reviewer: Codex. Branch: `alp/review-01`. Packet baseline after the user-requested local merge: `cac9cfedf4a68b0ec7e2ea85b6308d612baa7a87`. Merged source branch head: `alp/data-03b` at `a34f7392496eaec36f53dd2b00a5c2e5106b2346`.

## Blind boundary

The first 24 answers were already committed in `b8eaf358836fdbaf531cae815780c74a59014e40` and their private comparisons had begun before the user added this batch. This file covers only Marlin, Granite and Harbor (nine tasks). During this batch's Phase 1, I opened only those three packet files for facts. I did not open any private/ directory, authoring/, revenuescope/solver/, results/, docs/DATASET.md or oracle facts. The authorised Git merge brought upstream files into the worktree; its file-name/stat listing was not used to obtain answers.

The selections below are fixed before opening the new worlds' private keys. All arithmetic uses manually selected packet values. This is an independent coding-agent solve, not an external revenue practitioner's review or a harness model run.

## Evidence convention

As in batch 1, evidence_ids enumerates every source record in the packet, all consulted. It is an exhaustive review ledger, not a minimum sufficient set or proof of active-search discoverability. Each relationship has narrower supporting source IDs. Unstated legal effective dates remain explicitly unstated.

## Chosen sets and totals

| Task | Chosen observable record IDs | total_usd_cents |
| --- | --- | ---: |
| heldout_marlin_001_t01 | `finance:doc_mh1_v1`, `finance:doc_mh1_a1`, `finance:doc_pv22_a1` | 35500000 |
| heldout_marlin_001_t02 | `finance:doc_mh1_v1`, `finance:doc_mh1_a1` | 25000000 |
| heldout_marlin_001_t03 | `finance:doc_pv22_a1` | 10500000 |
| heldout_granite_001_t01 | `crm:opp_g01`, `crm:opp_g02`, `crm:opp_g03` | 17500000 |
| heldout_granite_001_t02 | `crm:opp_g01`, `crm:opp_g03`, `crm:opp_g05` | 13500000 |
| heldout_granite_001_t03 | `crm:opp_g02`, `crm:opp_g05` | 11000000 |
| heldout_harbor_001_t01 | `crm:opp_h01`, `crm:opp_h02`, `crm:opp_h04`, `crm:opp_h08` | 20500000 |
| heldout_harbor_001_t02 | `crm:opp_h01`, `crm:opp_h04`, `crm:opp_h08` | 16000000 |
| heldout_harbor_001_t03 | `crm:opp_h02` | 4500000 |

## heldout_marlin_001 — Marlin — active direct and reseller contract paper

### heldout_marlin_001_t01

```json
{
  "task_id": "heldout_marlin_001_t01",
  "included_record_ids": [
    "finance:doc_mh1_v1",
    "finance:doc_mh1_a1",
    "finance:doc_pv22_a1"
  ],
  "total_usd_cents": 35500000,
  "calculation": "20000000 + 5000000 + 10500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_m1",
      "type": "owns",
      "target": "finance:le_m2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_m1"
      ]
    },
    {
      "source": "finance:doc_pv22_a1",
      "type": "supersedes",
      "target": "finance:doc_pv22_v1",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1",
        "slack:msg_m1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "end_customer_of",
      "target": "finance:doc_mh1_v1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "contracting_party_of",
      "target": "finance:doc_mh1_v1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:doc_mh1_v1",
      "type": "covered_by",
      "target": "finance:agr_mh1",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:le_m2",
      "type": "end_customer_of",
      "target": "finance:doc_mh1_a1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "contracting_party_of",
      "target": "finance:doc_mh1_a1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    },
    {
      "source": "finance:doc_mh1_a1",
      "type": "covered_by",
      "target": "finance:agr_mh1",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    },
    {
      "source": "finance:le_m2",
      "type": "end_customer_of",
      "target": "finance:doc_pv22_a1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    },
    {
      "source": "finance:le_m3",
      "type": "contracting_party_of",
      "target": "finance:doc_pv22_a1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    },
    {
      "source": "finance:doc_pv22_a1",
      "type": "covered_by",
      "target": "finance:agr_pv22",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_mcw",
    "crm:acct_mhn",
    "crm:acct_msd",
    "crm:acct_pvr",
    "slack:msg_m1",
    "slack:msg_m2",
    "slack:msg_m3",
    "finance:agr_md4",
    "finance:agr_mh1",
    "finance:agr_pv22",
    "finance:agr_pv30",
    "finance:doc_md4_v1",
    "finance:doc_mh1_a1",
    "finance:doc_mh1_v1",
    "finance:doc_pv22_a1",
    "finance:doc_pv22_a2",
    "finance:doc_pv22_v1",
    "finance:doc_pv30_v1",
    "finance:le_m1",
    "finance:le_m2",
    "finance:le_m3",
    "finance:le_m6",
    "finance:own_m1",
    "finance:rsl_m1"
  ],
  "reasoning": "The parent's signed base, signed Clinics West incremental rollout and active restated reseller order all serve the Marlin group. The old reseller order is replaced, the extra-seats amendment is cancelled, and both documents serving unrelated Marlinspike Dental are excluded.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Status, replacement target, inclusive effective date, end customer and bill_to are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_marlin_001_t02

```json
{
  "task_id": "heldout_marlin_001_t02",
  "included_record_ids": [
    "finance:doc_mh1_v1",
    "finance:doc_mh1_a1"
  ],
  "total_usd_cents": 25000000,
  "calculation": "20000000 + 5000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_m1",
      "type": "owns",
      "target": "finance:le_m2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_m1"
      ]
    },
    {
      "source": "finance:doc_pv22_a1",
      "type": "supersedes",
      "target": "finance:doc_pv22_v1",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1",
        "slack:msg_m1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "end_customer_of",
      "target": "finance:doc_mh1_v1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "contracting_party_of",
      "target": "finance:doc_mh1_v1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:doc_mh1_v1",
      "type": "covered_by",
      "target": "finance:agr_mh1",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_v1"
      ]
    },
    {
      "source": "finance:le_m2",
      "type": "end_customer_of",
      "target": "finance:doc_mh1_a1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    },
    {
      "source": "finance:le_m1",
      "type": "contracting_party_of",
      "target": "finance:doc_mh1_a1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    },
    {
      "source": "finance:doc_mh1_a1",
      "type": "covered_by",
      "target": "finance:agr_mh1",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_mh1_a1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_mcw",
    "crm:acct_mhn",
    "crm:acct_msd",
    "crm:acct_pvr",
    "slack:msg_m1",
    "slack:msg_m2",
    "slack:msg_m3",
    "finance:agr_md4",
    "finance:agr_mh1",
    "finance:agr_pv22",
    "finance:agr_pv30",
    "finance:doc_md4_v1",
    "finance:doc_mh1_a1",
    "finance:doc_mh1_v1",
    "finance:doc_pv22_a1",
    "finance:doc_pv22_a2",
    "finance:doc_pv22_v1",
    "finance:doc_pv30_v1",
    "finance:le_m1",
    "finance:le_m2",
    "finance:le_m3",
    "finance:le_m6",
    "finance:own_m1",
    "finance:rsl_m1"
  ],
  "reasoning": "Both active MH-1 documents serve the group and bill the owned parent. Pacific VAR is outside Marlin's explicitly complete subsidiary list, so its active order is not direct paper.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Status, replacement target, inclusive effective date, end customer and bill_to are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_marlin_001_t03

```json
{
  "task_id": "heldout_marlin_001_t03",
  "included_record_ids": [
    "finance:doc_pv22_a1"
  ],
  "total_usd_cents": 10500000,
  "calculation": "10500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_m1",
      "type": "owns",
      "target": "finance:le_m2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_m1"
      ]
    },
    {
      "source": "finance:doc_pv22_a1",
      "type": "supersedes",
      "target": "finance:doc_pv22_v1",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1",
        "slack:msg_m1"
      ]
    },
    {
      "source": "finance:le_m2",
      "type": "end_customer_of",
      "target": "finance:doc_pv22_a1",
      "dates": "Signed and active at 2026-10-01; interval is stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    },
    {
      "source": "finance:le_m3",
      "type": "contracting_party_of",
      "target": "finance:doc_pv22_a1",
      "dates": "Bill-to party stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    },
    {
      "source": "finance:doc_pv22_a1",
      "type": "covered_by",
      "target": "finance:agr_pv22",
      "dates": "Agreement stated on the document.",
      "supporting_record_ids": [
        "finance:doc_pv22_a1"
      ]
    },
    {
      "source": "finance:le_m3",
      "type": "reseller_for",
      "target": "finance:le_m2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_m1"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_mcw",
    "crm:acct_mhn",
    "crm:acct_msd",
    "crm:acct_pvr",
    "slack:msg_m1",
    "slack:msg_m2",
    "slack:msg_m3",
    "finance:agr_md4",
    "finance:agr_mh1",
    "finance:agr_pv22",
    "finance:agr_pv30",
    "finance:doc_md4_v1",
    "finance:doc_mh1_a1",
    "finance:doc_mh1_v1",
    "finance:doc_pv22_a1",
    "finance:doc_pv22_a2",
    "finance:doc_pv22_v1",
    "finance:doc_pv30_v1",
    "finance:le_m1",
    "finance:le_m2",
    "finance:le_m3",
    "finance:le_m6",
    "finance:own_m1",
    "finance:rsl_m1"
  ],
  "reasoning": "Only the active restated PV-22 order bills an outside authorised reseller for a group end customer. The original PV-22 base is superseded and the add-on is cancelled. Pacific also resells to Marlinspike, but that unrelated end customer does not become a group company.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. Status, replacement target, inclusive effective date, end customer and bill_to are explicit."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_granite_001 — Granite — transitive acquisition, divestiture and XOR reconciliation

### heldout_granite_001_t01

```json
{
  "task_id": "heldout_granite_001_t01",
  "included_record_ids": [
    "crm:opp_g01",
    "crm:opp_g02",
    "crm:opp_g03"
  ],
  "total_usd_cents": 17500000,
  "calculation": "6000000 + 7500000 + 4000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g2",
      "dates": "Owned at the 2026-01-01 register and on relevant later dates; original start unspecified.",
      "supporting_record_ids": [
        "finance:own_g1"
      ]
    },
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g3",
      "dates": "From and including 2026-03-15.",
      "supporting_record_ids": [
        "finance:txn_g1",
        "slack:msg_g1"
      ]
    },
    {
      "source": "finance:le_g3",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-08-01.",
      "supporting_record_ids": [
        "finance:own_g2",
        "finance:txn_g2"
      ]
    },
    {
      "source": "finance:le_g5",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:txn_g2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_gce",
    "crm:acct_gmc",
    "crm:acct_gsp",
    "crm:acct_qth",
    "crm:acct_qtl",
    "crm:opp_g01",
    "crm:opp_g02",
    "crm:opp_g03",
    "crm:opp_g04",
    "crm:opp_g05",
    "crm:opp_g06",
    "crm:opp_g07",
    "crm:opp_g08",
    "slack:msg_g1",
    "slack:msg_g2",
    "slack:msg_g3",
    "finance:le_g1",
    "finance:le_g2",
    "finance:le_g3",
    "finance:le_g4",
    "finance:le_g5",
    "finance:le_g6",
    "finance:own_g1",
    "finance:own_g2",
    "finance:txn_g1",
    "finance:txn_g2"
  ],
  "reasoning": "Current group scope includes Cement and QuarryTech Holdings, but excludes Labs after its August 1 sale. Include both Holdings opportunities regardless of when they were created. Exclude unrelated Granite State Paving and closed-won g08.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The reconciliation explicitly says exactly one basis, not all records involved in any transaction or owned at any intervening time. Opportunity account is the stated attribution identity."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_granite_001_t02

```json
{
  "task_id": "heldout_granite_001_t02",
  "included_record_ids": [
    "crm:opp_g01",
    "crm:opp_g03",
    "crm:opp_g05"
  ],
  "total_usd_cents": 13500000,
  "calculation": "6000000 + 4000000 + 3500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g2",
      "dates": "Owned at the 2026-01-01 register and on relevant later dates; original start unspecified.",
      "supporting_record_ids": [
        "finance:own_g1"
      ]
    },
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g3",
      "dates": "From and including 2026-03-15.",
      "supporting_record_ids": [
        "finance:txn_g1",
        "slack:msg_g1"
      ]
    },
    {
      "source": "finance:le_g3",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-08-01.",
      "supporting_record_ids": [
        "finance:own_g2",
        "finance:txn_g2"
      ]
    },
    {
      "source": "finance:le_g5",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:txn_g2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_gce",
    "crm:acct_gmc",
    "crm:acct_gsp",
    "crm:acct_qth",
    "crm:acct_qtl",
    "crm:opp_g01",
    "crm:opp_g02",
    "crm:opp_g03",
    "crm:opp_g04",
    "crm:opp_g05",
    "crm:opp_g06",
    "crm:opp_g07",
    "crm:opp_g08",
    "slack:msg_g1",
    "slack:msg_g2",
    "slack:msg_g3",
    "finance:le_g1",
    "finance:le_g2",
    "finance:le_g3",
    "finance:le_g4",
    "finance:le_g5",
    "finance:le_g6",
    "finance:own_g1",
    "finance:own_g2",
    "finance:txn_g1",
    "finance:txn_g2"
  ],
  "reasoning": "g03 is created exactly on the March 15 inclusive acquisition boundary. Labs g05 is created May 10 during the March-15-to-August-1 group-ownership interval. Holdings g02 and Labs g04 predate acquisition. Labs g06 is created on the August 1 sale date, when it is already outside Granite.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The reconciliation explicitly says exactly one basis, not all records involved in any transaction or owned at any intervening time. Opportunity account is the stated attribution identity."
  ],
  "realism_rating_1_to_5": 4
}
```

### heldout_granite_001_t03

```json
{
  "task_id": "heldout_granite_001_t03",
  "included_record_ids": [
    "crm:opp_g02",
    "crm:opp_g05"
  ],
  "total_usd_cents": 11000000,
  "calculation": "7500000 + 3500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g2",
      "dates": "Owned at the 2026-01-01 register and on relevant later dates; original start unspecified.",
      "supporting_record_ids": [
        "finance:own_g1"
      ]
    },
    {
      "source": "finance:le_g1",
      "type": "owns",
      "target": "finance:le_g3",
      "dates": "From and including 2026-03-15.",
      "supporting_record_ids": [
        "finance:txn_g1",
        "slack:msg_g1"
      ]
    },
    {
      "source": "finance:le_g3",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "Owned at 2026-01-01; ends exclusively at 2026-08-01.",
      "supporting_record_ids": [
        "finance:own_g2",
        "finance:txn_g2"
      ]
    },
    {
      "source": "finance:le_g5",
      "type": "owns",
      "target": "finance:le_g4",
      "dates": "From and including 2026-08-01.",
      "supporting_record_ids": [
        "finance:txn_g2"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_gce",
    "crm:acct_gmc",
    "crm:acct_gsp",
    "crm:acct_qth",
    "crm:acct_qtl",
    "crm:opp_g01",
    "crm:opp_g02",
    "crm:opp_g03",
    "crm:opp_g04",
    "crm:opp_g05",
    "crm:opp_g06",
    "crm:opp_g07",
    "crm:opp_g08",
    "slack:msg_g1",
    "slack:msg_g2",
    "slack:msg_g3",
    "finance:le_g1",
    "finance:le_g2",
    "finance:le_g3",
    "finance:le_g4",
    "finance:le_g5",
    "finance:le_g6",
    "finance:own_g1",
    "finance:own_g2",
    "finance:txn_g1",
    "finance:txn_g2"
  ],
  "reasoning": "Exactly-one-basis membership is the symmetric difference of t01 and t02: Holdings g02 is current-only; Labs g05 is creation-only. Labs g04 was outside at creation and outside at reporting, even though it passed through Granite ownership in between, so it is excluded. Boundary records g03 and g06 do not change membership between the two bases.",
  "ambiguity_notes": [
    "No outcome-changing ambiguity noticed. The reconciliation explicitly says exactly one basis, not all records involved in any transaction or owned at any intervening time. Opportunity account is the stated attribution identity."
  ],
  "realism_rating_1_to_5": 4
}
```

## heldout_harbor_001 — Harbor — owned distributor versus outside reseller

### heldout_harbor_001_t01

```json
{
  "task_id": "heldout_harbor_001_t01",
  "included_record_ids": [
    "crm:opp_h01",
    "crm:opp_h02",
    "crm:opp_h04",
    "crm:opp_h08"
  ],
  "total_usd_cents": 20500000,
  "calculation": "8000000 + 4500000 + 3000000 + 5000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h3",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1",
        "slack:msg_h1"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "owns",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h5",
      "type": "reseller_for",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h3"
      ]
    },
    {
      "source": "finance:le_h3",
      "type": "reseller_for",
      "target": "finance:le_h4",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h2"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "end_customer_of",
      "target": "crm:opp_h01",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h01"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h2",
      "type": "contracting_party_of",
      "target": "crm:opp_h01",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h01"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h6",
      "type": "end_customer_of",
      "target": "crm:opp_h02",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h02"
      ]
    },
    {
      "source": "finance:le_h5",
      "type": "contracting_party_of",
      "target": "crm:opp_h02",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h02"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "end_customer_of",
      "target": "crm:opp_h04",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h04"
      ]
    },
    {
      "source": "finance:le_h3",
      "type": "contracting_party_of",
      "target": "crm:opp_h04",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h04"
      ]
    },
    {
      "source": "finance:le_h1",
      "type": "end_customer_of",
      "target": "crm:opp_h08",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h08"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h1",
      "type": "contracting_party_of",
      "target": "crm:opp_h08",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h08"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    }
  ],
  "evidence_ids": [
    "crm:acct_hfg",
    "crm:acct_hfr",
    "crm:acct_hk",
    "crm:acct_htc",
    "crm:acct_hvc",
    "crm:acct_nwd",
    "crm:acct_ssg",
    "crm:opp_h01",
    "crm:opp_h02",
    "crm:opp_h03",
    "crm:opp_h04",
    "crm:opp_h05",
    "crm:opp_h06",
    "crm:opp_h07",
    "crm:opp_h08",
    "slack:msg_h1",
    "slack:msg_h2",
    "slack:msg_h3",
    "slack:msg_h4",
    "finance:bk_h02",
    "finance:bk_h03",
    "finance:bk_h04",
    "finance:bk_h05",
    "finance:le_h1",
    "finance:le_h2",
    "finance:le_h3",
    "finance:le_h4",
    "finance:le_h5",
    "finance:le_h6",
    "finance:le_h7",
    "finance:own_h1",
    "finance:rsl_h1"
  ],
  "reasoning": "All four open deployments serve the group. h02 enters through outside Northwind; h04 is billed through an owned distributor. Owned Harbor Trading's Seaside resale h03 still has an outside end customer, so it is excluded. Northwind's own use, unrelated Harborview and lost h07 are excluded.",
  "ambiguity_notes": [
    "Potential role-evidence gap: crm:opp_h01 and crm:opp_h08 supply only their account, amount and open status, with no explicit bill_to or deployment field. I treat both as self-contracted/self-deployed sales to their named accounts; the Harbor Trading examples show why generic account alone is not an explicit universal end-customer/billing-role definition.",
    "The unusual inclusion of a group-owned distributor in DIRECT is stated explicitly, so I apply it. I do not relabel h04 indirect merely because Harbor Trading is a distributor.",
    "Independent Seaside's negative group-membership fact is explicit in slack:msg_h2; similar-name Harborview is explicitly unrelated in slack:msg_h4."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_harbor_001_t02

```json
{
  "task_id": "heldout_harbor_001_t02",
  "included_record_ids": [
    "crm:opp_h01",
    "crm:opp_h04",
    "crm:opp_h08"
  ],
  "total_usd_cents": 16000000,
  "calculation": "8000000 + 3000000 + 5000000",
  "relationships_relied_on": [
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h3",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1",
        "slack:msg_h1"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "owns",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h5",
      "type": "reseller_for",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h3"
      ]
    },
    {
      "source": "finance:le_h3",
      "type": "reseller_for",
      "target": "finance:le_h4",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h2"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "end_customer_of",
      "target": "crm:opp_h01",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h01"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h2",
      "type": "contracting_party_of",
      "target": "crm:opp_h01",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h01"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h2",
      "type": "end_customer_of",
      "target": "crm:opp_h04",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h04"
      ]
    },
    {
      "source": "finance:le_h3",
      "type": "contracting_party_of",
      "target": "crm:opp_h04",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h04"
      ]
    },
    {
      "source": "finance:le_h1",
      "type": "end_customer_of",
      "target": "crm:opp_h08",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h08"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    },
    {
      "source": "finance:le_h1",
      "type": "contracting_party_of",
      "target": "crm:opp_h08",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "crm:opp_h08"
      ],
      "qualification": "Inferred direct/self-use sale from title and CRM account; no separate bill_to/deploy_at field for this record."
    }
  ],
  "evidence_ids": [
    "crm:acct_hfg",
    "crm:acct_hfr",
    "crm:acct_hk",
    "crm:acct_htc",
    "crm:acct_hvc",
    "crm:acct_nwd",
    "crm:acct_ssg",
    "crm:opp_h01",
    "crm:opp_h02",
    "crm:opp_h03",
    "crm:opp_h04",
    "crm:opp_h05",
    "crm:opp_h06",
    "crm:opp_h07",
    "crm:opp_h08",
    "slack:msg_h1",
    "slack:msg_h2",
    "slack:msg_h3",
    "slack:msg_h4",
    "finance:bk_h02",
    "finance:bk_h03",
    "finance:bk_h04",
    "finance:bk_h05",
    "finance:le_h1",
    "finance:le_h2",
    "finance:le_h3",
    "finance:le_h4",
    "finance:le_h5",
    "finance:le_h6",
    "finance:le_h7",
    "finance:own_h1",
    "finance:rsl_h1"
  ],
  "reasoning": "h04 is direct under the explicit owned-distributor rule: both Trading and Retail are group companies. Self-contracted h01/h08 also count under the stated role assumption. h02 is outside-billed and therefore not direct; h03 serves outside Seaside.",
  "ambiguity_notes": [
    "Potential role-evidence gap: crm:opp_h01 and crm:opp_h08 supply only their account, amount and open status, with no explicit bill_to or deployment field. I treat both as self-contracted/self-deployed sales to their named accounts; the Harbor Trading examples show why generic account alone is not an explicit universal end-customer/billing-role definition.",
    "The unusual inclusion of a group-owned distributor in DIRECT is stated explicitly, so I apply it. I do not relabel h04 indirect merely because Harbor Trading is a distributor.",
    "Independent Seaside's negative group-membership fact is explicit in slack:msg_h2; similar-name Harborview is explicitly unrelated in slack:msg_h4."
  ],
  "realism_rating_1_to_5": 3
}
```

### heldout_harbor_001_t03

```json
{
  "task_id": "heldout_harbor_001_t03",
  "included_record_ids": [
    "crm:opp_h02"
  ],
  "total_usd_cents": 4500000,
  "calculation": "4500000",
  "relationships_relied_on": [
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h2",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h1",
      "type": "owns",
      "target": "finance:le_h3",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1",
        "slack:msg_h1"
      ]
    },
    {
      "source": "finance:le_h2",
      "type": "owns",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:own_h1"
      ]
    },
    {
      "source": "finance:le_h5",
      "type": "reseller_for",
      "target": "finance:le_h6",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h3"
      ]
    },
    {
      "source": "finance:le_h3",
      "type": "reseller_for",
      "target": "finance:le_h4",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:rsl_h1",
        "slack:msg_h2"
      ]
    },
    {
      "source": "finance:le_h6",
      "type": "end_customer_of",
      "target": "crm:opp_h02",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h02"
      ]
    },
    {
      "source": "finance:le_h5",
      "type": "contracting_party_of",
      "target": "crm:opp_h02",
      "dates": "Applies at 2026-10-01; legal ownership/authorisation start and end are not stated in the packet.",
      "supporting_record_ids": [
        "finance:bk_h02"
      ]
    }
  ],
  "evidence_ids": [
    "crm:acct_hfg",
    "crm:acct_hfr",
    "crm:acct_hk",
    "crm:acct_htc",
    "crm:acct_hvc",
    "crm:acct_nwd",
    "crm:acct_ssg",
    "crm:opp_h01",
    "crm:opp_h02",
    "crm:opp_h03",
    "crm:opp_h04",
    "crm:opp_h05",
    "crm:opp_h06",
    "crm:opp_h07",
    "crm:opp_h08",
    "slack:msg_h1",
    "slack:msg_h2",
    "slack:msg_h3",
    "slack:msg_h4",
    "finance:bk_h02",
    "finance:bk_h03",
    "finance:bk_h04",
    "finance:bk_h05",
    "finance:le_h1",
    "finance:le_h2",
    "finance:le_h3",
    "finance:le_h4",
    "finance:le_h5",
    "finance:le_h6",
    "finance:le_h7",
    "finance:own_h1",
    "finance:rsl_h1"
  ],
  "reasoning": "h02 is the only open group deployment billed to an outside authorised distributor. Trading is owned, so h04 is direct; its h03 resale serves independent Seaside and fails group end-customer scope.",
  "ambiguity_notes": [
    "Potential role-evidence gap: crm:opp_h01 and crm:opp_h08 supply only their account, amount and open status, with no explicit bill_to or deployment field. I treat both as self-contracted/self-deployed sales to their named accounts; the Harbor Trading examples show why generic account alone is not an explicit universal end-customer/billing-role definition.",
    "The unusual inclusion of a group-owned distributor in DIRECT is stated explicitly, so I apply it. I do not relabel h04 indirect merely because Harbor Trading is a distributor.",
    "Independent Seaside's negative group-membership fact is explicit in slack:msg_h2; similar-name Harborview is explicitly unrelated in slack:msg_h4."
  ],
  "realism_rating_1_to_5": 3
}
```

## Packet hashes before comparison

```text
e90eb0d1d3cf916a5bae9997400a2e64499e84572fa9af487332d976cd33d12d  review/packets/heldout_marlin_001.md
bf7063181215c8e49e819dc3adff17d3db3c0ba8bcfd10397d576510c6e60c9f  review/packets/heldout_granite_001.md
4b241c2c7e1793abe69aa3bbc323c7797e89a971b8a64e3fdb3970d623a4e86f  review/packets/heldout_harbor_001.md
```

No private-key comparison has occurred for these nine answers in this artifact. Later findings and any corrections belong in codex_review.md; the committed blind answers must remain unchanged.
