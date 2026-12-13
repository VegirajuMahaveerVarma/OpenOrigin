import hashlib
import os
import tracemalloc

import pytest

from openorigin.exceptions import ScanError
from openorigin.fingerprint import canonical_json, fingerprint_file, manifest_digest
from openorigin.schemas import ArtifactKind, EntryType, FileRecord


@pytest.mark.parametrize("data", [b"", b"abc", os.urandom(3 * 1024 + 7)])
def test_matches_hashlib(tmp_path, data):
    path = tmp_path / "f"
    path.write_bytes(data)
    result = fingerprint_file(path, chunk_size=1024)
    assert (result.sha256, result.size) == (hashlib.sha256(data).hexdigest(), len(data))


def test_large_file_is_streamed(tmp_path):
    path = tmp_path / "big.bin"
    block = b"x" * (1024 * 1024)
    expected = hashlib.sha256()
    with path.open("wb") as handle:
        for _ in range(64):
            handle.write(block)
            expected.update(block)
    tracemalloc.start()
    result = fingerprint_file(path)
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert result.sha256 == expected.hexdigest()
    assert peak < 8 * 1024 * 1024


def test_missing_file_raises_oserror(tmp_path):
    with pytest.raises(FileNotFoundError):
        fingerprint_file(tmp_path / "nope")


def test_file_changing_during_hashing_is_rejected(tmp_path, monkeypatch):
    path = tmp_path / "f"
    path.write_bytes(b"a" * 100)
    real_read = os.read

    def read_and_append(descriptor, size):
        chunk = real_read(descriptor, size)
        if chunk:
            monkeypatch.setattr(os, "read", real_read)
            with path.open("ab") as handle:
                handle.write(b"more")
        return chunk

    monkeypatch.setattr(os, "read", read_and_append)
    with pytest.raises(ScanError, match="changed"):
        fingerprint_file(path, chunk_size=10)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX only")
def test_fifo_is_rejected_without_blocking(tmp_path):
    os.mkfifo(tmp_path / "pipe")
    with pytest.raises(ScanError, match="regular"):
        fingerprint_file(tmp_path / "pipe")


def test_canonical_json_ignores_key_order():
    assert canonical_json({"b": 1, "a": 2}) == canonical_json({"a": 2, "b": 1})


def test_manifest_digest_is_order_independent_and_content_sensitive():
    a = FileRecord(path="a", entry_type=EntryType.FILE, size=1, sha256="1" * 64)
    b = FileRecord(path="b", entry_type=EntryType.FILE, size=1, sha256="2" * 64)
    kind = ArtifactKind.DIRECTORY
    assert manifest_digest(kind, [a, b]) == manifest_digest(kind, [b, a])
    assert manifest_digest(kind, [a]) != manifest_digest(kind, [b])
    assert manifest_digest(kind, [a]) != manifest_digest(ArtifactKind.FILE, [a])
