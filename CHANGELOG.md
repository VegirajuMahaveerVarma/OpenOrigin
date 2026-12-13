# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). Versions follow
[Semantic Versioning](https://semver.org/).

## [0.1.0] - Unreleased

### Added

- File and directory scanning with streamed SHA-256 fingerprints.
- SQLite storage with schema versioning.
- Artifact metadata, reference artifacts and transformation events.
- Ancestry, impact queries, integrity verification and unsigned evidence export.
- Python SDK and `openorigin` CLI.
- Artifact-type filtering with `openorigin list --type`.
- Mermaid provenance graph export with `openorigin graph`.
- Versioned evidence JSON Schema bundled in the package.
- `openorigin verify-evidence` to check canonical content digests, artifact manifest digests,
  summary fields, and graph references.
- Contributor onboarding guide, project roadmap, pull request template and issue templates.

### Changed

- Improved contributor documentation and beginner issue descriptions.
- Hardened graph labels for Mermaid output and included evaluation-only inputs.
