# Gate status (maintained by Alp)

> Hackathon gate tracker, frozen at the `v0.1-hackathon` release (2026-12-05). Current status: [README](../README.md#status-and-limitations) and [RELEASES.md](RELEASES.md).

_Last updated: 2026-12-05_

| Gate / ticket | Owner | Status | Notes |
|---|---|---|---|
| BOOT-01 context, ownership, ADR-0001 | Alp | REVIEW | branch `alp/boot-01`; needs Layla + Luc ratification |
| DATA-00 Atlas fixture | Alp | REVIEW | `fixtures/atlas/`; validator + solver agree with playbook §8 |
| BOOT-02 packaging/CI/mock provider | Layla | ? | |
| GRD-00 independent fixture scores | Luc | ? | `fixtures/atlas/expected/` |
| DATA-01 three pilot worlds | Alp | REVIEW | data/pilot/*: helix, orion, quanta (9 tasks); needs Luc hand-solve |
| DATA-02 expert + related work | Alp (Codex) | IN_PROGRESS | branch `alp/data-02-docs` |
| DATA-03 held-out worlds + solver | Alp | REVIEW | data/heldout/*: cobalt, granite, harbor, kestrel, lumen, marlin, ridgeway, tidewater (24 tasks, target 8 reached); review packets in review/packets/ |
| REVIEW-01 Codex blind solve | Alp (Codex) | DONE | 33/33 match keys; wording F3/F4 + 4 batch-1 fixes applied; key annotations F1/F2 → ADR-0004 |
| Luc Codex blind solve | Luc (Codex) | DONE | Atlas+pilot 12/12, Marlin+Harbor 6/6; human verification still open |
| FREEZE dataset candidate | all | v0.1.0 ACCEPTED (d9da2a6); v0.1.1 key-only incident fix | ADR-0002: Alp ✅ Luc ✅ Layla ✅ |
| Grader re-run on ADR-0004 keys | Luc | DONE | 121 + 27 tests pass at d9da2a6 |
| Luc handover (GRD) | Alp (Codex operates) | DONE ~16:05 | grader frozen at 6937432; 149/149 verified with v0.1.1 |
| GATE-01 pilot decision | all | — | decision rule recorded in ADR-0001 |
| Layla review of alp/data-03 | Layla | OK (relayed) | 25/25 combined suite; oracle value-check gap fixed in alp/data-03b |
