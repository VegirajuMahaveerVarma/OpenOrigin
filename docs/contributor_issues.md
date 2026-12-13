# Contributor issue map

This page groups the current public GitHub issues by contribution size. GitHub issue status
is authoritative; this document is an onboarding index, not a second issue tracker.

## Good first issues

- [#15 CLI examples for artifact filtering](https://github.com/arcphantom-opensource/OpenOrigin/issues/15)
- [#16 Beginner SDK example for reference models](https://github.com/arcphantom-opensource/OpenOrigin/issues/16)
- [#17 Safely reset a local database](https://github.com/arcphantom-opensource/OpenOrigin/issues/17)
- [#18 Tests for invalid artifact-type filters](https://github.com/arcphantom-opensource/OpenOrigin/issues/18)
- [#19 Installation troubleshooting guide](https://github.com/arcphantom-opensource/OpenOrigin/issues/19)

## Core and intermediate engineering

- [#4 Discover the database in parent directories](https://github.com/arcphantom-opensource/OpenOrigin/issues/4)
- [#5 Append-only event retraction](https://github.com/arcphantom-opensource/OpenOrigin/issues/5)
- [#6 Auditable artifact metadata annotation](https://github.com/arcphantom-opensource/OpenOrigin/issues/6)
- [#7 Reproducible scan exclusion patterns](https://github.com/arcphantom-opensource/OpenOrigin/issues/7)
- [#8 Semantic input roles for provenance edges](https://github.com/arcphantom-opensource/OpenOrigin/issues/8)
- [#10 Progress reporting and optional parallel hashing](https://github.com/arcphantom-opensource/OpenOrigin/issues/10)
- [#11 Windows junction and symlink behavior](https://github.com/arcphantom-opensource/OpenOrigin/issues/11)
- [#12 Safe Hugging Face cache scanning](https://github.com/arcphantom-opensource/OpenOrigin/issues/12)
- [#14 Recursive SQL for scalable lineage queries](https://github.com/arcphantom-opensource/OpenOrigin/issues/14)
- [#20 Windows reparse-point race hardening](https://github.com/arcphantom-opensource/OpenOrigin/issues/20)

## Evidence and interoperability

- [#3 Evidence JSON Schema](https://github.com/arcphantom-opensource/OpenOrigin/issues/3) — implemented in the v0.1 alpha; close after maintainer review.
- [#9 Verify exported evidence files](https://github.com/arcphantom-opensource/OpenOrigin/issues/9) — implemented in the v0.1 alpha; close after maintainer review.
- [#13 Signed provenance attestations](https://github.com/arcphantom-opensource/OpenOrigin/issues/13) — design discussion first; requires a threat model and key lifecycle.

## Recently delivered

- [#1 Artifact-type filtering](https://github.com/arcphantom-opensource/OpenOrigin/issues/1) — implemented.
- [#2 Mermaid provenance graph export](https://github.com/arcphantom-opensource/OpenOrigin/issues/2) — implemented.
- [#15 CLI examples for artifact filtering](https://github.com/arcphantom-opensource/OpenOrigin/issues/15) — documented in the getting-started guide.
- [#16 Beginner SDK example for reference models](https://github.com/arcphantom-opensource/OpenOrigin/issues/16) — added `examples/register_reference.py`.
- [#17 Safely reset a local database](https://github.com/arcphantom-opensource/OpenOrigin/issues/17) — documented in the database maintenance guide.
- [#18 Tests for invalid artifact-type filters](https://github.com/arcphantom-opensource/OpenOrigin/issues/18) — CLI and SDK validation tests added.
- [#19 Installation troubleshooting guide](https://github.com/arcphantom-opensource/OpenOrigin/issues/19) — added `docs/troubleshooting.md`.

Before closing delivered issues, confirm the linked implementation and CI checks, then close
with a concise note describing the relevant commits and tests.
