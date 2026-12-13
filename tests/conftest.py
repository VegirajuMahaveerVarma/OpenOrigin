"""Shared fixtures. Every test gets its own directory and database."""

from pathlib import Path

import pytest

from openorigin import OpenOrigin


@pytest.fixture(autouse=True)
def isolated(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENORIGIN_DB", raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def origin(tmp_path: Path) -> OpenOrigin:
    return OpenOrigin(tmp_path / "state" / "test.db")


@pytest.fixture
def model_dir(tmp_path: Path) -> Path:
    root = tmp_path / "model"
    (root / "nested").mkdir(parents=True)
    (root / "config.json").write_bytes(b'{"layers": 2}')
    (root / "weights.bin").write_bytes(b"\x00\x01" * 1000)
    (root / "nested" / "vocab.txt").write_bytes(b"a\nb\n")
    return root


@pytest.fixture
def symlink():
    """Create a symlink, or skip where the platform forbids it."""

    def make(target: Path | str, link: Path) -> None:
        try:
            link.symlink_to(target, target_is_directory=Path(target).is_dir())
        except OSError:
            pytest.skip("symlinks are not available")

    return make


@pytest.fixture
def unreadable(monkeypatch: pytest.MonkeyPatch):
    """Simulate permission errors (chmod does not restrict root or Windows)."""
    import os

    real_open = os.open
    blocked: set[str] = set()

    def guarded(path, flags, *args, **kwargs):
        if os.path.basename(path) in blocked:
            raise PermissionError(13, "Permission denied", str(path))
        return real_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", guarded)
    return blocked.add
