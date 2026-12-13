"""Portable, deterministic serialization of an artifact's recorded history.

The output is *unsigned*. ``content_sha256`` detects accidental changes to the
document; anyone who edits it can also recompute that value.
"""

from __future__ import annotations

import os
import sqlite3
from typing import Any

from openorigin import database
from openorigin.fingerprint import canonical_json, sha256_bytes
from openorigin.provenance import get_history

EVIDENCE_FORMAT = "openorigin.evidence/v0.1"
NOTICE = (
    "Unsigned record. It is not an authenticated attestation and does not show that "
    "the claims in it are truthful or complete."
)


def build_evidence(connection: sqlite3.Connection, identifier: str) -> dict[str, Any]:
    history = get_history(connection, identifier)
    referenced = {history.artifact.id}
    for event in history.events:
        referenced.update(event.inputs, event.outputs)

    artifacts = []
    for artifact in database.all_artifacts(connection):
        if artifact.id not in referenced:
            continue
        data = artifact.model_dump(mode="json", exclude={"location"})  # local paths stay local
        data["files"] = [
            f.model_dump(mode="json") for f in database.get_files(connection, artifact.id)
        ]
        for entry in data["files"]:
            if entry["link_target"] and os.path.isabs(entry["link_target"]):
                entry["link_target"] = "<absolute path redacted>"
        artifacts.append(data)

    content = {
        "subject": history.artifact.id,
        "artifacts": sorted(artifacts, key=lambda item: item["id"]),
        "events": [event.model_dump(mode="json") for event in history.events],
    }
    return {
        "format": EVIDENCE_FORMAT,
        "authenticated": False,
        "notice": NOTICE,
        "content_sha256": sha256_bytes(canonical_json(content)),
        **content,
    }
