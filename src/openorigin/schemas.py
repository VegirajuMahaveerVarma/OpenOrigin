"""Pydantic models shared by the SDK, CLI, and storage layer."""

from __future__ import annotations

import json
from datetime import datetime
from enum import StrEnum
from pathlib import PurePath
from typing import Any, TypeVar

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    JsonValue,
    ValidationError,
    field_validator,
    model_validator,
)

from openorigin.exceptions import InvalidInputError

MAX_METADATA_BYTES = 64 * 1024


class ArtifactType(StrEnum):
    MODEL = "model"
    DATASET = "dataset"
    DEPENDENCY = "dependency"
    EVALUATION = "evaluation"
    OTHER = "other"


class ArtifactKind(StrEnum):
    FILE = "file"
    DIRECTORY = "directory"
    REFERENCE = "reference"  # declared by a user; no local content was hashed


class EntryType(StrEnum):
    FILE = "file"
    SYMLINK = "symlink"  # target is inside the artifact, so its content is hashed
    EXTERNAL_SYMLINK = "external_symlink"  # target is outside or broken: not hashed
    SPECIAL = "special"  # FIFO, socket, device: never opened for reading
    UNREADABLE = "unreadable"


UNHASHED_TYPES = frozenset({EntryType.EXTERNAL_SYMLINK, EntryType.SPECIAL, EntryType.UNREADABLE})


class TransformationType(StrEnum):
    TRAINING = "training"
    FINE_TUNING = "fine_tuning"
    PREPROCESSING = "preprocessing"
    QUANTIZATION = "quantization"
    CONVERSION = "conversion"
    EVALUATION = "evaluation"
    DERIVATION = "derivation"  # a parent-child link with no more specific type
    OTHER = "other"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    MODIFIED = "modified"
    MISSING = "missing"
    INCOMPLETE = "incomplete"  # nothing differs, but some content could not be checked
    UNVERIFIABLE = "unverifiable"  # reference artifacts have no fingerprint


class Record(BaseModel):
    """Immutable, strict base model."""

    model_config = ConfigDict(frozen=True, extra="forbid")


class FileRecord(Record):
    path: str
    entry_type: EntryType
    size: int | None = None
    sha256: str | None = None
    link_target: str | None = None


class Manifest(Record):
    """Result of scanning a path. Paths are relative and use forward slashes."""

    root: str
    kind: ArtifactKind
    entries: tuple[FileRecord, ...]

    @property
    def file_count(self) -> int:
        return sum(entry.entry_type == EntryType.FILE for entry in self.entries)

    @property
    def total_size(self) -> int:
        return sum(entry.size or 0 for entry in self.entries)

    @property
    def unhashed(self) -> tuple[FileRecord, ...]:
        return tuple(e for e in self.entries if e.entry_type in UNHASHED_TYPES)


class ArtifactDetails(BaseModel):
    """User-supplied metadata. ``None`` means "not specified"."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)

    name: str | None = Field(default=None, min_length=1, max_length=256)
    version: str | None = Field(default=None, min_length=1, max_length=128)
    description: str | None = Field(default=None, max_length=4096)
    artifact_type: ArtifactType | None = None

    @field_validator("name", "version")
    @classmethod
    def _single_line(cls, value: str | None) -> str | None:
        if value is not None and not value.isprintable():
            raise ValueError("must not contain control characters")
        return value


class Artifact(Record):
    id: str
    digest: str | None
    kind: ArtifactKind
    artifact_type: ArtifactType
    name: str | None
    version: str | None
    description: str | None
    location: str | None
    file_count: int
    total_size: int
    complete: bool
    created_at: datetime

    @property
    def label(self) -> str:
        """A human-friendly name: the registered name, else the file or folder name."""
        return self.name or (PurePath(self.location).name if self.location else "") or self.id


class TransformationRequest(Record):
    event_type: TransformationType
    inputs: tuple[str, ...] = ()
    outputs: tuple[str, ...] = ()
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    occurred_at: AwareDatetime | None = None

    @field_validator("metadata")
    @classmethod
    def _storable(cls, value: dict[str, Any]) -> dict[str, Any]:
        encoded = json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8")
        if len(encoded) > MAX_METADATA_BYTES:
            raise ValueError(f"metadata exceeds {MAX_METADATA_BYTES} bytes")
        return value

    @model_validator(mode="after")
    def _endpoints(self) -> TransformationRequest:
        if self.event_type == TransformationType.EVALUATION:
            if not self.inputs:
                raise ValueError("an evaluation needs at least one input artifact")
        elif not self.outputs:
            raise ValueError(f"a {self.event_type} event needs at least one output artifact")
        return self


class TransformationEvent(Record):
    id: str
    event_type: TransformationType
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    metadata: dict[str, JsonValue]
    occurred_at: datetime | None
    recorded_at: datetime


class RegistrationResult(Record):
    artifact: Artifact
    created: bool


class History(Record):
    artifact: Artifact
    ancestors: tuple[Artifact, ...]
    events: tuple[TransformationEvent, ...]


class ImpactReport(Record):
    source: Artifact
    artifacts: tuple[Artifact, ...]
    events: tuple[TransformationEvent, ...]


class VerificationReport(Record):
    artifact_id: str
    status: VerificationStatus
    location: str | None
    modified: tuple[str, ...] = ()
    missing: tuple[str, ...] = ()
    added: tuple[str, ...] = ()
    unchanged: tuple[str, ...] = ()
    unverified: tuple[str, ...] = ()

    @property
    def ok(self) -> bool:
        return self.status == VerificationStatus.VERIFIED


ModelT = TypeVar("ModelT", bound=BaseModel)


def validate(model: type[ModelT], **data: Any) -> ModelT:
    """Build a model, converting Pydantic errors into a readable InvalidInputError."""
    try:
        return model(**data)
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(map(str, item['loc'])) or 'input'}: {item['msg']}"
            for item in error.errors()
        )
        raise InvalidInputError(problems) from error
