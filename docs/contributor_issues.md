# Suggested issues

Open one of these as a GitHub issue before starting, so work is not duplicated.

## Good first issues

1. **Add `list --type`** to filter by artifact type. Include SDK support and tests.
2. **Add `graph ID --format mermaid`** to render lineage. Escape labels safely.
3. **Publish a JSON Schema for the evidence format** and validate exports against it in tests.
4. **Find `.openorigin` in parent folders**, the way Git finds `.git`.

## Intermediate

5. **Retract or correct events.** Keep history append-only: add a retraction record.
6. **Edit metadata explicitly** (`annotate`), recording what changed.
7. **`scan --exclude PATTERN`.** Patterns must be stored per artifact (schema migration) so
   `verify` applies the same ones.
8. **Input roles** such as `base_model` and `training_data` (schema migration).
9. **Verify an evidence file**: recompute `content_sha256` and manifest digests.
10. **Progress reporting and optional parallel hashing** for large artifacts.
11. **Tests for Windows directory junctions** on real Windows runners.

## Advanced (discuss the design first)

12. **Safe Hugging Face cache support**: hash symlink targets inside a declared blob root.
13. **Signed attestations**: key handling, trust model, and signature format.
14. **Query lineage with recursive SQL** so large histories are not fully loaded.
