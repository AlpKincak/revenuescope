# Handoff — BOOT-01 + DATA-00 | REVIEW | Alp

- Agent: Claude Code (Opus 5.5)
- Branch: alp/boot-01 | base 7b78e2d | contract v1.0.0 (PROPOSED)
- Changed paths: AGENTS.md, CLAUDE.md, .gitignore, docs/{CONTRACT,DECISIONS,STATUS}.md, decisions/ADR-0001.md,
  schemas/*.schema.json, revenuescope/{data,solver}/, authoring/specs/atlas.py, fixtures/atlas/{visible,oracle,private,manifest.json},
  data/manifest.json, tests/conftest.py, tests/data/
- Artifacts: fixtures/atlas/manifest.json sha256 64aafe6f36db96e5…
- Commands run: `python3 -m revenuescope.data.build atlas` → OK; `uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data` → 12 passed
- Decisions needing ratification: ADR-0001 (roles, proposed key/oracle additions, qualifier policy, pilot decision rule, alias policy)
- For Layla: read only visible/ + oracle/ via revenuescope.data.io loaders; Atlas observable IDs per playbook §8.2.
- For Luc: keys in fixtures/atlas/private/keys; eligible universe 32000000 cents; please hand-solve independently and fill fixtures/atlas/expected/.
- Blockers: SSH push access to origin (publickey denied) — Alp to fix.
- Next: DATA-01 pilot worlds (alp/data-01).
