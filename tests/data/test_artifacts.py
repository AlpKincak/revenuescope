"""The results registry must match the stored artifacts exactly, and its category and provenance rules must hold."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from revenuescope.data import artifacts

ROOT = Path(__file__).resolve().parents[2]
SMALL = "vercel-gpt5mini-helix-smoke"  # one-row verbatim smoke batch, cheap to copy
REDACTED = "helix-v2-8192-diagnostic-glm54"  # one-row batch with a redacted manifest and a stored audit


def _mini_root(tmp_path: Path, name: str = SMALL, **overrides) -> Path:
    """A results/ tree holding one registered batch, copied from the real repository."""
    reg = artifacts.load_registry(ROOT)
    entry = {**next(b for b in reg["batches"] if b["dir"] == name), **overrides}
    (tmp_path / "results").mkdir(parents=True)
    shutil.copytree(ROOT / "results" / name, tmp_path / "results" / name)
    _write(tmp_path, {**reg, "batches": [entry], "other_entries": []})
    return tmp_path


def _write(root: Path, reg: dict) -> None:
    (root / "results" / "registry.json").write_text(json.dumps(reg), encoding="utf-8")


def _entry(root: Path) -> dict:
    return artifacts.load_registry(root)["batches"][0]


def test_repository_registry_matches_every_stored_artifact():
    assert artifacts.verify(ROOT) == []


def test_mini_copies_verify(tmp_path):
    assert artifacts.verify(_mini_root(tmp_path / "a")) == []
    assert artifacts.verify(_mini_root(tmp_path / "b", REDACTED)) == []


def test_changed_raw_output_is_detected(tmp_path):
    root = _mini_root(tmp_path)
    raw = root / "results" / SMALL / "raw" / "raw.jsonl"
    raw.write_bytes(raw.read_bytes().replace(b'"completed"', b'"invalid_output"', 1))
    assert any("raw/raw.jsonl SHA-256 differs" in e for e in artifacts.verify(root))


def test_unregistered_batch_is_detected(tmp_path):
    root = _mini_root(tmp_path)
    shutil.copytree(root / "results" / SMALL, root / "results" / "stray-batch")
    errors = artifacts.verify(root)
    assert any(e.startswith("stray-batch: directory under results/ is not in") for e in errors)
    assert any(e.startswith("stray-batch: has raw/manifest.json but is not registered") for e in errors)


def test_unhashed_file_in_a_batch_is_detected(tmp_path):
    root = _mini_root(tmp_path)
    (root / "results" / SMALL / "raw" / "extra.jsonl").write_text("{}\n", encoding="utf-8")
    assert any("raw/extra.jsonl exists but has no recorded hash" in e for e in artifacts.verify(root))


def test_excluded_run_cannot_be_promoted_to_headline(tmp_path):
    errors = artifacts.verify(_mini_root(tmp_path, category="headline"))
    assert any("headline batch cannot be excluded" in e for e in errors)
    assert any("headline batches require max_output_tokens=2048" in e for e in errors)


def test_supplementary_requires_deviations(tmp_path):
    root = _mini_root(tmp_path, category="supplementary")
    assert any("must list its deviations" in e for e in artifacts.verify(root))


def test_registry_identifier_mismatch_is_detected(tmp_path):
    root = _mini_root(tmp_path, models=["deepseek-ai/DeepSeek-V4.1-Flash"])
    assert any("models in raw rows" in e for e in artifacts.verify(root))


def test_only_matched_protocol_batches_are_headline():
    for b in artifacts.load_registry(ROOT)["batches"]:
        if b["category"] == "headline":
            assert (b["max_output_tokens"], b["temperature"], b["prompt_version"]) == (2048, 0, "v2")
            assert b["excluded_from_results"] is False
        if b["category"] in artifacts.EXCLUDED_CATEGORIES:
            assert b["excluded_from_results"] is True
    rows = [line for line in artifacts.inventory(ROOT).splitlines() if line.endswith("| yes |")]
    assert rows and all("| headline |" in line for line in rows)


def test_redacted_artifacts_are_labelled_and_never_claim_to_be_originals():
    redacted = [b for b in artifacts.load_registry(ROOT)["batches"] if b.get("redactions")]
    assert redacted
    inventory = artifacts.inventory(ROOT)
    for b in redacted:
        assert artifacts.stored_as(b) == "redacted"
        assert f"| `{b['dir']}` |" in inventory and "manifest redacted" in inventory.split(f"| `{b['dir']}` |")[1].split("\n")[0]
        for r in b["redactions"]:
            path = ROOT / "results" / b["dir"] / r["file"]
            assert hashlib.sha256(path.read_bytes()).hexdigest() != r["original_sha256"]
            assert json.loads(path.read_bytes())[r["field"]] == r["replacement"]


def test_unrecorded_redaction_is_detected(tmp_path):
    root = _mini_root(tmp_path)
    manifest = root / "results" / SMALL / "raw" / "manifest.json"
    original = json.loads(manifest.read_bytes())["provider_endpoint"]
    manifest.write_bytes(manifest.read_bytes().replace(original.encode(), b"[redacted: test]"))
    entry = _entry(root)
    entry["files"]["raw/manifest.json"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    _write(root, {**artifacts.load_registry(root), "batches": [entry]})
    assert any("contains a redaction marker but the registry records no redaction" in e
               for e in artifacts.verify(root))


def test_redaction_record_must_name_the_audited_original(tmp_path):
    root = _mini_root(tmp_path, REDACTED)
    entry = _entry(root)
    entry["redactions"][0]["original_sha256"] = "0" * 64
    _write(root, {**artifacts.load_registry(root), "batches": [entry]})
    assert any("source_manifest_sha256 does not match the manifest provenance" in e for e in artifacts.verify(root))


def test_redacted_manifest_cannot_be_registered_as_verbatim(tmp_path):
    root = _mini_root(tmp_path, REDACTED)
    entry = _entry(root)
    entry.pop("redactions")
    _write(root, {**artifacts.load_registry(root), "batches": [entry]})
    errors = artifacts.verify(root)
    assert any("contains a redaction marker but the registry records no redaction" in e for e in errors)
    assert any("source_manifest_sha256 does not match the manifest provenance" in e for e in errors)


def test_withheld_artifact_is_rejected_by_name_or_content(tmp_path):
    reg = artifacts.load_registry(ROOT)
    assert [w["name"] for w in reg["withheld"]] == ["vercel-gateway-free-credit-models.csv"]
    root = _mini_root(tmp_path / "a")
    fake = {"name": "withheld.csv", "sha256": hashlib.sha256(b"price,list\n").hexdigest(), "bytes": 11,
            "reason": "third-party"}
    _write(root, {**artifacts.load_registry(root), "withheld": [fake]})
    assert artifacts.verify(root) == []
    (root / "results" / SMALL / "renamed.txt").write_bytes(b"price,list\n")
    assert any("renamed.txt: is the withheld artifact" in e for e in artifacts.verify(root))
    root = _mini_root(tmp_path / "b")
    _write(root, {**artifacts.load_registry(root), "withheld": [fake]})
    (root / "results" / "withheld.csv").write_text("other content", encoding="utf-8")
    assert any("withheld.csv: is the withheld artifact" in e for e in artifacts.verify(root))


def test_audited_manifest_link_is_recomputed():
    pilot = next(b for b in artifacts.load_registry(ROOT)["batches"] if b["dir"] == "adr0005-pilot-18")
    relation = pilot["audited_manifest"]
    manifest = json.loads((ROOT / "results" / pilot["dir"] / "raw" / "manifest.json").read_bytes())
    form = artifacts.SERIALIZATIONS[relation["serialization"]]
    assert hashlib.sha256(form(manifest).encode()).hexdigest() == relation["sha256"]
    audit = json.loads((ROOT / "results" / pilot["dir"] / "extraction-audit.json").read_bytes())
    assert audit["source_manifest_sha256"] == relation["sha256"]
