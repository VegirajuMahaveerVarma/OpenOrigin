# Troubleshooting

## `openorigin` is not recognized / command not found

The package may not be installed in the active Python environment, or the environment's
scripts directory may not be on PATH.

Activate the virtual environment used for installation, then check:

```bash
python -m pip show openorigin
python -m pip install .
```

As an alternative to the installed command, invoke the CLI through Python:

```bash
python -m openorigin --help
```

If that module invocation is unavailable in your installed version, use the virtual
environment's Scripts (Windows) or bin (macOS/Linux) directory and ensure it is activated.

## Installation fails

- Confirm Python is 3.11 or newer: `python --version`.
- Upgrade packaging tools: `python -m pip install --upgrade pip`.
- Install from the repository root, where `pyproject.toml` is present.
- If your device is managed by an application-control policy, a blocked executable or
  DLL may be an administrator policy issue rather than an OpenOrigin defect. Do not
  bypass your organization's security controls; ask the device administrator.

## No artifacts are listed

The default database is relative to the current working directory:
`./.openorigin/openorigin.db`. Running the CLI from another directory can therefore
open a different database. Set `OPENORIGIN_DB` or pass `--db PATH` before the command
to select the intended database.

## A scan is incomplete or refuses a symlink

OpenOrigin does not follow arbitrary external or broken symlinks. A partial scan can be
recorded with `--allow-partial`, but such a record is not fully verifiable. Do not treat
an incomplete record as proof that every file was fingerprinted.

## A verification reports changes

Check whether files were added, removed, or modified after scanning. If you intentionally
created a new version, scan it as a new artifact and record the transformation linking it
to its inputs. Do not overwrite provenance history to make a changed artifact appear
unchanged.

## Need more help?

Search existing [issues](https://github.com/arcphantom-opensource/OpenOrigin/issues)
before opening a new one. Include your OS, Python version, OpenOrigin version, exact
command, and the complete error message. Never include credentials, private model data,
or sensitive dataset contents.
