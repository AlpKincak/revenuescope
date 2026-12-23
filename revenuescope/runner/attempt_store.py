"""Immutable per-attempt files for offline replay and resume."""

import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from .private import private_dir
from .records import RAW_VALIDATOR


def write_immutable(destination: Path, payload: bytes) -> Path:
    """Publish bytes atomically, accepting an identical existing file. The file is created 0600 and any directory it
    needs 0700, whatever the umask (A12): stores and exports are restricted from the moment they exist."""
    private_dir(destination.parent)
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, destination)
        except FileExistsError:
            if destination.read_bytes() != payload:
                raise
    finally:
        if temporary is not None:
            temporary.unlink()
    return destination


class AttemptStore:
    def __init__(self, root: Path):
        self._root = root

    def _run_directory(self, run_id: str) -> Path:
        return self._root / hashlib.sha256(run_id.encode("utf-8")).hexdigest()

    def write(self, row: dict) -> Path:
        """Publish a complete record atomically, and refuse conflicting writes."""
        RAW_VALIDATOR.validate(row)
        directory = self._run_directory(row["run_id"])
        destination = directory / f'{row["attempt_index"]}.json'
        payload = (json.dumps(row, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
        return write_immutable(destination, payload)

    def attempts(self, run_id: str) -> list[dict]:
        """Read complete attempts in numeric order and verify their identity."""
        rows = []
        for path in self._run_directory(run_id).glob("*.json"):
            row = json.loads(path.read_bytes())
            RAW_VALIDATOR.validate(row)
            if row["run_id"] != run_id or path.name != f'{row["attempt_index"]}.json':
                raise ValueError(f"Attempt identity does not match its path: {path.name}")
            rows.append(row)
        return sorted(rows, key=lambda row: row["attempt_index"])


def next_attempt_index(attempts: list[dict], *, max_provider_retries: int) -> int | None:
    """Return a next index only for an unstarted run or a retryable provider failure."""
    if type(max_provider_retries) is not int or max_provider_retries < 0:
        raise ValueError("Retry allowance must be a nonnegative integer")
    for index, row in enumerate(attempts):
        if row["attempt_index"] != index:
            raise ValueError("Attempt history must be consecutive and ordered")
        if index < len(attempts) - 1 and row["status"] != "provider_error":
            raise ValueError("Attempt history includes a retry after a terminal result")
    if not attempts:
        return 0
    if attempts[-1]["status"] == "provider_error" and len(attempts) <= max_provider_retries:
        return len(attempts)
    return None
