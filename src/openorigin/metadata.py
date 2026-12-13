"""Artifact identity, registration, duplicate handling, and lookup."""

from __future__ import annotations

import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from openorigin import database
from openorigin.exceptions import (
    AmbiguousArtifactError,
    ArtifactNotFoundError,
    DuplicateArtifactError,
    EmptyArtifactError,
    IncompleteScanError,
    InvalidInputError,
)
from openorigin.fingerprint import canonical_json, manifest_digest, sha256_bytes
from openorigin.schemas import (
    Artifact,
    ArtifactDetails,
    ArtifactKind,
    ArtifactType,
    Manifest,
    RegistrationResult,
)

ID_HEX_LENGTH = 32
MIN_PREFIX_LENGTH = 8


def register_manifest(
    connection: sqlite3.Connection,
    manifest: Manifest,
    details: ArtifactDetails,
    *,
    allow_partial: bool = False,
) -> RegistrationResult:
    """Register scanned content. Identical content always maps to the same artifact."""
    if not manifest.entries:
        raise EmptyArtifactError(f"Nothing to fingerprint in {manifest.root}")
    if manifest.unhashed and not allow_partial:
        shown = ", ".join(f"{e.path!r} ({e.entry_type})" for e in manifest.unhashed[:5])
        raise IncompleteScanError(
            f"{len(manifest.unhashed)} item(s) could not be hashed: {shown}. "
            "Fix access or replace external symlinks with real files, or pass "
            "allow_partial (--allow-partial) to record them as unverified."
        )

    digest = manifest_digest(manifest.kind, manifest.entries)
    artifact = Artifact(
        id=f"art_{digest[:ID_HEX_LENGTH]}",
        digest=digest,
        kind=manifest.kind,
        artifact_type=details.artifact_type or ArtifactType.OTHER,
        name=details.name,
        version=details.version,
        description=details.description or None,
        location=manifest.root,
        file_count=manifest.file_count,
        total_size=manifest.total_size,
        complete=not manifest.unhashed,
        created_at=datetime.now(UTC),
    )
    existing = database.find_artifacts(connection, artifact.id)
    if existing:
        return _merge(connection, existing[0], details, manifest.root)
    database.insert_artifact(connection, artifact, manifest.entries)
    return RegistrationResult(artifact=artifact, created=True)


def register_reference(
    connection: sqlite3.Connection, details: ArtifactDetails
) -> RegistrationResult:
    """Declare an artifact whose content is not available locally.

    Identity is derived from (type, name, version), so it carries no integrity guarantee.
    """
    if details.name is None:
        raise InvalidInputError("name: a reference artifact needs a name")
    artifact_type = details.artifact_type or ArtifactType.OTHER
    key = canonical_json([artifact_type.value, details.name, details.version])
    artifact = Artifact(
        id=f"ref_{sha256_bytes(key)[:ID_HEX_LENGTH]}",
        digest=None,
        kind=ArtifactKind.REFERENCE,
        artifact_type=artifact_type,
        name=details.name,
        version=details.version,
        description=details.description or None,
        location=None,
        file_count=0,
        total_size=0,
        complete=False,
        created_at=datetime.now(UTC),
    )
    existing = database.find_artifacts(connection, artifact.id)
    if existing:
        return _merge(connection, existing[0], details, None)
    database.insert_artifact(connection, artifact)
    return RegistrationResult(artifact=artifact, created=True)


def _merge(
    connection: sqlite3.Connection,
    existing: Artifact,
    details: ArtifactDetails,
    location: str | None,
) -> RegistrationResult:
    """Fill blank metadata on re-registration; refuse to overwrite recorded values."""
    changes: dict[str, object] = {}
    for field in ("name", "version", "description", "artifact_type"):
        new = getattr(details, field)
        old = getattr(existing, field)
        if new in (None, "") or new == old:
            continue
        blank = old is None or (field == "artifact_type" and old == ArtifactType.OTHER)
        if not blank:
            raise DuplicateArtifactError(
                f"{existing.id} is already registered with {field}={str(old)!r}; "
                f"refusing to replace it with {str(new)!r}."
            )
        changes[field] = new

    # Keep verifying the first location unless it has disappeared.
    if location and existing.location and not _exists(existing.location):
        changes["location"] = location
    updated = existing.model_copy(update=changes)
    if changes:
        database.update_artifact(connection, updated)
    return RegistrationResult(artifact=updated, created=False)


def _exists(path: str) -> bool:
    try:
        return Path(path).exists()
    except OSError:
        return True  # cannot tell, so do not move the record


def resolve_artifact(connection: sqlite3.Connection, identifier: str) -> Artifact:
    """Find an artifact by full ID or by a unique prefix."""
    identifier = identifier.strip()
    if len(identifier) < MIN_PREFIX_LENGTH:
        raise ArtifactNotFoundError(
            f"Artifact ID {identifier!r} is too short; "
            f"give at least {MIN_PREFIX_LENGTH} characters."
        )
    matches = database.find_artifacts(connection, identifier)
    if not matches:
        raise ArtifactNotFoundError(
            f"No artifact matches {identifier!r}. Run `openorigin list` to see IDs."
        )
    if len(matches) > 1:
        raise AmbiguousArtifactError(
            f"{identifier!r} matches {len(matches)} artifacts; use a longer prefix."
        )
    return matches[0]
