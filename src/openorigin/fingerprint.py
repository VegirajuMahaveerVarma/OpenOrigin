"""SHA-256 fingerprints and the canonical encoding that artifact digests are built on."""

from __future__ import annotations

import hashlib
import json
import os
import stat
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from openorigin.exceptions import ScanError
from openorigin.schemas import ArtifactKind, FileRecord

CHUNK_SIZE = 1024 * 1024
MANIFEST_FORMAT = "openorigin.manifest/v1"

# NOFOLLOW: never hash through a symlink swapped in after listing.
# NONBLOCK: never hang on a FIFO. BINARY: no newline translation on Windows.
_OPEN_FLAGS = os.O_RDONLY
for _flag in ("O_NOFOLLOW", "O_NONBLOCK", "O_BINARY"):
    _OPEN_FLAGS |= getattr(os, _flag, 0)


@dataclass(frozen=True)
class Fingerprint:
    sha256: str
    size: int


def fingerprint_file(path: str | os.PathLike[str], chunk_size: int = CHUNK_SIZE) -> Fingerprint:
    """Hash a regular file in fixed-size chunks.

    Raises ``OSError`` if the file cannot be read and ``ScanError`` if it is not a
    regular file or changes while being read.
    """
    descriptor = os.open(path, _OPEN_FLAGS)
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode):
            raise ScanError(f"Not a regular file: {path}")
        digest = hashlib.sha256()
        size = 0
        while chunk := os.read(descriptor, chunk_size):
            digest.update(chunk)
            size += len(chunk)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or (
        size != after.st_size
    ):
        raise ScanError(f"File changed while being hashed: {path}. Retry when writes finish.")
    return Fingerprint(sha256=digest.hexdigest(), size=size)


def canonical_json(value: Any) -> bytes:
    """Deterministic JSON: sorted keys, no whitespace, UTF-8, no NaN."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest_digest(kind: ArtifactKind, entries: Iterable[FileRecord]) -> str:
    """Digest identifying an artifact's content. Independent of its parent directory."""
    rows = [
        [e.path, e.entry_type.value, e.size, e.sha256, e.link_target]
        for e in sorted(entries, key=lambda entry: entry.path)
    ]
    return sha256_bytes(
        canonical_json({"format": MANIFEST_FORMAT, "kind": kind.value, "entries": rows})
    )
