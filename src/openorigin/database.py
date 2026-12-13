"""SQLite persistence with forward-only schema migrations.

The schema version is kept in ``PRAGMA user_version``. To change the schema, append
a tuple of statements to ``MIGRATIONS``; never edit one that has been released.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from openorigin.exceptions import DatabaseError
from openorigin.schemas import Artifact, FileRecord, TransformationEvent

MIGRATIONS: tuple[tuple[str, ...], ...] = (
    (
        """CREATE TABLE artifacts (
            id TEXT PRIMARY KEY,
            digest TEXT UNIQUE,
            kind TEXT NOT NULL CHECK (kind IN ('file', 'directory', 'reference')),
            artifact_type TEXT NOT NULL,
            name TEXT,
            version TEXT,
            description TEXT,
            location TEXT,
            file_count INTEGER NOT NULL,
            total_size INTEGER NOT NULL,
            complete INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )""",
        """CREATE TABLE artifact_files (
            artifact_id TEXT NOT NULL REFERENCES artifacts(id) ON DELETE CASCADE,
            path TEXT NOT NULL,
            entry_type TEXT NOT NULL,
            size INTEGER,
            sha256 TEXT,
            link_target TEXT,
            PRIMARY KEY (artifact_id, path)
        )""",
        """CREATE TABLE events (
            id TEXT PRIMARY KEY,
            event_type TEXT NOT NULL,
            metadata TEXT NOT NULL,
            occurred_at TEXT,
            recorded_at TEXT NOT NULL
        )""",
        """CREATE TABLE event_artifacts (
            event_id TEXT NOT NULL REFERENCES events(id) ON DELETE CASCADE,
            artifact_id TEXT NOT NULL REFERENCES artifacts(id),
            direction TEXT NOT NULL CHECK (direction IN ('input', 'output')),
            PRIMARY KEY (event_id, artifact_id, direction)
        )""",
    ),
)
SCHEMA_VERSION = len(MIGRATIONS)


class Database:
    """Opens one short-lived connection per transaction."""

    def __init__(self, path: Path, *, create: bool = True) -> None:
        self.path = path
        if not path.exists():
            if not create:
                raise DatabaseError(
                    f"No OpenOrigin database at {path}. "
                    "Run `openorigin scan PATH` first, or point --db at an existing database."
                )
            try:
                path.parent.mkdir(parents=True, exist_ok=True)
            except OSError as error:
                raise DatabaseError(f"Cannot create {path.parent}: {error}") from error
        self._migrate()

    @contextmanager
    def transaction(self, *, write: bool = False) -> Iterator[sqlite3.Connection]:
        """Commit on success, roll back on any error."""
        connection: sqlite3.Connection | None = None
        try:
            connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield connection
            connection.execute("COMMIT")
        except sqlite3.Error as error:
            raise DatabaseError(f"Database error ({self.path}): {error}") from error
        finally:
            if connection is not None:
                connection.close()  # an uncommitted transaction is rolled back

    def _migrate(self) -> None:
        with self.transaction() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version == SCHEMA_VERSION:
            return
        if version > SCHEMA_VERSION:
            raise DatabaseError(
                f"{self.path} uses schema {version}; this release supports up to "
                f"{SCHEMA_VERSION}. Upgrade OpenOrigin."
            )
        with self.transaction(write=True) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version == 0 and connection.execute("SELECT 1 FROM sqlite_master").fetchone():
                raise DatabaseError(f"{self.path} is not an OpenOrigin database; not modifying it.")
            for statements in MIGRATIONS[version:]:
                for statement in statements:
                    connection.execute(statement)
            connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


def insert_artifact(
    connection: sqlite3.Connection, artifact: Artifact, files: tuple[FileRecord, ...] = ()
) -> None:
    row = artifact.model_dump(mode="json")
    columns = ", ".join(row)
    values = ", ".join(f":{column}" for column in row)
    connection.execute(f"INSERT INTO artifacts ({columns}) VALUES ({values})", row)
    connection.executemany(
        "INSERT INTO artifact_files VALUES "
        "(:artifact_id, :path, :entry_type, :size, :sha256, :link_target)",
        [{"artifact_id": artifact.id, **f.model_dump(mode="json")} for f in files],
    )


def update_artifact(connection: sqlite3.Connection, artifact: Artifact) -> None:
    """Persist the mutable fields of an artifact. Content fields never change."""
    connection.execute(
        "UPDATE artifacts SET artifact_type = :artifact_type, name = :name, "
        "version = :version, description = :description, location = :location "
        "WHERE id = :id",
        artifact.model_dump(mode="json"),
    )


def find_artifacts(connection: sqlite3.Connection, id_prefix: str) -> list[Artifact]:
    """Return artifacts whose ID starts with ``id_prefix``.

    ``substr`` is used because ``_`` in an ID is a wildcard to ``LIKE``.
    """
    rows = connection.execute(
        "SELECT * FROM artifacts WHERE substr(id, 1, ?) = ? ORDER BY id",
        (len(id_prefix), id_prefix),
    )
    return [Artifact.model_validate(dict(row)) for row in rows]


def all_artifacts(connection: sqlite3.Connection) -> list[Artifact]:
    rows = connection.execute("SELECT * FROM artifacts ORDER BY created_at, id")
    return [Artifact.model_validate(dict(row)) for row in rows]


def get_files(connection: sqlite3.Connection, artifact_id: str) -> tuple[FileRecord, ...]:
    rows = connection.execute(
        "SELECT path, entry_type, size, sha256, link_target FROM artifact_files "
        "WHERE artifact_id = ? ORDER BY path",
        (artifact_id,),
    )
    return tuple(FileRecord.model_validate(dict(row)) for row in rows)


def insert_event(connection: sqlite3.Connection, event: TransformationEvent) -> None:
    row = event.model_dump(mode="json", exclude={"inputs", "outputs"})
    row["metadata"] = json.dumps(row["metadata"], ensure_ascii=False)
    connection.execute(
        "INSERT INTO events VALUES (:id, :event_type, :metadata, :occurred_at, :recorded_at)", row
    )
    connection.executemany(
        "INSERT INTO event_artifacts VALUES (?, ?, ?)",
        [(event.id, item, "input") for item in event.inputs]
        + [(event.id, item, "output") for item in event.outputs],
    )


def all_events(connection: sqlite3.Connection) -> list[TransformationEvent]:
    endpoints: dict[tuple[str, str], list[str]] = {}
    for row in connection.execute("SELECT * FROM event_artifacts ORDER BY artifact_id"):
        endpoints.setdefault((row["event_id"], row["direction"]), []).append(row["artifact_id"])
    events = []
    for row in connection.execute("SELECT * FROM events ORDER BY recorded_at, id"):
        data = dict(row)
        data["metadata"] = json.loads(data["metadata"])
        data["inputs"] = endpoints.get((data["id"], "input"), [])
        data["outputs"] = endpoints.get((data["id"], "output"), [])
        events.append(TransformationEvent.model_validate(data))
    return events
