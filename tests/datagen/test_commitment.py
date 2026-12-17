"""The public commitment record holds aggregates only: no world name, record ID, objective, key or seed."""

import hashlib
import json
import re
from pathlib import Path

from revenuescope.datagen import checks
from revenuescope.datagen.build import build_world, write_index
from revenuescope.datagen.commitment import record
from revenuescope.diagnostics.reachability import acceptance_v2

ROOT = Path(__file__).resolve().parents[2]
CORES = ROOT / "authoring" / "v02" / "cores"


def test_commitment_record_reveals_nothing_but_aggregates(tmp_path):
    plan = [("dev_brookline.py", "heldout", "secret-seed-one"), ("dev_pinemoor.py", "pilot", "secret-seed-two")]
    for core, split, seed in plan:
        build_world({"core": str(CORES / core), "seed": seed, "split": split, "background_records": 150}, Path("/"),
                    tmp_path)
    write_index(tmp_path)
    text = record(tmp_path, checks.check_root(tmp_path), acceptance_v2(tmp_path), "0" * 40)
    assert hashlib.sha256((tmp_path / "index.json").read_bytes()).hexdigest() in text
    assert "**Evaluation:** 1 worlds, 3 tasks" in text and "**Calibration:** 1 worlds, 3 tasks" in text
    for env in json.loads((tmp_path / "index.json").read_text())["environments"]:
        assert env["environment_id"] not in text
        world = tmp_path / "data" / env["split"] / env["environment_id"]
        for path in (world / "visible").glob("*.jsonl"):
            for line in path.read_text().splitlines()[:50]:
                assert json.loads(line)["record_id"] not in text
        for task in (world / "visible" / "tasks").glob("*.json"):
            assert json.loads(task.read_text())["objective"][:40] not in text
    for word in ("secret-seed", "brookline", "pinemoor", "Brookline", "Pinemoor"):
        assert word not in text
    assert not re.search(r"\b(crm|slack|finance):", text) and not re.search(r"\b[DE]\d{3}\b", text)


def test_core_lint_refuses_code_and_build_refuses_unlinted_cores(tmp_path):
    from revenuescope.datagen.build import load_core
    from revenuescope.datagen.lint import lint
    for core in sorted(CORES.glob("*.py")):
        assert lint(core) == [], core
    evil = tmp_path / "evil.py"
    evil.write_text("import os\nfrom revenuescope.datagen.core import Core\nos.system('true')\nX = open('f')\n"
                    "Y = Core.__dict__\n")
    problems = lint(evil)
    assert any("Import" in p for p in problems) and any("open" in p for p in problems)
    assert any("__dict__" in p for p in problems)
    import pytest
    with pytest.raises(SystemExit, match="core lint"):
        load_core(evil)
