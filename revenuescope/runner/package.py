"""The runtime dependency closure of a packaged runner, and the runner identity derived from it (ADR-0007 A9).

A Valkyrie bundle must carry every ``revenuescope`` module its entry point imports, directly or transitively, plus the
data files those modules read through ``importlib.resources``. A hand-written module list went stale twice (A8 found
``encoding`` missing; A8 itself added ``spend``), so the closure is computed from the import statements instead, and
an isolated packaging test executes the generated entry point with no access to the checkout.

``runner_identity`` hashes exactly the files of the closure (path and bytes). Matched manifests, transcripts and
approved evaluation plans record it, so an attempt can be bound to the code that produced it.
"""

import ast
import hashlib
from functools import lru_cache
from pathlib import Path

PACKAGE_ROOT = Path(__file__).resolve().parents[2]          # the directory that contains ``revenuescope/``
# Data files read through importlib.resources, by the module that reads them.
DATA_FILES = {
    "revenuescope/runner/records.py": ("revenuescope/runner/raw-run.schema.json",),
    "revenuescope/runner/tools.py": ("revenuescope/runner/raw-run.schema.json",),
}
MATCHED_ENTRY = "revenuescope.runner.matched_agent"     # the code that produces an attempt (bundled and local)
BATCH_ENTRY = "revenuescope.runner.matched"               # the local batch runner: schedule, guard binding, export


def _module_path(name: str) -> Path | None:
    base = PACKAGE_ROOT.joinpath(*name.split("."))
    if base.with_suffix(".py").is_file():
        return base.with_suffix(".py")
    if (base / "__init__.py").is_file():
        return base / "__init__.py"
    return None


def _package_of(path: Path) -> str:
    rel = path.relative_to(PACKAGE_ROOT).with_suffix("")
    parts = list(rel.parts)
    return ".".join(parts[:-1]) if parts[-1] != "__init__" else ".".join(parts[:-1])


def _imports(path: Path) -> set[str]:
    """Fully qualified ``revenuescope`` modules imported by one file (module and submodule candidates)."""
    found = set()
    package = _package_of(path)
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), filename=str(path))):
        if isinstance(node, ast.Import):
            found |= {alias.name for alias in node.names if alias.name.split(".")[0] == "revenuescope"}
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                base = package.split(".")
                base = base[: len(base) - (node.level - 1)] if node.level > 1 else base
                module = ".".join(base + ([node.module] if node.module else []))
            else:
                module = node.module or ""
            if module.split(".")[0] != "revenuescope":
                continue
            found.add(module)
            found |= {f"{module}.{alias.name}" for alias in node.names}     # ``from . import x`` may name a module
    return found


def closure(*entries: str) -> list[str]:
    """Repository-relative paths of every file the entry modules need at run time, including package __init__ files
    and data files, sorted."""
    files: set[str] = set()
    pending = list(entries)
    seen: set[str] = set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        path = _module_path(name)
        if path is None:
            continue
        rel = path.relative_to(PACKAGE_ROOT).as_posix()
        files.add(rel)
        files.update(DATA_FILES.get(rel, ()))
        parts = name.split(".")
        for i in range(1, len(parts)):                       # every enclosing package's __init__
            init = _module_path(".".join(parts[:i]))
            if init is not None:
                files.add(init.relative_to(PACKAGE_ROOT).as_posix())
        pending.extend(_imports(path))
    return sorted(files)


@lru_cache(maxsize=None)
def runner_identity(entry: str = MATCHED_ENTRY) -> str:
    """SHA-256 over the closure's paths and bytes: the identity of the runner that produced an attempt."""
    digest = hashlib.sha256()
    for rel in closure(entry):
        digest.update(rel.encode("utf-8") + b"\0" + (PACKAGE_ROOT / rel).read_bytes() + b"\0")
    return digest.hexdigest()
