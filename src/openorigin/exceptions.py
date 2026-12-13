"""Exception hierarchy. Every error raised on purpose derives from OpenOriginError."""


class OpenOriginError(Exception):
    """Base class for all OpenOrigin errors."""


class InvalidInputError(OpenOriginError, ValueError):
    """User-supplied metadata or arguments failed validation."""


class ScanError(OpenOriginError):
    """A path could not be scanned."""


class PathNotFoundError(ScanError):
    """The path to scan does not exist."""


class IncompleteScanError(ScanError):
    """Some content could not be hashed and partial records were not allowed."""


class EmptyArtifactError(ScanError):
    """The scanned directory holds nothing to fingerprint."""


class ArtifactNotFoundError(OpenOriginError):
    """No artifact matches the given identifier."""


class AmbiguousArtifactError(OpenOriginError):
    """An identifier prefix matches more than one artifact."""


class DuplicateArtifactError(OpenOriginError):
    """An artifact is already registered with conflicting metadata."""


class ProvenanceError(OpenOriginError):
    """A provenance relationship is invalid."""


class CycleError(ProvenanceError):
    """A relationship would make an artifact its own ancestor."""


class DatabaseError(OpenOriginError):
    """The local database is missing, unreadable, or incompatible."""


class IntegrityError(DatabaseError):
    """Stored records contradict each other."""
