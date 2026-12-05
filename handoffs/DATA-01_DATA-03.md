# Handoff — DATA-01 (pilot worlds) + DATA-03 (held-out worlds, solver) | REVIEW | Alp

- Agent: Claude Code (Opus 5.5)
- Branches: alp/data-01 (pilot, on top of alp/boot-01), alp/data-03 (held-out + review packets, on top of alp/data-01)
- Contract: v1.0.0 (PROPOSED, ADR-0001)
- Changed paths: authoring/specs/{pilot_helix,pilot_orion,pilot_quanta,heldout_cobalt,heldout_lumen,heldout_tidewater,heldout_kestrel,heldout_ridgeway}.py,
  data/pilot/*, data/heldout/*, data/manifest.json, revenuescope/data/review_packet.py, review/packets/*.md, docs/DATASET.md, docs/STATUS.md
- Commands run: `python3 -m revenuescope.data.build` → 9/9 OK; `uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data` → 20 passed
- For Layla: runner inputs per env: `visible/tasks/*.json`, `visible/{crm,slack,finance}.jsonl` (B, and the A search index), `oracle/oracle_facts.json` (C). Never `private/`.
  Pilot = data/pilot/*, held-out = data/heldout/*. Please run discoverability of each key's `sufficient_evidence_sets` under the A budget and report misses to Alp.
- For Luc: hand-solve from `review/packets/<env>.md` WITHOUT opening keys, then compare with `private/keys/`. Keys carry `eligible_record_ids` / `eligible_universe_usd_cents` for normalized gross error and transitions.
- Open decisions: ratify ADR-0001 additions; agree held-out freeze; 5 worlds is the minimum (target 8) — add more only if time allows after runs start.
- Blockers: push access (SSH publickey) on Alp's machine.
