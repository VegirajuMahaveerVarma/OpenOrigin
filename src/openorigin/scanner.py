"""Safe filesystem traversal that produces a Manifest. Nothing leaves the machine."""

from __future__ import annotations

import os
import stat
from collections.abc import Collection
from pathlib import Path

from openorigin.exceptions import PathNotFoundError, ScanError
from openorigin.fingerprint import fingerprint_file
from openorigin.schemas import ArtifactKind, EntryType, FileRecord, Manifest

EXCLUDED_DIRS = frozenset({".git", ".openorigin"})


def scan_path(path: str | os.PathLike[str], *, exclude: Collection[Path] = ()) -> Manifest:
    """Fingerprint a file or directory.

    Symlinks inside a directory are never followed. ``.git`` and ``.openorigin``
    directories are skipped, as are the exact files listed in ``exclude``.
    """
    try:
        root = Path(path).expanduser().resolve(strict=True)
    except FileNotFoundError as error:
        raise PathNotFoundError(f"Path does not exist: {path}") from error
    except (OSError, RuntimeError) as error:  # permission problems and symlink loops
        raise ScanError(f"Cannot access {path}: {error}") from error

    if root.is_file():
        _require_utf8(root.name)
        kind = ArtifactKind.FILE
        entries = [_file_entry(str(root), root.name)]
    elif root.is_dir():
        kind = ArtifactKind.DIRECTORY
        excluded = {os.path.normcase(str(Path(item).resolve())) for item in exclude}
        entries = _walk(root, excluded)
    else:
        raise ScanError(f"Not a regular file or directory: {path}")

    return Manifest(root=str(root), kind=kind, entries=tuple(sorted(entries, key=lambda e: e.path)))


def _walk(root: Path, excluded: set[str]) -> list[FileRecord]:
    entries: list[FileRecord] = []
    pending: list[tuple[str, str]] = [(str(root), "")]
    while pending:
        directory, prefix = pending.pop()
        try:
            with os.scandir(directory) as iterator:
                children = list(iterator)
        except OSError as error:
            if not prefix:
                raise ScanError(f"Cannot list directory {directory}: {error}") from error
            entries.append(FileRecord(path=prefix, entry_type=EntryType.UNREADABLE))
            continue

        for child in children:
            _require_utf8(child.name)
            relative = prefix + child.name
            if os.path.normcase(child.path) in excluded:
                continue
            try:
                if _is_link(child):
                    entries.append(_link_entry(child.path, relative, root, excluded))
                elif child.is_dir(follow_symlinks=False):
                    if child.name not in EXCLUDED_DIRS:
                        pending.append((child.path, relative + "/"))
                elif child.is_file(follow_symlinks=False):
                    entries.append(_file_entry(child.path, relative))
                else:
                    entries.append(FileRecord(path=relative, entry_type=EntryType.SPECIAL))
            except OSError:
                entries.append(FileRecord(path=relative, entry_type=EntryType.UNREADABLE))
    return entries


def _file_entry(path: str, relative: str) -> FileRecord:
    try:
        result = fingerprint_file(path)
    except OSError:
        return FileRecord(path=relative, entry_type=EntryType.UNREADABLE)
    return FileRecord(
        path=relative, entry_type=EntryType.FILE, size=result.size, sha256=result.sha256
    )


def _is_link(entry: os.DirEntry[str]) -> bool:
    """True for symlinks and, on Windows, directory junctions."""
    if entry.is_symlink():
        return True
    if os.name != "nt":
        return False
    tag = getattr(entry.stat(follow_symlinks=False), "st_reparse_tag", 0)
    return tag == getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", -1)


def _link_entry(path: str, relative: str, root: Path, excluded: set[str]) -> FileRecord:
    """Record a link's target, noting whether its content is covered by this scan."""
    target = os.readlink(path)
    entry_type = EntryType.EXTERNAL_SYMLINK
    try:
        resolved = Path(path).resolve(strict=True)
        inside = resolved.relative_to(root)
    except (OSError, RuntimeError, ValueError):
        pass  # broken, looping, or outside the artifact
    else:
        directories = inside.parts if resolved.is_dir() else inside.parts[:-1]
        regular = resolved.is_file() or resolved.is_dir()
        if (
            regular
            and not EXCLUDED_DIRS.intersection(directories)
            and os.path.normcase(str(resolved)) not in excluded
        ):
            entry_type = EntryType.SYMLINK
    return FileRecord(path=relative, entry_type=entry_type, link_target=target)


def _require_utf8(name: str) -> None:
    try:
        name.encode("utf-8")
    except UnicodeEncodeError as error:
        raise ScanError(f"File name is not valid UTF-8, rename it first: {name!r}") from error
