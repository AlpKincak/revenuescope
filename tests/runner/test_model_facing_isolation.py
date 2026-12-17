"""Model-facing runner code never imports gold-aware code and never names private files (ADR-0006, leakage guard 1)."""

import ast
from pathlib import Path

RUNNER = Path(__file__).resolve().parents[2] / "revenuescope" / "runner"
FORBIDDEN = ("revenuescope.grading", "revenuescope.solver", "revenuescope.diagnostics", "revenuescope.data.validate",
             "revenuescope.data.build", "revenuescope.analysis")
CONDITION_A_MODULES = ("search.py", "tools.py", "agent_loop.py", "tool_client.py", "inference.py", "scripted.py",
                       "replay.py", "matched.py", "matched_grader_input.py", "conditions.py", "visible.py", "inputs.py")


def imported_modules(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(("revenuescope.runner." if node.level else "") + node.module)
    return names


def test_runner_modules_never_import_gold_aware_code():
    offenders = {
        path.name: sorted(name for name in imported_modules(path) if name.startswith(FORBIDDEN))
        for path in RUNNER.glob("*.py")
    }
    assert {name: found for name, found in offenders.items() if found} == {}


def test_condition_a_modules_never_name_private_files():
    for name in CONDITION_A_MODULES:
        source = (RUNNER / name).read_text(encoding="utf-8")
        assert "private/" not in source and "private\"" not in source and "keys/" not in source, name
