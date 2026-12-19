# Decision records

Numbered decisions. During the hackathon, shared decisions needed approval from all three (Alp, Layla, Luc), with no
approval by silence. Since 2026-12-17 Alp approves ADRs alone (ADR-0006, D18). Licensing and privacy matters affecting a
contributor still need that contributor's clearance.
Full records live in `decisions/`.

| ADR | Title | Status | Proposer |
|---|---|---|---|
| [ADR-0001](../decisions/ADR-0001.md) | Bootstrap: roles, paths, contract v1.0.0, pilot decision rule | PROPOSED | Alp |
| [ADR-0002](../decisions/ADR-0002.md) | Dataset candidate pin v0.1.0 (15:45) | PROPOSED | Alp |
| [ADR-0003](../decisions/ADR-0003.md) | Relationship qualifier / null / transitivity semantics | PROPOSED | Alp (from Luc's review) |
| [ADR-0004](../decisions/ADR-0004.md) | Required relationships must be objective-relevant; oracle evidence must be sufficient (Codex F1/F2) | PROPOSED | Alp |
| [ADR-0005](../decisions/ADR-0005.md) | Submission envelope and calibration | APPROVED (Alp, 2026-12-05) | Layla |
| [ADR-0006](../decisions/ADR-0006.md) | Condition A (search) and the comparable A/B/C evaluation protocol | ACCEPTED (Alp, 2026-12-17) | Alp |
| [ADR-0007](../decisions/ADR-0007.md) | v0.2 expanded dataset, confidential split, Condition A for large worlds | ACCEPTED (Alp, 2026-12-17); amended A1–A6 (finalisation and freeze, 2026-12-17), A7 (Phase 4 provider pinning and spending guard) A8 (reporting and runner corrections after the R0 audit, 2026-12-19) and A9 (remediation after the independent A8 review, 2026-12-19; two proposals open; owner review pending) | Alp |

## Handover 2026-12-05 ~16:05 — Luc → Alp (grading operated by Codex)
Luc left after handing off GRD work (grader frozen at origin/luc/grading 6937432). Verified by Alp's agent on a clean checkout combined with v0.1.1: 149/149 tests (REVENUESCOPE_DATA_ROOT set), no solver import in grading/analysis, mock regrade byte-identical.
From here grading is OPERATED by a Codex agent under Alp's direction. Consequences (disclose): data author and grading operator are no longer independent people; scoring semantics stay frozen at 6937432 and any change needs an ADR and disclosure. Remaining approvals (e.g. ADR-0005) are Alp + Layla.
