# Roadmap

Status: ✅ implemented, 🟡 partial, ⬜ planned. Planned items have no committed dates.

## Phase 1: Foundation

- ✅ Artifact scanning
- ✅ SHA-256 fingerprinting
- ✅ Metadata
- ✅ Provenance records
- ✅ Verification

## Phase 2: Provenance infrastructure

- 🟡 Provenance graphs (ancestry and descendants; no visualization or input roles)
- 🟡 Dataset lineage (datasets can be events' inputs and outputs; no record-level lineage)
- ⬜ Signed attestations
- 🟡 Export formats (one unsigned JSON format; no standard formats)

## Phase 3: Ecosystem integrations

- ⬜ Hugging Face
- ⬜ MLflow
- ⬜ PyTorch
- ⬜ TensorFlow
- ⬜ Training pipelines

## Phase 4: Advanced capabilities

- 🟡 Downstream impact analysis (reachability over recorded edges only)
- ⬜ Continuous provenance
- 🟡 CI/CD integration (`verify` exit codes; no packaged action)
- ⬜ Organization-level workflows
