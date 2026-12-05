"""Every built environment passes shape + semantic validation and solver agreement."""

import pytest

from revenuescope.data import io
from revenuescope.data.validate import validate_env

ENV_DIRS = io.discover_env_dirs()


@pytest.mark.parametrize("env_dir", ENV_DIRS, ids=[p.name for p in ENV_DIRS])
def test_env_valid(env_dir):
    assert validate_env(env_dir) == []


def test_splits_disjoint():
    seen = {}
    for env_dir in ENV_DIRS:
        m = io.read_json(env_dir / "manifest.json")
        assert m["environment_id"] not in seen
        seen[m["environment_id"]] = m["split"]
        assert m["environment_id"].startswith(m["split"] + "_")
