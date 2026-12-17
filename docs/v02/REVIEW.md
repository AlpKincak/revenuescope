# v0.2 validation and review status, and the stratified human review plan (P-9)

## Three kinds of validation, never merged

| Kind | What it is | v0.2 status |
|---|---|---|
| **Automated validation** | deterministic checks: the existing validator, solver agreement with hand answers, provenance sufficiency, contrast, misreadings with wording lint, equal-dollar traps, shortcut baselines, ID-order test, style parity, Condition A reachability (docs/v02/GENERATOR.md) | run on every world; results in the store's reports and, as aggregates, in the commitment record |
| **AI blind review** | an AI agent solves tasks blind before seeing keys; disagreements are adjudicated against the rules | development worlds only, when run. Confidential worlds only with separate approval, because it sends confidential data to a model provider |
| **Human expert review** | revenue-operations or finance practitioners solve sampled tasks blind and rate realism and wording | **not yet done** |

**Authorship disclosure.** Every v0.2 core, objective and hand answer was written by an AI authoring agent (Claude,
in Claude Code). Hand answers were written before the solver ran, and the solver was then required to agree. That is
a consistency check between two machine-produced artifacts, not independent human verification. Each key states
this in `hand_check`.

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
