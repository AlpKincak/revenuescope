# Gate status (maintained by Alp)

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
| REVIEW-01 Codex blind solve | Alp (Codex) | DONE (5 held-out + pilot) | 24/24 match keys; 4 wording fixes applied; marlin/granite/harbor pending |
| FREEZE dataset candidate | all | PROPOSED | ADR-0002, pin 15:45 |
| GATE-01 pilot decision | all | — | decision rule recorded in ADR-0001 |
| Layla review of alp/data-03 | Layla | OK (relayed) | 25/25 combined suite; oracle value-check gap fixed in alp/data-03b |
