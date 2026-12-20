import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


import pytest  # noqa: E402

from revenuescope.runner import matched, spend  # noqa: E402


@pytest.fixture(autouse=True, scope="module")
def revenuescope_state(tmp_path_factory):
    """ADR-0007 A11: executions hold one machine-wide lock and spend from ledgers under the operator's state directory.
    Every test module gets a private state directory instead, so no test can touch ``~/.revenuescope`` (some tests run
    the real Stage 1 plan's profiles against simulated transports)."""
    state = tmp_path_factory.mktemp("revenuescope-state")
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(spend, "state_dir", lambda *, simulated: state)
        patch.setattr(matched, "state_dir", lambda *, simulated: state)
        yield state
