# AGENTS.md — RevenueScope V3.0

You are implementing RevenueScope V3.0. Read docs/ROADMAP_V3.md, docs/PARALLEL_WORKFLOW.md, docs/CONTRACT.md,
docs/DECISIONS.md and the current ticket/handoff. Identify owner, branch, baseline commit, schema version and
writable paths. Use the agreed interfaces and observed files; never invent a missing contract. Preserve matched
conditions, deterministic grading and private/model-visible separation. Do not edit another workstream without
authorization, change held-out tasks after freeze, add unnecessary dependencies, expose secrets, perform
unapproved paid calls, or claim tests ran when they did not. Stop on contradictory shared contracts; record a
blocker and use mocks for unrelated work. Write focused changes and tests. Human approval is required for
pushing, merging, destructive Git operations, contract changes and paid evaluation. Report exact changed files,
test results and unresolved issues.

## Ownership map (ADR-0001)
| Path | Owner |
|---|---|
| `authoring/specs/` (PRIVATE world specs with hand answers), `revenuescope/data/`, `revenuescope/solver/`, `data/`, `fixtures/atlas/{visible,oracle,private}/`, `tests/data/` | Alp |
| `revenuescope/environment/`, `revenuescope/runner/`, `configs/`, `fixtures/atlas/runs/`, `tests/environment/`, `tests/runner/`, packaging, CI | Layla |
| `revenuescope/grading/`, `revenuescope/analysis/`, `fixtures/atlas/expected/`, `tests/grading/`, `tests/analysis/` | Luc |
| `schemas/`, `docs/CONTRACT.md`, `AGENTS.md`, `CLAUDE.md`, `tests/contract/`, `tests/integration/` | shared (all three approve) |

## Leakage rules
- Model-facing code (condition builders, tools, prompts) may read only `<env>/visible/` and, for condition C, `<env>/oracle/`. Never `<env>/private/`, never `authoring/`, never `revenuescope.solver`.
- The grader must not import `revenuescope.solver` (independent scoring against keys).

## Commands
```bash
python3 -m revenuescope.data.build      # rebuild envs from authoring/specs
python3 -m revenuescope.data.validate   # validate all envs
uv run --no-project --with pytest --with jsonschema python -m pytest -q tests/data
```
