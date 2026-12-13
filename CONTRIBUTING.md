# Contributing

Thank you for helping. Beginners are welcome.

## Choosing work

Pick an [open issue](docs/contributor_issues.md) and comment on it before starting. For new
features or format changes, open an issue to discuss the design first.

## Set up

Fork on GitHub, then:

```bash
git clone https://github.com/<your-username>/openorigin.git
cd openorigin
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
```

## Check your work

```bash
pytest
ruff check .
ruff format .
```

Optionally, `pip install pre-commit && pre-commit install` runs the checks on each commit.

## Branches and pull requests

Branch from `main` as `feat/…`, `fix/…`, `docs/…` or `test/…`. Keep each pull request to one
change, explain why, link the issue, and complete the checklist. CI must pass and a
maintainer must review before merging.

## Expectations

- Type hints and docstrings on public code.
- Tests for new behaviour, using temporary directories and databases.
- No new dependency without a stated reason.
- Do not advertise what is not implemented, and do not weaken "fail closed" behaviour.
- Schema changes are new migrations. Digest changes need a new manifest format version.
- Never commit databases, model weights, datasets, keys or tokens.
- You are responsible for understanding and testing what you submit, however it was written.
