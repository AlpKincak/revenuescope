# RevenueScope — demo video script (hard limit 2:00)

> Hackathon document (release `v0.1-hackathon`, 2026-12-05), kept for reference. It is not maintained.

Record a screen with voice-over. Use only real artifacts: real run rows and real grader output. Anything mock must
be said out loud as mock. Commands are run from the repository root unless noted.

Before recording: open these in tabs so nothing loads on camera.
- `docs/REPORT.md` (rendered), scrolled to §2
- `review/packets/heldout_harbor_001.md` (or any packet) and `data/heldout/heldout_harbor_001/visible/crm.jsonl`
- the Valkyrie run page for the batch you show (Layla's link)
- the batch's charts: `results/<batch>/.../scope-and-strict.png` (from Codex/grading)
- the batch's `audit.md` (failure traces) and the report_table output

## 0:00–0:15 The problem
Screen: REPORT §2 tables (Atlas).
> "How much pipeline does Atlas Group have? It depends on what you mean: deployed at Atlas, sold directly by Atlas, or sold through a reseller. Same four deals, three questions, three different correct answers. And this wrong answer, the distributor's own deal plus a company that only *sounds* like Atlas, adds up to exactly the same $120,000 as the right one."

## 0:15–0:40 What an agent sees
Screen: a packet / `visible/crm.jsonl` + one Slack line + one task objective.
> "RevenueScope gives an AI agent messy exports from CRM, Slack and finance, with no clean customer IDs, and asks one precise business question. 33 tasks in 11 fictional companies. Each company is asked three contrasting questions over the same records, so the agent has to change *which records belong*, not just restate a number."
> "Three conditions: search tools, all records, or an oracle that hands over every true relationship. If the model fails even with the oracle, the problem is applying the question, not finding the facts."

## 0:40–0:55 A real run
Screen: Valkyrie run page → one raw row (model, condition, submitted record IDs and total).
> "Here's DeepSeek V4.1 Flash, run on Modal through Valkyrie, given a clean sheet of every true fact about Helix. It returns the records it counted: three deals, $300,000. The right answer is two deals, $190,000. It added Helix Health Partners, a company that only sounds related." *(Pilot Helix t02, condition C; REPORT §7. Use a held-out example instead if a better one lands.)*

## 0:55–1:25 Grading catches what totals miss
Screen: terminal, then `audit.md`.
```bash
# grading worktree (Codex/Alp): grade + replay is byte-identical
uv run --locked python -m revenuescope.grading --runs RAW.jsonl --environment <pinned env dirs> --output SCORES.jsonl
# failure trace in business terms (repo root)
python3 -m revenuescope.data.audit_runs RAW.jsonl
```
> "We grade the exact record set, not just the total. This trace shows what the model missed and what it wrongly added, with company names and dollars." *(If a real run has the right total but wrong records, show it: that's the money shot. If not, say: "On our data, 27 of 33 tasks contain a wrong set with exactly the right total. Totals-only grading would miss it.")*

## 1:25–1:45 Results
Screen: `scope-and-strict.png` + report_table output.
> "On 24 held-out tasks it picked exactly the right records 12 times with raw records, and 11 times even when we handed it every true fact. Timing is hardest: 1 of 9 with the facts in hand."

## 1:45–2:00 Why trust it, and limits
Screen: REPORT §4 table.
> "Every answer key is reproduced by a formal solver, and a blind agent review matched all 33 before any model ran. It's small and synthetic, and no revenue practitioner has reviewed it yet; that's our next step."

## Fallbacks (decide at 17:35)
- **No live held-out results:** show the pilot batch in 0:40–1:25, and say "held-out runs are in progress / did not fit."
- **No live results at all:** show the pipeline on Layla's *mock* rows and say "mock" out loud (`python3 -m revenuescope.data.audit_runs` on mock rows shows the equal-dollar trap being caught), then the structural findings (27/33, baseline 2/33).
