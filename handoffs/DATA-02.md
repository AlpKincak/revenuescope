# DATA-02 handoff

- **Ticket:** DATA-02 — Expert and related-work validation (documentation scope).
- **Status:** REVIEW. The five requested documentation files are prepared and checked. External practitioner execution remains pending; no model runs or practitioner reviews are claimed.
- **Owner:** Alp.
- **Agent:** Codex.
- **Branch:** `alp/data-02-docs`.
- **Base SHA:** `7b78e2dfd280c8c4980a60e2b239c349d74bb304`.
- **Head SHA / uncommitted status:** The five files are uncommitted at handoff authoring. They are to be included in one local documentation commit; its exact SHA is reported in the delivery message. No push or merge is authorized by this handoff.
- **Contract version:** V3 roadmap and operational playbook v1.0 transcribed as proposed specifications. No ratified contract existed at this branch's base. This ticket does not change or ratify schemas, business rules or grader semantics.
- **Reviewer:** Luc, as assigned by the playbook; review has not been performed by this ticket.
- **Next dependent ticket:** practitioner portion of DATA-02 once real task packets exist; task validation/freeze consumes the resulting review or explicit limitation.
- **Sources consulted:** supplied PDF, the PDF skill, repository state, and the URL ledger below. Searches located primary sources; incidental search hits were not used as evidence.
- **Unresolved items:** listed below.

## Changed paths

Only these five repository content paths belong to this commit:

- `docs/ROADMAP_V3.md`
- `docs/PARALLEL_WORKFLOW.md`
- `docs/RELATED_WORK.md`
- `docs/EXPERT_REVIEW.md`
- `handoffs/DATA-02.md`

The transcriptions preserve wording, punctuation and source typos. PDF line wrapping is reflowed, headings and bullets are rendered as Markdown, literal angle-bracket placeholders are escaped, and the valid T03 JSON example is formatted in a JSON code block. The roadmap/playbook boundary occurs within PDF page 11.

## Produced artifacts and hashes

SHA-256 of the source PDF (a local copy of `Task Dependent Entity Resolution Eval Roadmap.pdf`):

`d06c7a7015fed89e5b75423c7ce56e87c7b00d09bf3bd0a8569cbcb75153d003`

| Artifact | SHA-256 |
| --- | --- |
| `docs/ROADMAP_V3.md` | `a9e93635d618755f0e3c98c792f25f3abf6b013973e12b8dacc1e57f4d64d3a8` |
| `docs/PARALLEL_WORKFLOW.md` | `638a5a9b2b442c1417d1802d424a0018255de648945acbc396d37e0ee634cef9` |
| `docs/RELATED_WORK.md` | `201ca740dc98767cf191ecbcde089faee5f21a4a9e55c92c8fa066223d58c817` |
| `docs/EXPERT_REVIEW.md` | `06d373771ac362dbe37fb54560729c42c626466a2e76a3a1b0ab605c7929cb08` |

This handoff is included in the same commit; its own hash is intentionally not self-embedded.

## Commands executed and actual checks

Repository inspection used `git status --short`, `git branch --show-current`, `git rev-parse HEAD`, `git remote -v`, `git worktree list` and `git log -1 --oneline`. The branch was already correct and the worktree was clean initially. No AGENTS.md or contract was present at the base; the separately developing bootstrap branch was not merged.

The source was read with macOS PDFKit through Swift because Poppler and Python PDF packages were not installed. A first extraction used page strings; a second used character selections grouped by visual line bounds to restore underscores, interleaved bullet symbols and code tokens correctly. Page 18 was also rendered and visually checked in memory. The CRMArena-Pro SVG task figures were rendered in memory and inspected. No project dependencies or implementation files were added.

A read-only Python comparison against the PDFKit line extraction normalized only whitespace, Markdown heading/fence/list syntax, bullet glyphs and Markdown placeholder escapes. Actual output:

```text
docs/ROADMAP_V3.md: PASS (24098 source characters; whitespace/Markdown/bullets ignored)
docs/PARALLEL_WORKFLOW.md: PASS (44724 source characters; whitespace/Markdown/bullets ignored)
```

