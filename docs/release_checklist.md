# Release checklist

OpenOrigin is early alpha. Do not publish a release solely because the package builds.

## Before tagging

- [ ] Review the diff and confirm no generated databases, datasets, model weights, keys, or credentials are included.
- [ ] Update `CHANGELOG.md` with user-visible changes and known limitations.
- [ ] Confirm `__version__` and package metadata agree.
- [ ] Run `pytest`, `ruff check .`, and `ruff format --check .`.
- [ ] Run `python -m build` and inspect both wheel and source distribution contents.
- [ ] Install the wheel into a clean environment and run `openorigin --version`.
- [ ] Confirm the evidence JSON Schema is present in the installed package.
- [ ] Confirm GitHub Actions passes on Linux, Windows, and macOS for Python 3.11–3.13.
- [ ] Review scanner and verification limitations in `SECURITY.md` and `README.md`.
- [ ] Review backward compatibility for database migrations and evidence format changes.
- [ ] Verify README examples work from a clean checkout.

## Publishing

- [ ] Create and inspect a signed or annotated Git tag only after checks pass.
- [ ] Build final artifacts from the tagged commit.
- [ ] Publish to the intended package index only after ownership, name, and release permissions are confirmed.
- [ ] Attach checksums and release notes.
- [ ] Verify installation from the published package in a clean environment.

## After release

- [ ] Confirm package metadata, README rendering, and schema availability.
- [ ] Create a GitHub release with the changelog.
- [ ] Open follow-up issues for known limitations; do not silently expand the release scope.
