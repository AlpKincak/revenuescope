"""Static safety lint for core modules: a core may only declare data with the DSL (``build.load_core`` executes it).

Allowed:
* a docstring;
* ``from revenuescope.datagen.core import ...``;
* assignments of literals, names, containers, f-strings, string concatenation, ``**`` unpacking, comprehensions;
* calls to DSL constructors imported from ``revenuescope.datagen.core``, to locally defined helper functions, and to
  ``dict``, ``tuple``, ``list``, ``range``, ``str``, ``int``, ``len``, ``sorted``, ``min``, ``max``, ``sum``, ``zip``,
  ``enumerate``;
* ``def`` helpers made of the same.

Anything else is refused: other imports, attribute access other than ``str.join``/``str.format``/``dict.items``, names
starting with ``_`` followed by ``_``, ``exec``, ``eval``, ``open``, ``getattr``, ``globals``, ``lambda``, ``class``,
``with``, ``try``, ``while`` and ``global``.

    python -m revenuescope.datagen.lint <core.py> [...]
"""

import ast
import sys
from pathlib import Path

BUILTINS = {"dict", "tuple", "list", "range", "str", "int", "len", "sorted", "min", "max", "sum", "zip", "enumerate",
            "True", "False", "None"}
METHODS = {"join", "format", "items", "strip"}
FORBIDDEN_NODES = (ast.Import, ast.Lambda, ast.ClassDef, ast.With, ast.AsyncWith, ast.Try, ast.While, ast.Global,
                   ast.Nonlocal, ast.AsyncFunctionDef, ast.Await, ast.Yield, ast.YieldFrom, ast.Delete, ast.Raise)


def lint(path: Path) -> list[str]:
    tree = ast.parse(Path(path).read_text(encoding="utf-8"), filename=str(path))
    problems: list[str] = []
    allowed = set(BUILTINS)
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.module != "revenuescope.datagen.core" or node.level:
                problems.append(f"line {node.lineno}: import from {node.module!r} is not allowed")
            allowed |= {a.asname or a.name for a in node.names}
        elif isinstance(node, ast.FunctionDef):
            allowed.add(node.name)
            allowed |= {a.arg for a in node.args.args + node.args.kwonlyargs}
            if node.decorator_list:
                problems.append(f"line {node.lineno}: decorators are not allowed")
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                allowed |= {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
        elif isinstance(node, (ast.comprehension, ast.For)):
            allowed |= {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
    for node in ast.walk(tree):
        if isinstance(node, FORBIDDEN_NODES):
            problems.append(f"line {node.lineno}: {type(node).__name__} is not allowed")
        elif isinstance(node, ast.Name):
            if node.id.startswith("__") or (isinstance(node.ctx, ast.Load) and node.id not in allowed):
                problems.append(f"line {node.lineno}: name {node.id!r} is not allowed")
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("_") or node.attr not in METHODS:
                problems.append(f"line {node.lineno}: attribute {node.attr!r} is not allowed")
    return problems


def main(argv: list[str] | None = None) -> int:
    paths = [Path(p) for p in (argv if argv is not None else sys.argv[1:])]
    bad = 0
    for path in paths:
        problems = lint(path)
        print(f"{'OK  ' if not problems else 'FAIL'} {path}")
        for p in problems:
            print("     ", p)
        bad += bool(problems)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
