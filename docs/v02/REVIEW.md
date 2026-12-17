# v0.2 validation and review status, and the stratified human review plan (P-9)

## Four kinds of evidence, never merged (ADR-0007, A4)

| Kind | What it is | v0.2 status |
|---|---|---|
| **AI-authored answer keys** | hand answers written by the Claude authoring agents together with each core | all 84 keys; the agents report writing each before the solver ran, which cannot be verified independently |
| **Deterministic solver validation** | the reference solver must reproduce every key, plus the automated suite: existing validator, provenance sufficiency, contrast, misreadings with wording lint, equal-dollar traps, shortcut baselines, ID-order test, style parity, table parity, Condition A reachability (docs/v02/GENERATOR.md) | passes on every world; aggregates in `datasets/v0.2/COMMITMENT.md` |
| **Independent blind review** | a reviewer that did not author the keys (an AI agent other than the authoring one, or a person) solves tasks blind, then adjudicates disagreements against the rules | **not run.** For confidential worlds an AI reviewer needs separate approval, because it sends confidential data to a model provider. The packets below can be used for it unchanged. |
| **Human domain-expert validation** | revenue-operations or finance practitioners solve sampled tasks blind and rate realism and wording | **pending:** the sample and packets are prepared (below), and no practitioner has reviewed anything yet |

**Authorship disclosure.** Every v0.2 core, objective and hand answer was written by an AI authoring agent (Claude,
in Claude Code). The solver was required to agree with every hand answer. That is a consistency check between two
machine-produced artifacts, not independent verification. Each key states this in `hand_check`.

**Required wording:** until the human review below is complete, v0.2 must be described as "automatically validated,
AI-authored; human expert review pending". It must not be called expert-validated.

## Stratified human review plan

- **Reviewers:** one or two revenue-operations or finance practitioners. Their role and years of experience are
  recorded; names only with consent. They have no access to keys before submitting their answers.
- **Sample:** 15 evaluation tasks, stratified:
  - 3 per family (F1–F5);
  - every difficulty level represented;
  - every novel rule type at least once: contracting-party scope, time-bounded reseller, creation-date
    attribution, replacement amendment, stale CRM hierarchy, rename or duplicate, minority-stake decoy, franchise
    decoy.

  The sample is drawn by a seeded procedure recorded in the store before review starts.
- **Per task:**
  1. Solve blind from the C facts and from the A/B records.
  2. Then, against the key, rate:
     - realism of records and corporate structure (1–5);
     - wording clarity (1–5);
     - whether the "correct" scope matches professional judgment (yes / no / depends, with a reason).
- **Also reviewed:** the shared definitions — committed ACV against open pipeline, renewals against expansions,
  replacement amendments, control threshold, franchise independence, effective-date conventions.
- **Effort:** about 15–25 practitioner hours.
- **Outcomes:**
  - disagreements are adjudicated and recorded;
  - a wording defect becomes a new dataset version with a new commitment (never a silent edit);
  - the review summary is published with the results.
- **Confidentiality:** reviewers work on Alp's machine or a copy under a written confidentiality agreement; no upload to
  external services.

## Prepared materials (2026-12-17)

**Generator:** `python -m revenuescope.datagen.review --root <store> --seed <seed> --out <store>/review/practitioner-v0.2`.
It is gold-aware and runs only inside the store; `tests/datagen/test_review.py` covers it on the development worlds.

**The sample:**
- Drawn once, before any review, by seeded rejection sampling. The seed and the drawn task list are in the store's
  `review/practitioner-v0.2/SAMPLE.md`.
- 15 evaluation tasks: 3 per family, each from a different world.
- Difficulty: level 1: 2, level 2: 3, level 3: 7, level 4: 3.
- Rule features, each present at least once:

  | Feature | Tasks |
  |---|---:|
  | contracting-party scope | 4 |
  | time-bounded reseller channel | 2 |
  | creation-date attribution | 3 |
  | amendments | 3 |
  | rename or duplicate | 7 |
  | minority-stake decoy | 11 |
  | franchise decoy | 10 |

- A stale CRM hierarchy never appears in an evaluation evidence set. It is covered by the three F5 tasks.

**One packet per task:**
- `TASK.md`: the objective exactly as models receive it, and the steps;
- `records/`: every visible record of the world, one CSV per `tables-v1` table plus the exact `records.json`;
- `facts/`: the Condition C facts as CSV, for an optional second pass;
- `ANSWER_FORM.md`: the blind answer first, then agreement, realism, clarity and professional-judgment ratings;
- `sealed/KEY.md`: the key with visible IDs, its relationships, one evidence set, the rationale and the AI-authorship
  note. It is opened only after the blind answer is recorded.

**Procedure** (unchanged from the plan above; see also [docs/EXPERT_REVIEW.md](../EXPERT_REVIEW.md)):
1. Record the reviewer's role, experience and independence from authoring.
2. Present tasks one at a time.
3. Lock each blind answer before the key is opened.
4. Compare record membership first, then the total, relationships and evidence. A matching total alone is not
   agreement.
5. Adjudicate disagreements against SEMANTICS.md and the visible evidence, and keep the initial answer.
6. A confirmed key or wording defect makes a new dataset version (never an edit of v0.2).

Completed forms stay in the store. Only the aggregate outcome (agreement rate, ratings, defects found) is published.

**AI blind review (if approved):**
- The same packets work for an AI reviewer that has not seen the keys, on the 15 sampled tasks or on all 72.
- It needs separate approval, because it sends confidential records to a model provider.
- It would be reported as independent blind review, never as human validation.