A read-only Python validation parsed the JSON fence, checked the T03 selected ID, 8000000 cents and four relationships; counted all five blank review forms; and checked the precise-contribution limitation. Actual output:

```text
JSON examples: 1 parsed; expected T03 values and four relationships verified
Review forms: five blank forms verified
Contribution limitation: present
```

These are document checks, not grader tests or model evaluations. No pytest suite, paid API call, benchmark run or practitioner session was executed for this ticket. The local commit stages only the five explicit paths and is checked with `git diff --cached --check`; the final delivery reports the observed commit and changed paths.

## Repository access repair requested by Alp

Read-only diagnostics established that SSH offered a registered key but could not sign in batch mode without its stored Keychain passphrase. `ssh -o UseKeychain=yes -o BatchMode=yes -T` to the Cornell GitHub Enterprise host successfully authenticated as Alp's account. The alternate existing identity was rejected. HTTPS had no saved credentials, and `gh` was not logged into the Cornell host.

After successful `git -c core.sshCommand='ssh -o UseKeychain=yes -o BatchMode=yes' ls-remote origin HEAD`, the explicitly requested access repair persisted:

```bash
git config --local core.sshCommand 'ssh -o UseKeychain=yes'
git config --show-origin --get core.sshCommand
GIT_TERMINAL_PROMPT=0 git ls-remote origin HEAD
```

Actual verification:

```text
file:.git/config ssh -o UseKeychain=yes
7b78e2dfd280c8c4980a60e2b239c349d74bb304 HEAD
```

This repository-local setting is shared by the two worktrees. The remote remains the Cornell GitHub Enterprise repository (now the secondary `cornell` remote, kept as an archive). The Git configuration change is outside the content commit and is the explicit access-repair exception to the five-path document scope. No key was generated or uploaded, no global SSH configuration was changed, and no push or merge was attempted. Authentication and read access were verified; a push was deliberately not used as a test.

## Schema / semantic decisions

- No scientific or contract definitions were changed.
- RevenueScope additions in RELATED_WORK are proposed requirements, not observed results or proven absences in prior art.
- FinInteract's existing context oracle and RevenueBench's actual ownership/misfiling tasks are explicit overlap.
- Unverified repositories, unavailable files and uninspected conditions are labeled. The audit ends by stating that task-level novelty is not established.
- Five practitioner response forms have placeholder task IDs. Answers, totals, realism ratings and disagreements are blank.
- The equal-dollar trap is labeled as a fixture illustration, not an actual failure trace.
- The requested follow-on DATA-03 task was canceled before branching or writing world files. It is not part of this delivery.

## Blockers and unresolved items

1. Alp must supply actual task IDs/source packets and arrange independent external practitioner answers for 3–5 representative tasks, or use the truthful limitation disclosure. This protocol alone is not expert validation.
2. Luc's review of the audit and practitioner adjudication are pending; no acceptance or joint ratification is implied.
3. The exact RevenueBench project intended in V2.0 is unverified because the roadmap gives no URL. The inspected Snorkel AI/Rox release and the separate name collision are distinguished.
4. FinInteract's usable official repository was not found. Its methods/examples were inspected in the paper, but the implementation was not reproduced.
5. Prior-art implementations were not executed. A CRMArena trajectory was a Git LFS pointer, the generic RevenueBench deterministic-check file was unavailable for the selected task, and some web/PDF requests failed. Verified alternatives are cited.
6. Task-level novelty, model separation, expert validation, task/grader validity and held-out results are not established by this documentation ticket.
7. The Git access repair depends on the existing saved macOS Keychain passphrase. Write access was not exercised because the user prohibited pushing.

## URL ledger

These are the source URLs and explicit URL requests used in DATA-02, including unsuccessful requests and source-file URLs resolved by the GitHub connector. Links within retrieved pages that were not followed, unrelated search hits and browser tab inventory metadata are not additional consulted sources.

