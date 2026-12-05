"""Generate answer-free review packets for independent hand-solving (Luc, GRD-00/DATA-01) and practitioner
review (DATA-02). A packet shows only what condition B shows a model: public tasks + visible records.

Usage::

    python3 -m revenuescope.data.review_packet               # all pilot + held-out envs
    python3 -m revenuescope.data.review_packet <env_dir> ... # specific envs

Writes ``review/packets/<environment_id>.md``. Reads only ``visible/`` (never ``private/``).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from revenuescope.data import io

OUT_DIR = io.REPO_ROOT / "review" / "packets"


def render(env_dir: Path) -> str:
    tasks = io.load_public_tasks(env_dir)
    visible = io.load_visible(env_dir)
    env_id = tasks[0]["environment_id"]
    lines = [f"# Review packet — {env_id}", "",
             "Solve each task from the records below only (no answer key). For each task record: selected record "
             "IDs (any one alias per underlying deal), total in USD cents, the relationships you relied on "
             "(source, type, target, dates), the evidence IDs, and anything ambiguous.", ""]
    for t in tasks:
        lines += [f"## Task {t['task_id']}", "",
                  f"- family: {t['family']} | difficulty: {t['difficulty']} | metric: {t['metric']} | "
                  f"reporting_date: {t['reporting_date']} | date_basis: {t['date_basis']} | "
                  f"allowed_record_types: {', '.join(t['allowed_record_types'])}", "",
                  f"> {t['objective']}", "",
                  "| field | your answer |", "|---|---|",
                  "| included record IDs | |", "| total_usd_cents | |", "| relationships relied on | |",
                  "| evidence IDs | |", "| ambiguity / realism notes (1-5) | |", ""]
    for app in io.APPS:
        lines += [f"## {app.upper()} records", ""]
        for r in visible[app]:
            fields = json.dumps(r["fields"], ensure_ascii=False, sort_keys=True)
            text = f" — {r['text']}" if r["text"] else ""
            lines.append(f"- **{r['record_id']}** [{r['record_type']}] _{r['title']}_ ({r['created_at']}){text}  ")
            lines.append(f"  `{fields}`")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    env_dirs = [Path(a) for a in argv] or [d for d in io.discover_env_dirs() if "fixtures" not in d.parts]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for env_dir in env_dirs:
        text = render(env_dir)
        env_id = io.load_public_tasks(env_dir)[0]["environment_id"]
        path = OUT_DIR / f"{env_id}.md"
        path.write_text(text, encoding="utf-8")
        print(path.relative_to(io.REPO_ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
