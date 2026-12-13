# Local database maintenance

OpenOrigin stores its provenance records in SQLite.

## Find the database

Unless configured otherwise, the database is:

```text
./.openorigin/openorigin.db
```

The path is relative to the directory from which you run OpenOrigin, not automatically
the repository or model directory.

You can override it with the `OPENORIGIN_DB` environment variable or the global CLI
option `--db` (place it before the command):

```bash
openorigin --db ./state/openorigin.db list
```

Windows CMD:

```bat
set OPENORIGIN_DB=D:\Projects\my-project\openorigin.db
openorigin list
```

PowerShell:

```powershell
$env:OPENORIGIN_DB = "D:\Projects\my-project\openorigin.db"
openorigin list
```

macOS/Linux:

```bash
export OPENORIGIN_DB="$HOME/.local/share/openorigin/openorigin.db"
openorigin list
```

## Back up before resetting

1. Stop all OpenOrigin processes using this database.
2. Copy the database file to a safe location. If SQLite WAL mode is active, also preserve
   the matching `-wal` and `-shm` files, or use SQLite's backup API while the database
   is open.
3. Confirm the backup exists and is readable before proceeding.

Do not copy a live database file while another process is writing to it and assume the
copy is complete.

## Reset intentionally

OpenOrigin does not provide an automatic reset command. To reset, first identify the
exact database path using the configuration above, stop all processes, and make a verified
backup. Then manually delete that database file (and any stale matching journal/WAL/SHM
files only when no process is using them).

Deleting the database permanently removes the provenance artifacts, file manifests, and
transformation events stored in it. It does not delete the original model or dataset files.
There is no built-in recovery if you delete the only copy.
