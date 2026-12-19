import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import os  # noqa: E402
import tempfile  # noqa: E402

# ADR-0007 A10: executions hold one machine-wide lock; tests use a private lock file instead of the operator's.
os.environ.setdefault("REVENUESCOPE_EXECUTION_LOCK", str(Path(tempfile.mkdtemp(prefix="revenuescope-lock-")) / "execution.lock"))
