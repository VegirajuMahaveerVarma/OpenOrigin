# OpenOrigin roadmap

Status: ✅ implemented · 🟡 partial · ⬜ planned. Planned items have no committed delivery dates. See [open issues](https://github.com/arcphantom-opensource/OpenOrigin/issues) for actionable work and discussion.

## Principles

- Local-first; useful offline without accounts or hosted services.
- Evidence should be inspectable, reproducible, and exportable.
- Prefer open formats and documented schemas.
- A hash proves byte equality against a recorded digest, not that a provenance claim is truthful.
- Signatures authenticate a signer/key, not the truth or completeness of signed claims.

## Phase 1 — Foundation (current alpha)

- ✅ Artifact scanning and SHA-256 fingerprints
- ✅ Artifact metadata and reference registration
- ✅ Transformation event recording
- ✅ Ancestry and downstream impact over recorded relationships
- ✅ File verification against recorded fingerprints
- ✅ Unsigned JSON evidence export
- ✅ Versioned v0.1 evidence JSON Schema with structural validation tests
- 🟡 Continue filesystem edge-case coverage; Windows reparse-point race hardening is tracked in [#20](https://github.com/arcphantom-opensource/OpenOrigin/issues/20)
- ✅ Verify evidence content digests, artifact manifest digests, summary fields, and graph references

## Phase 2 — Contributor-ready core

- ✅ Mermaid provenance graph export
- ⬜ Better filtering and query performance for growing histories
- ⬜ Reproducible scan exclusions and filesystem behavior across platforms
- 🟡 Release checklist and changelog discipline added; compatibility policy remains to be formalized
- ⬜ More runnable examples and beginner-friendly tasks

## Phase 3 — Interoperability

- ⬜ Evaluate and document mappings to SPDX AI concepts and CycloneDX
- ⬜ Evaluate in-toto/SLSA provenance interoperability
- ⬜ Add versioned import/export adapters with compatibility tests
- ⬜ Explore optional integrations with model registries and ML pipelines

## Phase 4 — Trust and scale

- ⬜ Design signed attestations with a documented threat model and key lifecycle
- ⬜ Verify signatures without overstating what they establish
- ⬜ Improve lineage query performance for large provenance graphs
- ⬜ Explore CI/CD integrations and organization-level workflows

## What is intentionally not promised yet

Automatic lineage discovery, safety scanning, signed attestations, standard-format compatibility, and hosted collaboration are not currently implemented. OpenOrigin records relationships that producers explicitly capture. Roadmap priorities may change based on contributor feedback and technical validation.

## How to contribute

Choose a small open issue, describe your proposed implementation in a comment, and wait for maintainer feedback before starting substantial work. Roadmap checkboxes are updated only after behavior is implemented, tested, and merged.
