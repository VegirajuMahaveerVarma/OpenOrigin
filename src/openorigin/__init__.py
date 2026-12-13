"""OpenOrigin: know where your AI came from, and verify how it was built."""

from openorigin.client import OpenOrigin
from openorigin.exceptions import OpenOriginError
from openorigin.schemas import (
    Artifact,
    ArtifactType,
    TransformationEvent,
    TransformationType,
    VerificationReport,
    VerificationStatus,
)

__version__ = "0.1.0"

__all__ = [
    "Artifact",
    "ArtifactType",
    "OpenOrigin",
    "OpenOriginError",
    "TransformationEvent",
    "TransformationType",
    "VerificationReport",
    "VerificationStatus",
    "__version__",
]
