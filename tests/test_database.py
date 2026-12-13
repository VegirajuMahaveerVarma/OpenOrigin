import sqlite3

import pytest

from openorigin import OpenOrigin
from openorigin.database import SCHEMA_VERSION
from openorigin.exceptions import DatabaseError, IntegrityError


def run_sql(path, statement):
    connection = sqlite3.connect(path)
    with connection:
        rows = connection.execute(statement).fetchall()
    connection.close()
    return rows


def test_creates_schema_and_persists(tmp_path, model_dir):
    path = tmp_path / "a" / "b" / "db.sqlite"
    artifact = OpenOrigin(path).scan(model_dir)
    assert run_sql(path, "PRAGMA user_version")[0][0] == SCHEMA_VERSION
    reopened = OpenOrigin(path)
    assert reopened.get(artifact.id) == artifact
    assert len(reopened.files(artifact.id)) == 3


def test_default_location_and_environment_override(tmp_path, monkeypatch):
    assert OpenOrigin().db_path == (tmp_path / ".openorigin" / "openorigin.db").resolve()
    monkeypatch.setenv("OPENORIGIN_DB", str(tmp_path / "env.db"))
    assert OpenOrigin().db_path == (tmp_path / "env.db").resolve()


def test_read_only_open_does_not_create_files(tmp_path):
    with pytest.raises(DatabaseError, match="No OpenOrigin database"):
        OpenOrigin(tmp_path / "none" / "x.db", create=False)
    assert not (tmp_path / "none").exists()


def test_newer_schema_is_refused(origin):
    run_sql(origin.db_path, f"PRAGMA user_version = {SCHEMA_VERSION + 1}")
    with pytest.raises(DatabaseError, match="Upgrade"):
        OpenOrigin(origin.db_path)


def test_non_database_file_is_reported(tmp_path):
    (tmp_path / "junk.db").write_bytes(b"not a database" * 100)
    with pytest.raises(DatabaseError):
        OpenOrigin(tmp_path / "junk.db")


def test_failed_transaction_rolls_back(origin):
    with pytest.raises(RuntimeError), origin._db.transaction(write=True) as connection:
        connection.execute(
            "INSERT INTO events VALUES ('evt_x', 'other', '{}', NULL, '2026-01-01T00:00:00Z')"
        )
        raise RuntimeError("boom")
    assert run_sql(origin.db_path, "SELECT COUNT(*) FROM events")[0][0] == 0


def test_foreign_keys_are_enforced(origin):
    with pytest.raises(DatabaseError), origin._db.transaction(write=True) as connection:
        connection.execute("INSERT INTO event_artifacts VALUES ('no', 'no', 'input')")


def test_edited_file_record_is_detected(origin, model_dir):
    artifact = origin.scan(model_dir)
    run_sql(origin.db_path, f"UPDATE artifact_files SET sha256 = '{'0' * 64}'")
    with pytest.raises(IntegrityError):
        origin.verify(artifact.id)


def test_another_applications_database_is_left_alone(tmp_path):
    path = tmp_path / "app.db"
    run_sql(path, "CREATE TABLE customers (id INTEGER)")
    with pytest.raises(DatabaseError, match="not an OpenOrigin database"):
        OpenOrigin(path)
    assert run_sql(path, "SELECT name FROM sqlite_master") == [("customers",)]
