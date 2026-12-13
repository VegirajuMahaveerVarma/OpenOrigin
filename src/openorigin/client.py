"""The public Python SDK."""

from __future__ import annotations

import os
from collections.abc import Sequence
from datetime import datetime
from pathlib import Path
from typing import Any

from openorigin import database, evidence, metadata, provenance, verification
from openorigin.scanner import scan_path
from openorigin.schemas import (
    Artifact,
    ArtifactDetails,
    ArtifactType,
    FileRecord,
    History,
    ImpactReport,
    RegistrationResult,
    TransformationEvent,
    TransformationRequest,
    VerificationReport,
    validate,
)

DB_ENV_VAR = "OPENORIGIN_DB"


def default_db_path() -> Path:
    """``$OPENORIGIN_DB`` if set, else ``./.openorigin/openorigin.db``."""
    configured = os.environ.get(DB_ENV_VAR)
    return Path(configured) if configured else Path(".openorigin") / "openorigin.db"


class OpenOrigin:
    """Local-first provenance store.

    Args:
        db_path: SQLite file to use. Defaults to :func:`default_db_path`.
        create: Create the database if it does not exist.
    """

    def __init__(
        self, db_path: str | os.PathLike[str] | None = None, *, create: bool = True
    ) -> None:
        path = Path(db_path) if db_path is not None else default_db_path()
        self.db_path = path.expanduser().resolve()
        self._db = database.Database(self.db_path, create=create)

    @property
    def _excluded(self) -> list[Path]:
        return [Path(f"{self.db_path}{s}") for s in ("", "-journal", "-wal", "-shm")]

    def scan(
        self,
        path: str | os.PathLike[str],
        *,
        name: str | None = None,
        version: str | None = None,
        artifact_type: ArtifactType | str | None = None,
        description: str | None = None,
        allow_partial: bool = False,
    ) -> Artifact:
        """Fingerprint a file or directory and register it."""
        return self.scan_with_status(
            path,
            name=name,
            version=version,
            artifact_type=artifact_type,
            description=description,
            allow_partial=allow_partial,
        ).artifact

    def scan_with_status(
        self,
        path: str | os.PathLike[str],
        *,
        allow_partial: bool = False,
        **details: Any,
    ) -> RegistrationResult:
        """Like :meth:`scan`, but also report whether the artifact was new."""
        checked = validate(ArtifactDetails, **details)
        manifest = scan_path(path, exclude=self._excluded)  # hash before locking the database
        with self._db.transaction(write=True) as connection:
            return metadata.register_manifest(
                connection, manifest, checked, allow_partial=allow_partial
            )

    def register(
        self,
        name: str,
        *,
        version: str | None = None,
        artifact_type: ArtifactType | str | None = None,
        description: str | None = None,
    ) -> Artifact:
        """Declare an artifact that has no local content, such as a hosted base model."""
        return self.register_with_status(
            name=name, version=version, artifact_type=artifact_type, description=description
        ).artifact

    def register_with_status(self, **details: Any) -> RegistrationResult:
        checked = validate(ArtifactDetails, **details)
        with self._db.transaction(write=True) as connection:
            return metadata.register_reference(connection, checked)

    def get(self, artifact_id: str) -> Artifact:
        with self._db.transaction() as connection:
            return metadata.resolve_artifact(connection, artifact_id)

    def list_artifacts(
        self, *, artifact_type: ArtifactType | str | None = None
    ) -> list[Artifact]:
        """List artifacts, optionally filtering by their declared type."""
        with self._db.transaction() as connection:
            artifacts = database.all_artifacts(connection)
        if artifact_type is None:
            return artifacts
        checked_type = validate(ArtifactDetails, artifact_type=artifact_type).artifact_type
        return [artifact for artifact in artifacts if artifact.artifact_type == checked_type]

    def files(self, artifact_id: str) -> tuple[FileRecord, ...]:
        with self._db.transaction() as connection:
            artifact = metadata.resolve_artifact(connection, artifact_id)
            return database.get_files(connection, artifact.id)

    def record_transformation(
        self,
        transformation: str,
        *,
        output_artifact: str | Sequence[str] | None = None,
        input_artifacts: str | Sequence[str] = (),
        metadata: dict[str, Any] | None = None,
        occurred_at: datetime | str | None = None,
    ) -> TransformationEvent:
        """Record that ``input_artifacts`` were transformed into ``output_artifact``."""
        request = validate(
            TransformationRequest,
            event_type=transformation,
            inputs=_as_tuple(input_artifacts),
            outputs=_as_tuple(output_artifact),
            metadata=metadata or {},
            occurred_at=occurred_at,
        )
        with self._db.transaction(write=True) as connection:
            return provenance.record_event(connection, request)

    def history(self, artifact_id: str) -> History:
        with self._db.transaction() as connection:
            return provenance.get_history(connection, artifact_id)

    def impact(self, artifact_id: str) -> ImpactReport:
        with self._db.transaction() as connection:
            return provenance.get_impact(connection, artifact_id)

    def verify(
        self, artifact_id: str, *, path: str | os.PathLike[str] | None = None
    ) -> VerificationReport:
        """Re-hash an artifact and compare it with its record."""
        with self._db.transaction() as connection:
            artifact = metadata.resolve_artifact(connection, artifact_id)
            recorded = database.get_files(connection, artifact.id)
        return verification.verify_artifact(
            artifact,
            recorded,
            path=None if path is None else os.fspath(path),
            exclude=self._excluded,
        )

    def export_evidence(self, artifact_id: str) -> dict[str, Any]:
        """Return an unsigned, JSON-serializable record of an artifact's lineage."""
        with self._db.transaction() as connection:
            return evidence.build_evidence(connection, artifact_id)


def _as_tuple(value: str | Sequence[str] | None) -> tuple[str, ...]:
    if value is None:
        return ()
    return (value,) if isinstance(value, str) else tuple(value)