- [FinInteract paper](https://arxiv.org/html/2609.24002v1)
- [FinInteract discovery/citation record](https://arxiv.org/abs/2609.24002)
- [RevenueBench official site](https://revenueagentbench.com/)
- [RevenueBench repository](https://github.com/snorkel-ai/RevBench)
- [RevenueBench README](https://github.com/snorkel-ai/RevBench/blob/main/README.md)
- [RevenueBench ownership task README](https://github.com/snorkel-ai/RevBench/blob/main/tasks/settle-account-ownership/README.md)
- [RevenueBench ownership instruction](https://github.com/snorkel-ai/RevBench/blob/main/tasks/settle-account-ownership/instruction.md)
- [RevenueBench ownership rubric](https://github.com/snorkel-ai/RevBench/blob/main/tasks/settle-account-ownership/tests/rubric.json)
- [RevenueBench ownership grader (also requested a range beyond EOF)](https://github.com/snorkel-ai/RevBench/blob/main/tasks/settle-account-ownership/tests/grader.py)
- [RevenueBench pipeline task README](https://github.com/snorkel-ai/RevBench/blob/main/tasks/size-pipeline-coverage/README.md)
- [RevenueBench repository file inventory](https://api.github.com/repos/snorkel-ai/RevBench/git/trees/main?recursive=1)
- [Separate RevenueBench name collision (search result only; not task-audited)](https://therevenuebench.com/)
- [Snorkel RevenueBench provenance (search result only)](https://snorkel.ai/leaderboard/revenuebench/)
- [CRMArena-Pro paper citation record](https://arxiv.org/abs/2505.18878)
- [CRMArena-Pro paper v1](https://arxiv.org/html/2505.18878v1)
- [CRMArena-Pro unversioned HTML (same inspected content)](https://arxiv.org/html/2505.18878)
- [CRMArena official repository](https://github.com/SalesforceAIResearch/CRMArena)
- [CRMArena repository file inventory](https://api.github.com/repos/SalesforceAIResearch/CRMArena/git/trees/main?recursive=1)
- [CRMArena evaluator implementation](https://github.com/SalesforceAIResearch/CRMArena/blob/main/crm_sandbox/env/env.py)
- [CRMArena named-entity example figure (rendered and inspected)](https://arxiv.org/html/2505.18878v1/named_entity_disambiguation.svg)
- [CRMArena sales-volume example figure (rendered and inspected)](https://arxiv.org/html/2505.18878v1/sales_volume_understanding.svg)
- [CRMArena released trajectory (only a Git LFS pointer was available)](https://github.com/SalesforceAIResearch/CRMArena/blob/main/results/shared/b2b/single-turn/results_gpt-4o-2024-11-20_react_named_entity_disambiguation_interactive-False.json)
- [Contrast Sets archival citation (search result)](https://aclanthology.org/2020.findings-emnlp.117/)
- [Contrast Sets full paper](https://arxiv.org/html/2004.02709v2)
- [Contrast Sets repository](https://github.com/allenai/contrast-sets)
- [Contrast Sets README](https://github.com/allenai/contrast-sets/blob/main/README.md)
- [Contrast Sets repository file inventory](https://api.github.com/repos/allenai/contrast-sets/git/trees/main?recursive=1)
- [Contrast Sets DROP instructions](https://github.com/allenai/contrast-sets/blob/main/DROP/README.md)
- [Contrast Sets DROP consistency code](https://github.com/allenai/contrast-sets/blob/main/DROP/consistency.py)
- Repository access diagnostic (HTTPS lacked credentials) against the Cornell GitHub Enterprise repository (internal link removed)
- [Unavailable RevenueBench announcement request](https://revenueagentbench.com/revenuebench-an-open-benchmark-for-ai-agents-on-revenue-work/)
- [Unavailable Contrast Sets PDF request](https://aclanthology.org/2020.findings-emnlp.117.pdf)
- [Unavailable CRMArena-Pro v2 request](https://arxiv.org/html/2505.18878v2)
- [RevenueBench file request returned 404](https://github.com/snorkel-ai/RevBench/blob/main/tasks/settle-account-ownership/tests/deterministic_checks.json)
- [Misresolved figure request returned 404; corrected above](https://arxiv.org/html/2505.18878v1/2505.18878v1/named_entity_disambiguation.svg)
