# Contributing to OpenOrigin

Beginners are welcome. Documentation, tests, examples, and small CLI improvements are valuable contributions.

## 1. Choose a task

- Browse [open issues](https://github.com/arcphantom-opensource/OpenOrigin/issues).
- Start with issues marked `good first issue` or `documentation`.
- Comment on the issue with your proposed approach and wait for maintainer feedback before starting.
- For a new feature or format change, open an issue first so the design can be discussed.

## 2. Set up your environment

Python 3.11 or newer is required.

```bash
git clone https://github.com/arcphantom-opensource/OpenOrigin.git
cd OpenOrigin
python -m venv .venv
```

Activate the environment:

- Windows CMD: `.venv\Scripts\activate.bat`
- PowerShell: `.venv\Scripts\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install the package and development dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

## 3. Run the checks

```bash
pytest
ruff check .
ruff format --check .
python -m pip install build
python -m build
```

Use temporary directories and temporary SQLite databases in tests. Tests should be deterministic, local, and must not require network access, credentials, or large model files.

## 4. Create a focused branch

```bash
git switch -c feat/short-description
# or fix/..., docs/..., test/...
```

Keep a pull request focused on one issue or one tightly related change. Include tests for behavior changes and update docs or CLI help when user-visible behavior changes.

## 5. Open a pull request

- Explain the problem and why the change is useful.
- Link the related issue (for example, `Closes #12`).
- Describe how you tested it.
- Mention edge cases, limitations, and compatibility implications.
- Complete the pull request checklist.
- Wait for CI and maintainer review before merge.

## Contribution expectations

- Add type hints and docstrings to public APIs.
- Do not add dependencies without explaining why.
- Do not weaken fail-closed behavior for filesystem and integrity checks.
- Database schema changes require migrations; digest changes require a manifest format version.
- Never commit databases, model weights, datasets, keys, or tokens.
- Be precise: hashes verify bytes against recorded digests; they do not prove provenance claims are true.

## Security

Do not report vulnerabilities in public issues. Follow [SECURITY.md](SECURITY.md).

OpenOrigin is early alpha. APIs and evidence formats may change before a stable release. Please do not treat the current database or JSON representation as a permanent compatibility contract.
