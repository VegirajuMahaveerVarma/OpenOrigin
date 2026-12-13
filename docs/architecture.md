# Architecture

| Module | Responsibility |
| --- | --- |
| `schemas` | Pydantic models and validation |
| `fingerprint` | Streaming SHA-256, canonical JSON, manifest digest |
| `scanner` | Filesystem traversal |
| `metadata` | Identity, registration, duplicates, lookup |
| `provenance` / `graph` | Events, cycle prevention, ancestry, impact |
| `verification` | Compare disk against records |
| `evidence` | Unsigned export |
| `database` | SQLite schema, transactions, migrations |
| `client` / `cli` | Public SDK and command line |

Dependencies point from `cli` to `client` to services to `schemas`, with no cycles.

## Artifact identity

A scan yields a manifest: entries with a relative `/`-separated path, type, size, SHA-256
and link target. The artifact digest is the SHA-256 of this UTF-8 JSON, serialized with
sorted keys, no whitespace, and non-ASCII characters unescaped:

```json
{"entries":[["path","file",3,"<sha256>",null]],"format":"openorigin.manifest/v1","kind":"file"}
```

Entries are sorted by path (Unicode code point order). `art_` plus the first 32 hex digits
is the ID. `ref_` IDs derive from `[type, name, version]` instead. The containing folder's
name is not part of the digest, and empty directories and permissions are ignored; a single file's name is, although verification compares a
single file by content only.

| Entry type | Content hashed |
| --- | --- |
| `file` | yes |
| `symlink` (target inside the artifact) | via the target's own entry |
| `external_symlink`, `special`, `unreadable` | **no**: artifact is partial |

Partial artifacts need explicit opt-in and never verify as `verified`. Two partial
artifacts differing only in unhashed content share an ID.

## Provenance graph

Edges run `input artifact -> event -> output artifact`. The graph must stay acyclic; the
check and the insert share one write transaction. NetworkX loads all events per query,
which is simple and adequate for local histories, not for very large ones.

`impact` is reachability over recorded edges. It reports what *may* be affected.

## Storage and migrations

Tables: `artifacts`, `artifact_files`, `events`, `event_artifacts`. `PRAGMA user_version`
holds the schema version. Add a migration by appending to `database.MIGRATIONS`; never
edit a released one. Newer databases are refused rather than guessed at.

## Signing (future)

Exports carry `content_sha256` over the canonical JSON of `subject`, `artifacts` and
`events`. A future signature scheme can sign those bytes. None exists today, and exports
say `"authenticated": false`.
