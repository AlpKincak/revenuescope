"""Registry of stored experimental artifacts: categories, identifiers, settings, integrity hashes and provenance.

``results/registry.json`` is the single source of truth for what each ``results/<dir>/`` holds and how it may be
used. This module verifies that registry against the files on disk. It never modifies an artifact and never calls a
model. Standard library only, so the data tests can run it without the project environment.

Categories (see ``results/README.md``):

* ``headline``      matched protocol; the only batches eligible for headline model comparisons
* ``pilot``         pilot split; reported separately
* ``supplementary`` valid run with settings that deviate from the matched protocol; reported separately, never pooled
* ``incomplete``    ran under the matched protocol without scorable outputs or with conditions missing; status only
* ``diagnostic``    parameter probe outside the protocol; excluded from all results and comparisons
* ``smoke``         pipeline or provider check; excluded
* ``calibration``   pre-run check; excluded

Provenance rules checked here:

* Every stored file has a recorded SHA-256, and every raw output and score file is registered.
* A published file that differs from the original artifact must carry a ``redactions`` record naming the file, the
  field, the replacement text and the original's SHA-256. Redacted files are never presented as originals: they are
  listed as "redacted" and must contain the replacement marker; a marker without a record is an error.
* Files listed under ``withheld`` (artifacts deliberately kept out of the public repository) must not appear anywhere
  under ``results/``, matched by file name or by SHA-256.
* A stored ``extraction-audit.json`` must point at this batch's raw rows, and at its manifest: the stored bytes, the
  original bytes of a redacted manifest, or a recorded and recomputable canonical re-serialization.

CLI::

    python -m revenuescope.data.artifacts verify          # exit 1 on any problem
    python -m revenuescope.data.artifacts list-regrade    # "<dir> <category> <stored|none> <verbatim|redacted>"
    python -m revenuescope.data.artifacts status <dir>    # run-status summary from raw rows
    python -m revenuescope.data.artifacts inventory       # markdown inventory table
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

CATEGORIES = ("headline", "pilot", "supplementary", "incomplete", "diagnostic", "smoke", "calibration")
EXCLUDED_CATEGORIES = ("diagnostic", "smoke", "calibration")
COMPARABLE_CATEGORIES = ("headline", "pilot", "supplementary")
# The matched protocol every headline batch must share.
HEADLINE_PROTOCOL = {"max_output_tokens": 2048, "temperature": 0, "prompt_version": "v2"}
# ADR-0006 (D17): matched A/B/C batches carry a per-model protocol instead of the historical headline settings.
MATCHED_MODE = "matched-v1"
MATCHED_PROTOCOL = {
    "accounting_policy": "adr-0006-v1",
    "submission_policy": "adr-0005",
    "prompt_version": "v2",
}


def dataset_protocol(root: Path, dataset: str) -> dict | None:
    """Search policy and retrieval cap fixed for a dataset version (ADR-0006 for v0.1.1; ADR-0007 for v0.2)."""
    if dataset == "v0.1.1":
        return {"search_policy": "strict-and-v1", "max_retrieval_calls": 30}
    path = root / "datasets" / "v0.2" / "protocol.json"
    if dataset == "v0.2" and path.is_file():
        data = json.loads(path.read_text(encoding="utf-8"))
        return {"search_policy": data["search_policy"], "max_retrieval_calls": data["max_retrieval_calls"]}
    return None
# Every redaction replacement starts with this marker, so a redacted file can never pass as an original.
REDACTION_MARKER = "[redacted"
# Recomputable relations between a stored manifest and the manifest bytes an extraction audit was made from.
SERIALIZATIONS = {"json-sorted-compact-newline": lambda obj: json.dumps(obj, sort_keys=True) + "\n"}


def repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_registry(root: Path) -> dict:
    return json.loads((root / "results" / "registry.json").read_text(encoding="utf-8"))


def _raw_rows(batch_dir: Path) -> list[dict]:
    with (batch_dir / "raw" / "raw.jsonl").open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def stored_as(entry: dict) -> str:
    return "redacted" if entry.get("redactions") else "verbatim"


def _check_provenance(tag: str, d: Path, b: dict, manifest_bytes: bytes, errors: list[str]) -> None:
    files = b.get("files", {})
    redactions = b.get("redactions", [])
    redacted_files = {r.get("file") for r in redactions}
    for r in redactions:
        rel, field, repl = r.get("file"), r.get("field"), r.get("replacement", "")
        if rel not in files:
            errors.append(f"{tag}: redaction names {rel!r}, which has no recorded hash")
            continue
        if not repl.startswith(REDACTION_MARKER):
            errors.append(f"{tag}: redaction replacement must start with {REDACTION_MARKER!r}")
        if not r.get("reason"):
            errors.append(f"{tag}: redaction of {rel} must state a reason")
        p = d / rel
        if p.is_file():
            if sha256(p) == r.get("original_sha256"):
                errors.append(f"{tag}: {rel} is recorded as redacted but matches the original hash")
            try:
                if json.loads(p.read_bytes()).get(field) != repl:
                    errors.append(f"{tag}: {rel} field {field!r} does not hold the recorded replacement")
            except (ValueError, AttributeError):
                errors.append(f"{tag}: {rel} is recorded as redacted JSON but cannot be parsed")
    for rel in files:
        p = d / rel
        if p.is_file() and rel not in redacted_files and REDACTION_MARKER.encode() in p.read_bytes():
            errors.append(f"{tag}: {rel} contains a redaction marker but the registry records no redaction")
    audit_path = d / "extraction-audit.json"
    if not audit_path.is_file():
        return
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit.get("source_jsonl_sha256") != sha256(d / "raw" / "raw.jsonl"):
        errors.append(f"{tag}: extraction-audit.json was not made from this raw.jsonl")
    audited = audit.get("source_manifest_sha256")
    manifest_redaction = next((r for r in redactions if r.get("file") == "raw/manifest.json"), None)
    relation = b.get("audited_manifest")
    if manifest_redaction is not None:
        expected = manifest_redaction.get("original_sha256")
    elif relation is not None:
        form = SERIALIZATIONS.get(relation.get("serialization"))
        if form is None:
            errors.append(f"{tag}: unknown audited_manifest serialization {relation.get('serialization')!r}")
            return
        expected = hashlib.sha256(form(json.loads(manifest_bytes)).encode("utf-8")).hexdigest()
        if relation.get("sha256") != expected:
            errors.append(f"{tag}: audited_manifest.sha256 does not equal the recomputed re-serialization")
    else:
        expected = hashlib.sha256(manifest_bytes).hexdigest()
    if audited != expected:
        errors.append(f"{tag}: extraction-audit.json source_manifest_sha256 does not match the manifest provenance")


def _profile_sha(profile: dict) -> str:
    body = {k: v for k, v in profile.items() if k != "sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def _check_matched(tag: str, d: Path, b: dict, manifest: dict, rows: list[dict], errors: list[str], root: Path) -> None:
    """ADR-0006 D17: one protocol per model across A, B and C; transcripts hash-linked to their raw rows."""
    for key, value in MATCHED_PROTOCOL.items():
        if manifest.get(key) != value:
            errors.append(f"{tag}: matched batches require {key}={value!r}")
    dataset = manifest.get("dataset", "v0.1.1")
    fixed = dataset_protocol(root, dataset) or {"search_policy": None, "max_retrieval_calls": None}
    if fixed["search_policy"] is None:
        errors.append(f"{tag}: unknown dataset protocol {dataset!r}")
    cap = fixed["max_retrieval_calls"]
    if cap is not None and manifest.get("limits") != {"max_retrieval_calls": cap, "max_submissions": 3, "max_turns": cap + 10}:
        errors.append(f"{tag}: limits differ from the {dataset} protocol")
    if (manifest.get("search_policy") or {}).get("policy_id") != fixed["search_policy"]:
        errors.append(f"{tag}: {dataset} batches require the {fixed['search_policy']} search policy")
    profiles = manifest.get("profiles") or {}
    for model in manifest.get("model_ids", []):
        profile = profiles.get(model)
        if not profile or profile.get("sha256") != _profile_sha(profile) or profile.get("model_id") != model:
            errors.append(f"{tag}: inference profile for {model} is missing or its hash does not match")
    expected = {"mode": MATCHED_MODE, "search_policy": fixed["search_policy"], "max_retrieval_calls": cap,
                "repetitions": manifest.get("repetitions"),
                "profiles": {m: (profiles.get(m) or {}).get("sha256") for m in manifest.get("model_ids", [])}}
    if dataset != "v0.1.1":
        expected["dataset"] = dataset
    if b.get("protocol") != expected:
        errors.append(f"{tag}: registry protocol does not match the manifest's matched protocol")
    # D10: at most one infrastructure re-attempt per cell; model outcomes are never re-attempted.
    receipt_path = d / "raw" / "receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8")) if receipt_path.is_file() else {}
    retried_missing = {r for r, v in (receipt.get("retried") or {}).items() if v.get("original") == "missing"}
    attempts_by_run: dict[str, list[dict]] = {}
    for row in rows:
        attempts_by_run.setdefault(row["run_id"], []).append(row)
    for run_id, attempts in sorted(attempts_by_run.items()):
        attempts.sort(key=lambda r: r["attempt_index"])
        indexes = [a["attempt_index"] for a in attempts]
        if indexes not in ([0], [0, 1], [1]):
            errors.append(f"{tag}: {run_id} has attempts {indexes}; at most one re-attempt is allowed")
        if indexes == [1] and run_id not in retried_missing:
            errors.append(f"{tag}: {run_id} has a re-attempt without an original attempt or a recorded missing cell")
        if any(a["status"] not in ("provider_error", "harness_error") for a in attempts[:-1]):
            errors.append(f"{tag}: {run_id} was re-attempted after a model outcome")
    transcripts = d / "raw" / "transcripts.jsonl"
    if not transcripts.is_file():
        errors.append(f"{tag}: matched batches must store raw/transcripts.jsonl")
        return
    lines = [json.loads(line) for line in transcripts.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_attempt = {(t.get("run_id"), t.get("attempt_index")): t for t in lines}
    if len(lines) != len(rows) or len(by_attempt) != len(rows):
        errors.append(f"{tag}: transcripts must match raw rows one to one")
    for row in rows:
        t = by_attempt.get((row["run_id"], row["attempt_index"]))
        canonical = json.dumps(row, sort_keys=True, ensure_ascii=False, allow_nan=False)
        if t is None or t.get("raw_row_sha256") != hashlib.sha256(canonical.encode("utf-8")).hexdigest():
            errors.append(f"{tag}: transcript for {row['run_id']} attempt {row['attempt_index']} is missing or not linked")
            continue
        if t.get("inference_profile_sha256") != (profiles.get(row["model_id"]) or {}).get("sha256"):
            errors.append(f"{tag}: {row['run_id']} ran with a profile other than its model's protocol profile")


def verify(root: Path) -> list[str]:
    """Return every problem found; an empty list means the registry matches the files exactly."""
    errors: list[str] = []
    reg = load_registry(root)
    results = root / "results"
    batches = reg.get("batches", [])
    other = reg.get("other_entries", [])
    names = [b["dir"] for b in batches] + [o["dir"] for o in other]
    for dup in sorted({n for n in names if names.count(n) > 1}):
        errors.append(f"{dup}: registered more than once")

    # Completeness: every directory under results/ is registered, and every stored batch is a registered batch.
    on_disk = sorted(p.name for p in results.iterdir() if p.is_dir())
    for name in on_disk:
        if name not in names:
            errors.append(f"{name}: directory under results/ is not in results/registry.json")
    batch_names = {b["dir"] for b in batches}
    for manifest in sorted(results.glob("*/raw/manifest.json")):
        if manifest.parent.parent.name not in batch_names:
            errors.append(f"{manifest.parent.parent.name}: has raw/manifest.json but is not registered as a batch")
    # Withheld artifacts stay out of the repository, whatever they are renamed to.
    withheld = reg.get("withheld", [])
    for w in withheld:
        if not (w.get("name") and w.get("sha256") and w.get("bytes") and w.get("reason")):
            errors.append(f"withheld entry {w.get('name')!r} needs name, sha256, bytes and reason")
    for p in sorted(results.rglob("*")):
        if not p.is_file():
            continue
        for w in withheld:
            if p.name == w.get("name") or (p.stat().st_size == w.get("bytes") and sha256(p) == w.get("sha256")):
                errors.append(f"{p.relative_to(results).as_posix()}: is the withheld artifact {w.get('name')!r} "
                              f"and must not be stored in this repository ({w.get('reason')})")
    for o in other:
        if not (results / o["dir"]).is_dir():
            errors.append(f"{o['dir']}: registered but missing on disk")
        if o.get("category") and o["category"] not in CATEGORIES:
            errors.append(f"{o['dir']}: unknown category {o['category']!r}")

    for b in batches:
        d = results / b["dir"]
        tag = b["dir"]
        if not d.is_dir():
            errors.append(f"{tag}: registered but missing on disk")
            continue
        cat = b.get("category")
        if cat not in CATEGORIES:
            errors.append(f"{tag}: unknown category {cat!r}")
        # Integrity: every registered file exists with the recorded SHA-256, and raw outputs are registered.
        files = b.get("files", {})
        for required in ("raw/raw.jsonl", "raw/manifest.json"):
            if required not in files:
                errors.append(f"{tag}: {required} has no recorded hash")
        for rel, digest in files.items():
            p = d / rel
            if not p.is_file():
                errors.append(f"{tag}: {rel} is missing")
            elif sha256(p) != digest:
                errors.append(f"{tag}: {rel} SHA-256 differs from the registry (artifact changed)")
        for p in sorted(d.rglob("*")):
            rel = p.relative_to(d).as_posix()
            if p.is_file() and (rel.startswith("raw/") or rel in ("scores.jsonl", "extraction-audit.json")) \
                    and rel not in files:
                errors.append(f"{tag}: {rel} exists but has no recorded hash")
        if (d / "scores.jsonl").is_file() != bool(b.get("stored_scores")):
            errors.append(f"{tag}: stored_scores={b.get('stored_scores')} disagrees with scores.jsonl on disk")
        try:
            manifest_bytes = (d / "raw" / "manifest.json").read_bytes()
            manifest = json.loads(manifest_bytes)
            rows = _raw_rows(d)
        except (OSError, ValueError) as exc:
            errors.append(f"{tag}: cannot read raw artifacts ({exc})")
            continue
        # Identifiers and configuration: registry, manifest and raw rows must agree.
        checks = {
            "batch_id": (b.get("batch_id"), manifest.get("batch_id")),
            "dataset_version": (b.get("dataset_version"), manifest.get("dataset_version")),
            "split": (b.get("split"), manifest.get("split")),
            "max_output_tokens": (b.get("max_output_tokens"), (manifest.get("limits") or {}).get("max_output_tokens")),
            "temperature": (b.get("temperature"), (manifest.get("execution") or {}).get("temperature")),
            "prompt_version": (b.get("prompt_version"), manifest.get("prompt_version")),
            "excluded_from_results": (b.get("excluded_from_results"), manifest.get("excluded_from_results")),
            "models": (sorted(b.get("models", [])), sorted(manifest.get("model_ids", []))),
            "models in raw rows": (sorted(b.get("models", [])), sorted({r.get("model_id") for r in rows})),
            "batch_id in raw rows": ([b.get("batch_id")], sorted({r.get("batch_id") for r in rows})),
            "conditions": (sorted(b.get("conditions", [])), sorted({r.get("condition") for r in rows})),
            "rows": (b.get("rows"), len(rows)),
        }
        matched = manifest.get("mode") == MATCHED_MODE
        if not matched:   # matched batches may hold infrastructure re-attempts beyond their planned cells (D10)
            checks["planned cells"] = (b.get("rows"), len(manifest.get("planned_cells", [])))
        elif len({(r["task_id"], r["model_id"], r["condition"], r["repeat_index"]) for r in rows}) > len(manifest.get("planned_cells", [])):
            errors.append(f"{tag}: raw rows cover cells outside the plan")
        for what, (want, got) in checks.items():
            if want != got:
                errors.append(f"{tag}: {what} is {got!r} on disk but {want!r} in the registry")
        # Category rules: excluded work stays excluded; headline batches share one protocol.
        if cat in EXCLUDED_CATEGORIES and manifest.get("excluded_from_results") is not True:
            errors.append(f"{tag}: category {cat} requires excluded_from_results=true in the manifest")
        if cat == "headline":
            if manifest.get("excluded_from_results") is not False:
                errors.append(f"{tag}: a headline batch cannot be excluded from results")
            for k, v in ({} if matched else HEADLINE_PROTOCOL).items():
                if b.get(k) != v:
                    errors.append(f"{tag}: headline batches require {k}={v!r}")
        if cat == "supplementary" and not b.get("deviations"):
            errors.append(f"{tag}: a supplementary batch must list its deviations from the matched protocol")
        if cat == "incomplete" and not b.get("reason"):
            errors.append(f"{tag}: an incomplete batch must state why")
        if matched:
            _check_matched(tag, d, b, manifest, rows, errors, root)
        _check_provenance(tag, d, b, manifest_bytes, errors)
    return errors


def regrade_list(root: Path) -> list[tuple[str, str, bool, str]]:
    return [(b["dir"], b["category"], bool(b.get("stored_scores")), stored_as(b))
            for b in load_registry(root).get("batches", []) if b.get("regrade", True)]


def status(batch_dir: Path) -> str:
    rows = _raw_rows(batch_dir)
    counts = Counter(r.get("status") for r in rows)
    return f"{len(rows)} runs: " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items(), key=lambda kv: str(kv[0])))


def inventory(root: Path) -> str:
    reg = load_registry(root)
    lines = ["| directory | category | model(s) | split | conditions | runs | max output tokens | temperature | "
             "dataset | Valkyrie run | stored as | in headline comparisons |", "|" + "---|" * 12]
    for b in reg["batches"]:
        temp = "provider default" if b.get("temperature") is None else b["temperature"]
        state = "manifest redacted" if stored_as(b) == "redacted" else "verbatim"
        lines.append(
            f"| `{b['dir']}` | {b['category']} | {', '.join(b['models'])} | {b['split']} | "
            f"{'/'.join(b['conditions'])} | {b['rows']} | {b['max_output_tokens']} | {temp} | "
            f"v{b['dataset_version']} | `{(b.get('valkyrie_run_id') or '—')[:8]}` | {state} | "
            f"{'yes' if b['category'] == 'headline' else 'no'} |")
    lines.append("")
    lines.append("| directory | category | contents |")
    lines.append("|---|---|---|")
    for o in reg.get("other_entries", []):
        lines.append(f"| `{o['dir']}` | {o.get('category') or '—'} | {o['note']} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("verify", "list-regrade", "status", "inventory"))
    ap.add_argument("batch_dir", nargs="?")
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = args.root or repo_root()
    if args.command == "verify":
        errors = verify(root)
        reg = load_registry(root)
        for b in reg["batches"]:
            print(f"{b['category']:13s} {b['dir']:40s} {stored_as(b):9s} {', '.join(b['models'])}")
        for o in reg.get("other_entries", []):
            print(f"{(o.get('category') or 'no-model'):13s} {o['dir']:40s} (no raw outputs stored)")
        for e in errors:
            print("ERROR", e)
        print(f"{len(reg['batches'])} batches and {len(reg.get('other_entries', []))} other entries; "
              f"{'all hashes, identifiers, categories and provenance links verified' if not errors else f'{len(errors)} problem(s)'}")
        return 1 if errors else 0
    if args.command == "list-regrade":
        for d, cat, stored, state in regrade_list(root):
            print(d, cat, "stored" if stored else "none", state)
        return 0
    if args.command == "status":
        if not args.batch_dir:
            ap.error("status needs a batch directory")
        print(status(Path(args.batch_dir)))
        return 0
    print(inventory(root), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
