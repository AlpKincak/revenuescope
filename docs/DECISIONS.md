# Decision records

Numbered decisions. Shared decisions need approval from all three (Alp, Layla, Luc); no approval by silence.
Full records live in `decisions/`.

| ADR | Title | Status | Proposer |
|---|---|---|---|
| [ADR-0001](../decisions/ADR-0001.md) | Bootstrap: roles, paths, contract v1.0.0, pilot decision rule | PROPOSED | Alp |
| [ADR-0002](../decisions/ADR-0002.md) | Dataset candidate pin v0.1.0 (15:45) | PROPOSED | Alp |
| [ADR-0003](../decisions/ADR-0003.md) | Relationship qualifier / null / transitivity semantics | PROPOSED | Alp (from Luc's review) |
| [ADR-0004](../decisions/ADR-0004.md) | Required relationships must be objective-relevant; oracle evidence must be sufficient (Codex F1/F2) | PROPOSED | Alp |

## Handover 2026-12-05 ~16:05 — Luc → Alp (grading operated by Codex)
Luc left after handing off GRD work (grader frozen at origin/luc/grading 6937432). Verified by Alp's agent on a clean checkout combined with v0.1.1: 149/149 tests (REVENUESCOPE_DATA_ROOT set), no solver import in grading/analysis, mock regrade byte-identical.
From here grading is OPERATED by a Codex agent under Alp's direction. Consequences (disclose): data author and grading operator are no longer independent people; scoring semantics stay frozen at 6937432 and any change needs an ADR and disclosure. Remaining approvals (e.g. ADR-0005) are Alp + Layla.
