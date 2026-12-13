# ◎ OpenOrigin

**Know where your AI came from. Verify how it was built.**

[![Tests](https://github.com/arcphantom-opensource/OpenOrigin/actions/workflows/tests.yml/badge.svg)](https://github.com/arcphantom-opensource/OpenOrigin/actions/workflows/tests.yml) [![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)

OpenOrigin is a local-first Python library and CLI that records where AI models and
datasets came from, how they were transformed, and whether their files have changed.

> **Status: v0.1.0, early alpha.** Records are unsigned and stored in a local SQLite file.
> See [What it does not do](#what-it-does-not-do) before relying on it.

## The problem

A model file rarely says which base model or data produced it, whether it was quantized
or converted on the way, or whether it is still byte-for-byte what you evaluated. That
knowledge tends to live in notebooks, chat threads, and people's memory.

## Vision and mission

**Vision:** the history of any AI artifact can be traced, inspected, and checked.  
**Mission:** build open, interoperable infrastructure for that, starting small and verifiable.

## Features

- **Scan** files and directories into content-addressed artifacts (SHA-256, streamed).
- **Verify** them later: modified, missing, added, unchanged, or could-not-check.
- **Record** training, fine-tuning, preprocessing, quantization, conversion and evaluation
  events with structured metadata.
- **Trace** ancestry, and list recorded downstream artifacts (`impact`).
- **Export** a deterministic, unsigned JSON evidence record.
- **Visualize** recorded ancestry as a Mermaid flowchart (`openorigin graph ID`).
- Works offline. Nothing is uploaded.

## How it fits together

```mermaid
flowchart LR
    U[CLI] --> C[Python SDK]
    C --> S[Scanner + fingerprints]
    C --> M[Metadata + provenance]
    C --> V[Verification]
    M --> G[NetworkX graph]
    S --> D[(SQLite)]
    M --> D
    V --> S
    V --> D
    C --> E[Evidence export]
    E --> D
```

## Installation

Requires Python 3.11+. OpenOrigin is not published on PyPI; install from source:

```bash
git clone https://github.com/arcphantom-opensource/OpenOrigin.git
cd OpenOrigin
python -m venv .venv
# Windows CMD:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate
python -m pip install .
```

For development, install the test and lint dependencies:

```bash
python -m pip install -e ".[dev]"
pytest
ruff check .
```

## Quick start

```bash
openorigin scan ./my-model --name my-model --type model
openorigin list
openorigin verify art_1234abcd      # use the ID (or 8+ character prefix) shown by list
openorigin graph art_1234abcd       # print Mermaid ancestry
openorigin export art_1234abcd -o evidence.json
openorigin verify-evidence evidence.json
```

## CLI

| Command | Purpose |
| --- | --- |
| `scan PATH` | Fingerprint and register a file or directory |
| `register NAME` | Declare an artifact with no local files |
| `list`, `inspect ID` | Browse artifacts and file fingerprints |
| `record TYPE -i ID -o ID` | Record a transformation |
| `provenance ID` | Show the ancestry tree |
| `graph ID` | Export the ancestry as Mermaid flowchart syntax |
| `verify ID [--path DIR]` | Check files; exit code 1 unless verified |
| `verify-evidence FILE` | Check evidence digest, artifact manifests, and graph references |
| `impact ID` | List recorded downstream artifacts |
| `export ID [-o FILE]` | Write the evidence JSON |

```bash
openorigin register some-base-model --version 1.0 --type model
openorigin record fine_tuning -i ref_1234abcd -o art_5678ef90 --meta epochs=3
openorigin provenance art_5678ef90
```

Run `openorigin COMMAND --help` for options. The database is
`./.openorigin/openorigin.db` unless you pass `--db` (before the command) or set
`OPENORIGIN_DB`.

## Python SDK

```python
from openorigin import OpenOrigin

origin = OpenOrigin()
artifact = origin.scan("./my-model")
print(artifact.id)

origin.record_transformation(
    output_artifact=artifact.id,
    transformation="fine_tuning",
    metadata={"framework": "pytorch"},
)
print(origin.verify(artifact.id).status)
```

Runnable versions are in [`examples/`](examples/), including an [offline reference-model registration example](examples/register_reference.py). See the [database maintenance guide](docs/database_maintenance.md) for safe backup/reset instructions and [troubleshooting](docs/troubleshooting.md) for common setup issues.

## What it does not do

- **It does not prove claims are true.** A hash shows files match a recorded value. It says
  nothing about whether the recorded history is honest or complete.
- **It does not sign anything.** Anyone who can edit the database can rewrite history.
- **The JSON Schema checks structure, not integrity semantics.** Consumers must independently recompute `content_sha256` over canonicalized `subject`, `artifacts`, and `events` to check for accidental changes.
- **It does not discover lineage.** It knows only what you record.
- **It does not check safety.** A verified file can still be malicious.
- **It skips `.git` and `.openorigin` directories**, so changes there are not detected.
- **Windows concurrent reparse-point races are not yet hardened.** Do not scan attacker-controlled, concurrently modified Windows directories as a security boundary; see [issue #20](https://github.com/arcphantom-opensource/OpenOrigin/issues/20).
- **No standards compatibility yet** (SPDX, CycloneDX, SLSA, in-toto).
- **Hugging Face cache folders** use symlinks pointing outside the snapshot. `scan` refuses
  them by default; copy with `cp -rL` first, or use `--allow-partial` (never "verified").

## Project structure

```text
src/openorigin/   library and CLI
tests/            pytest suite
examples/         runnable scripts
docs/             architecture, guide, principles, contributor issues, release checklist
```

## Implementation status

| Capability | Status |
| --- | --- |
| Scanning, fingerprints, metadata, verification | Implemented |
| Transformation events, ancestry, basic impact | Implemented |
| Unsigned evidence export | Implemented |
| Mermaid ancestry export | Implemented |
| Versioned evidence JSON Schema | Implemented (structural validation only) |
| Signatures, standard formats, integrations | Not implemented |

See [ROADMAP.md](ROADMAP.md). The published schema is [evidence-v0.1.schema.json](src/openorigin/evidence-v0.1.schema.json).

## Contributing

OpenOrigin welcomes thoughtful contributions. Before starting work:

1. Read [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md).
2. Browse [open issues](https://github.com/arcphantom-opensource/OpenOrigin/issues).
3. Comment with your proposed approach and wait for maintainer assignment.
4. Make a focused change, add or update tests, and run the checks locally.
5. Open a pull request using the repository template.

See [docs/release_checklist.md](docs/release_checklist.md) for the release process.

For security vulnerabilities, follow [SECURITY.md](SECURITY.md) rather than opening a public issue.
See the [roadmap](ROADMAP.md) for planned work. New contributors can start with issues tagged [`good first issue`](https://github.com/arcphantom-opensource/OpenOrigin/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).

## License

[MIT](LICENSE)
