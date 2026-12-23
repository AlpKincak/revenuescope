"""Owner-only creation of restricted execution artifacts (ADR-0007 A12).

Stores, exports, ledgers, Stage 1 reports and restricted verification outputs are created owner-only from the moment
they exist, whatever the process umask: directories 0700, files 0600. A umask can only remove permission bits, so the
modes are passed at creation and then set exactly. Directories that already exist (for example an output root the
operator chose) are left as they are; everything created inside them by this code is private.
"""

import os
from pathlib import Path
from tempfile import NamedTemporaryFile

DIRECTORY_MODE = 0o700
FILE_MODE = 0o600


def private_dir(path: Path) -> Path:
    """Create ``path`` and any missing parents as owner-only directories."""
    path = Path(path)
    missing = []
    current = path
    while not current.exists():
        missing.append(current)
        current = current.parent
    for directory in reversed(missing):
        try:
            directory.mkdir(mode=DIRECTORY_MODE)
        except FileExistsError:
            continue
        os.chmod(directory, DIRECTORY_MODE)
    return path


def _publish(destination: Path, payload: bytes, publish) -> Path:
    """Write a complete, durable, owner-only temporary file (created 0600), then publish it in one step. A failure
    leaves no partial destination and no temporary file."""
    destination = Path(destination)
    private_dir(destination.parent)
    temporary = None
    try:
        with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        publish(temporary, destination)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return destination


def write_private(destination: Path, payload: bytes) -> Path:
    """Atomically replace ``destination`` with owner-only bytes."""
    return _publish(destination, payload, os.replace)


def create_private(destination: Path, payload: bytes) -> Path:
    """Create ``destination`` once, complete and owner-only; refuse if it exists (``FileExistsError``)."""
    return _publish(destination, payload, os.link)


def open_private(path: Path, mode: str = "a+"):
    """Open ``path`` for appending (and reading), creating it owner-only if it does not exist."""
    path = Path(path)
    private_dir(path.parent)
    flags = os.O_CREAT | os.O_APPEND | (os.O_RDWR if "+" in mode else os.O_WRONLY)
    return os.fdopen(os.open(path, flags, FILE_MODE), mode, encoding="utf-8")
