import os
import sys

import pytest

from openorigin.exceptions import PathNotFoundError, ScanError
from openorigin.scanner import scan_path
from openorigin.schemas import ArtifactKind, EntryType


def types(manifest):
    return {entry.path: entry.entry_type for entry in manifest.entries}


def test_scans_nested_directory(model_dir):
    manifest = scan_path(model_dir)
    assert manifest.kind == ArtifactKind.DIRECTORY
    assert [e.path for e in manifest.entries] == ["config.json", "nested/vocab.txt", "weights.bin"]
    assert manifest.file_count == 3
    assert manifest.total_size == 13 + 2000 + 4


def test_scans_single_file(model_dir):
    manifest = scan_path(model_dir / "config.json")
    assert manifest.kind == ArtifactKind.FILE
    assert [e.path for e in manifest.entries] == ["config.json"]


def test_empty_directory_has_no_entries(tmp_path):
    (tmp_path / "empty" / "sub").mkdir(parents=True)
    assert scan_path(tmp_path / "empty").entries == ()


def test_missing_path(tmp_path):
    with pytest.raises(PathNotFoundError):
        scan_path(tmp_path / "nope")


def test_skips_metadata_directories_and_excluded_files(model_dir):
    for name in (".git", ".openorigin"):
        (model_dir / name).mkdir()
        (model_dir / name / "x").write_text("x")
    (model_dir / "local.db").write_text("db")
    paths = types(scan_path(model_dir, exclude=[model_dir / "local.db"]))
    assert set(paths) == {"config.json", "nested/vocab.txt", "weights.bin"}


def test_internal_symlink_is_covered_and_not_followed(model_dir, symlink):
    symlink(model_dir / "nested", model_dir / "alias")
    symlink(model_dir, model_dir / "loop")
    found = types(scan_path(model_dir))
    assert found["alias"] == found["loop"] == EntryType.SYMLINK
    assert "alias/vocab.txt" not in found


def test_external_and_broken_symlinks_are_flagged(model_dir, tmp_path, symlink):
    secret = tmp_path / "secret.txt"
    secret.write_text("outside")
    symlink(secret, model_dir / "outside")
    symlink(tmp_path / "gone", model_dir / "broken")
    manifest = scan_path(model_dir)
    for name in ("outside", "broken"):
        assert types(manifest)[name] == EntryType.EXTERNAL_SYMLINK
    assert all(e.sha256 is None for e in manifest.unhashed)


def test_link_into_skipped_directory_is_not_covered(model_dir, symlink):
    (model_dir / ".git").mkdir()
    (model_dir / ".git" / "blob").write_text("x")
    symlink(model_dir / ".git" / "blob", model_dir / "link")
    assert types(scan_path(model_dir))["link"] == EntryType.EXTERNAL_SYMLINK


def test_unreadable_file_is_recorded(model_dir, unreadable):
    unreadable("weights.bin")
    assert types(scan_path(model_dir))["weights.bin"] == EntryType.UNREADABLE


@pytest.mark.skipif(
    os.name != "posix" or os.geteuid() == 0, reason="needs POSIX permissions and a non-root user"
)
def test_unreadable_directory_is_recorded(model_dir):
    (model_dir / "nested").chmod(0)
    try:
        assert types(scan_path(model_dir))["nested/"] == EntryType.UNREADABLE
    finally:
        (model_dir / "nested").chmod(0o755)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX only")
def test_fifo_is_noted_and_never_opened(model_dir):
    os.mkfifo(model_dir / "pipe")
    assert types(scan_path(model_dir))["pipe"] == EntryType.SPECIAL


@pytest.mark.skipif(sys.platform != "linux", reason="needs a filesystem accepting raw bytes")
def test_non_utf8_name_is_an_actionable_error(model_dir):
    with open(os.path.join(os.fsencode(model_dir), b"bad\xff"), "wb"):
        pass
    with pytest.raises(ScanError, match="UTF-8"):
        scan_path(model_dir)
