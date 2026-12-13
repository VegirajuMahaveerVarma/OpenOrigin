"""Compare what is on disk now with what was recorded."""

from __future__ import annotations

from collections.abc import Collection, Sequence
from pathlib import Path

from openorigin.exceptions import IntegrityError, PathNotFoundError
from openorigin.fingerprint import manifest_digest
from openorigin.scanner import scan_path
from openorigin.schemas import (
    UNHASHED_TYPES,
    Artifact,
    ArtifactKind,
    EntryType,
    FileRecord,
    VerificationReport,
    VerificationStatus,
)


def verify_artifact(
    artifact: Artifact,
    recorded: Sequence[FileRecord],
    *,
    path: str | Path | None = None,
    exclude: Collection[Path] = (),
) -> VerificationReport:
    """Re-hash the artifact at ``path`` (default: its recorded location)."""
    if artifact.kind == ArtifactKind.REFERENCE:
        return VerificationReport(
            artifact_id=artifact.id, status=VerificationStatus.UNVERIFIABLE, location=None
        )
    if manifest_digest(artifact.kind, recorded) != artifact.digest:
        raise IntegrityError(
            f"Stored file list for {artifact.id} does not match its digest. "
            "The database may be corrupted or edited."
        )

    location = str(path if path is not None else artifact.location)
    try:
        manifest = scan_path(location, exclude=exclude)
    except PathNotFoundError:
        return VerificationReport(
            artifact_id=artifact.id,
            status=VerificationStatus.MISSING,
            location=location,
            missing=tuple(sorted(r.path for r in recorded)),
        )

    before = {record.path: record for record in recorded}
    after = {record.path: record for record in manifest.entries}
    if artifact.kind == manifest.kind == ArtifactKind.FILE:
        # A single file is compared by content, so a renamed copy still verifies.
        after = {next(iter(before)): next(iter(after.values()))}

    # Directories that could not be listed, then or now, hide everything below them.
    blind = tuple(
        record.path
        for record in (*before.values(), *after.values())
        if record.entry_type == EntryType.UNREADABLE and record.path.endswith("/")
    )
    results: dict[str, list[str]] = {
        key: [] for key in ("modified", "missing", "added", "unchanged", "unverified")
    }
    for name in sorted(before.keys() | after.keys()):
        results[_classify(name, before.get(name), after.get(name), blind)].append(name)

    if artifact.kind != manifest.kind or any(results[k] for k in ("modified", "missing", "added")):
        status = VerificationStatus.MODIFIED
    elif results["unverified"]:
        status = VerificationStatus.INCOMPLETE
    else:
        status = VerificationStatus.VERIFIED
    return VerificationReport(
        artifact_id=artifact.id, status=status, location=manifest.root, **results
    )


def _classify(
    name: str, old: FileRecord | None, new: FileRecord | None, blind: tuple[str, ...]
) -> str:
    if name.startswith(blind):  # an empty tuple matches nothing
        return "unverified"
    if old is None:
        return "added"
    if new is None:
        return "missing"
    if EntryType.UNREADABLE in (old.entry_type, new.entry_type):
        return "unverified"
    content = (old.entry_type, old.sha256, old.link_target)
    if content != (new.entry_type, new.sha256, new.link_target):
        return "modified"
    return "unverified" if old.entry_type in UNHASHED_TYPES else "unchanged"
