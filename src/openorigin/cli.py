"""Command-line interface.

Exit codes: 0 success, 1 verification did not pass, 2 usage or operational error.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from contextlib import contextmanager
from html import escape
from pathlib import Path
from typing import Annotated, Any

import typer

from openorigin import __version__
from openorigin.client import DB_ENV_VAR, OpenOrigin
from openorigin.exceptions import InvalidInputError, OpenOriginError
from openorigin.schemas import (
    Artifact,
    ArtifactType,
    History,
    TransformationEvent,
    TransformationType,
)

app = typer.Typer(
    help="Know where your AI came from. Verify how it was built.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_show_locals=False,
)

ArtifactId = Annotated[str, typer.Argument(help="Artifact ID or unique prefix (8+ characters).")]
JsonFlag = Annotated[bool, typer.Option("--json", help="Print machine-readable JSON.")]
TypeOption = Annotated[ArtifactType | None, typer.Option("--type", help="Artifact type.")]
NameOption = Annotated[str | None, typer.Option(help="Human-readable name.")]
VersionOption = Annotated[str | None, typer.Option("--version", help="Version label.")]
DescriptionOption = Annotated[str | None, typer.Option(help="Short description.")]


def _show_version(value: bool) -> None:
    if value:
        typer.echo(f"openorigin {__version__}")
        raise typer.Exit


@app.callback()
def main(
    context: typer.Context,
    db: Annotated[
        Path | None,
        typer.Option(
            envvar=DB_ENV_VAR, help="SQLite database. Default: ./.openorigin/openorigin.db"
        ),
    ] = None,
    version: Annotated[
        bool,
        typer.Option(
            "--version", callback=_show_version, is_eager=True, help="Show version and exit."
        ),
    ] = False,
) -> None:
    context.obj = db


@contextmanager
def _errors() -> Iterator[None]:
    """Turn expected failures into a one-line message and exit code 2."""
    try:
        yield
    except BrokenPipeError:
        raise  # e.g. piped into `head`; the CLI framework exits quietly
    except (OpenOriginError, OSError) as error:
        typer.echo(f"Error: {_safe(str(error))}", err=True)
        raise typer.Exit(2) from error


def _open(context: typer.Context, *, create: bool = False) -> OpenOrigin:
    return OpenOrigin(context.obj, create=create)


def _safe(text: str) -> str:
    """Escape control characters so file names cannot drive the terminal."""
    return "".join(
        c if c.isprintable() else c.encode("unicode_escape").decode("ascii") for c in text
    )


def _json(value: Any) -> None:
    typer.echo(json.dumps(value, indent=2))


def _describe(artifact: Artifact) -> str:
    version = f" {artifact.version}" if artifact.version else ""
    return f"{artifact.id}  {_safe(artifact.label + version)} [{artifact.artifact_type}]"


def _describe_event(event: TransformationEvent) -> str:
    when = (event.occurred_at or event.recorded_at).isoformat(timespec="seconds")
    return f"{event.event_type}  {event.id[:16]}  {when}"


@app.command()
def scan(
    context: typer.Context,
    path: Annotated[Path, typer.Argument(help="File or directory to fingerprint.")],
    name: NameOption = None,
    version: VersionOption = None,
    artifact_type: TypeOption = None,
    description: DescriptionOption = None,
    allow_partial: Annotated[
        bool, typer.Option(help="Record items that cannot be hashed as unverified.")
    ] = False,
    as_json: JsonFlag = False,
) -> None:
    """Fingerprint a file or directory and register it as an artifact."""
    with _errors():
        origin = _open(context, create=True)
        result = origin.scan_with_status(
            path,
            name=name,
            version=version,
            artifact_type=artifact_type,
            description=description,
            allow_partial=allow_partial,
        )
        artifact = result.artifact
        if as_json:
            _json({**artifact.model_dump(mode="json"), "created": result.created})
            return
        typer.echo("Registered new artifact" if result.created else "Already registered")
        typer.echo(_describe(artifact))
        typer.echo(f"{artifact.file_count} file(s), {artifact.total_size} bytes")
        typer.echo(f"Verifies against: {_safe(artifact.location or '-')}")
        if not artifact.complete:
            typer.echo("Warning: partial record; some content was not hashed.", err=True)


@app.command()
def register(
    context: typer.Context,
    name: Annotated[str, typer.Argument(help="Name of the artifact.")],
    version: VersionOption = None,
    artifact_type: TypeOption = None,
    description: DescriptionOption = None,
    as_json: JsonFlag = False,
) -> None:
    """Declare an artifact with no local files (no integrity guarantee)."""
    with _errors():
        result = _open(context, create=True).register_with_status(
            name=name, version=version, artifact_type=artifact_type, description=description
        )
        if as_json:
            _json({**result.artifact.model_dump(mode="json"), "created": result.created})
            return
        typer.echo("Registered reference" if result.created else "Already registered")
        typer.echo(_describe(result.artifact))


@app.command("list")
def list_command(
    context: typer.Context,
    artifact_type: TypeOption = None,
    as_json: JsonFlag = False,
) -> None:
    """List registered artifacts, optionally filtered by type."""
    with _errors():
        artifacts = _open(context).list_artifacts(artifact_type=artifact_type)
        if as_json:
            _json([a.model_dump(mode="json") for a in artifacts])
        elif not artifacts:
            typer.echo("No artifacts registered yet.")
        else:
            for artifact in artifacts:
                typer.echo(_describe(artifact))


@app.command()
def inspect(context: typer.Context, artifact_id: ArtifactId, as_json: JsonFlag = False) -> None:
    """Show an artifact's metadata and file fingerprints."""
    with _errors():
        origin = _open(context)
        artifact = origin.get(artifact_id)
        files = origin.files(artifact.id)
        if as_json:
            data = artifact.model_dump(mode="json")
            data["files"] = [f.model_dump(mode="json") for f in files]
            _json(data)
            return
        for key, value in artifact.model_dump(mode="json").items():
            typer.echo(f"{key:14} {_safe(str(value)) if value is not None else '-'}")
        for item in files:
            detail = item.sha256 or _safe(item.link_target or "-")
            typer.echo(f"  {item.entry_type:16} {detail}  {_safe(item.path)}")


@app.command()
def record(
    context: typer.Context,
    transformation: Annotated[TransformationType, typer.Argument(help="What was done.")],
    inputs: Annotated[
        list[str] | None, typer.Option("--input", "-i", help="Input artifact ID. Repeatable.")
    ] = None,
    outputs: Annotated[
        list[str] | None, typer.Option("--output", "-o", help="Output artifact ID. Repeatable.")
    ] = None,
    meta: Annotated[
        list[str] | None, typer.Option(help="key=value; value may be JSON. Repeatable.")
    ] = None,
    config: Annotated[
        Path | None, typer.Option(help="JSON object file with configuration metadata.")
    ] = None,
    occurred_at: Annotated[
        str | None, typer.Option(help="ISO 8601 time with a timezone offset.")
    ] = None,
    as_json: JsonFlag = False,
) -> None:
    """Record a transformation linking input artifacts to output artifacts."""
    with _errors():
        event = _open(context).record_transformation(
            transformation,
            input_artifacts=inputs or [],
            output_artifact=outputs or [],
            metadata=_read_metadata(config, meta or []),
            occurred_at=occurred_at,
        )
        if as_json:
            _json(event.model_dump(mode="json"))
            return
        typer.echo(f"Recorded {_describe_event(event)}")


def _read_metadata(config: Path | None, pairs: list[str]) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if config is not None:
        try:
            loaded = json.loads(config.read_text(encoding="utf-8"))
        except (ValueError, RecursionError) as error:
            raise InvalidInputError(f"{config} is not valid JSON: {error}") from error
        if not isinstance(loaded, dict):
            raise InvalidInputError(f"{config} must contain a JSON object")
        data.update(loaded)
    for pair in pairs:
        key, separator, raw = pair.partition("=")
        if not separator or not key:
            raise InvalidInputError(f"--meta expects key=value, got {pair!r}")
        try:
            data[key] = json.loads(raw)
        except (ValueError, RecursionError):
            data[key] = raw
    return data


@app.command()
def provenance(context: typer.Context, artifact_id: ArtifactId, as_json: JsonFlag = False) -> None:
    """Trace where an artifact came from."""
    with _errors():
        history = _open(context).history(artifact_id)
        if as_json:
            _json(history.model_dump(mode="json"))
        else:
            _print_history(history)


def _print_history(history: History) -> None:
    """Print an ancestry tree. Uses a stack so long chains cannot overflow."""
    artifacts = {a.id: a for a in (history.artifact, *history.ancestors)}
    producers: dict[str, list[TransformationEvent]] = {}
    for event in history.events:
        for output in event.outputs:
            producers.setdefault(output, []).append(event)

    shown: set[str] = set()
    stack: list[tuple[int, str | TransformationEvent]] = [(0, history.artifact.id)]
    while stack:
        depth, node = stack.pop()
        indent = "  " * depth
        if isinstance(node, TransformationEvent):
            typer.echo(f"{indent}<- {_describe_event(node)}")
            for key, value in node.metadata.items():
                typer.echo(f"{indent}     {_safe(key)}={_safe(json.dumps(value))}")
            if not node.inputs:
                typer.echo(f"{indent}   (no inputs recorded)")
            stack.extend((depth + 1, item) for item in reversed(node.inputs))
            continue
        repeated = node in shown
        typer.echo(f"{indent}{_describe(artifacts[node])}{' (shown above)' if repeated else ''}")
        if not repeated:
            shown.add(node)
            stack.extend((depth + 1, e) for e in reversed(producers.get(node, [])))

    if not history.events:
        typer.echo("No provenance events recorded.")
    evaluations = [
        e
        for e in history.events
        if e.event_type == TransformationType.EVALUATION and history.artifact.id in e.inputs
    ]
    for event in evaluations:
        typer.echo(f"Evaluated: {_describe_event(event)}")
        for key, value in event.metadata.items():
            typer.echo(f"     {_safe(key)}={_safe(json.dumps(value))}")


def _mermaid(history: History) -> str:
    """Render recorded ancestry as a Mermaid flowchart."""
    artifacts = {item.id: item for item in (history.artifact, *history.ancestors)}
    identifiers = set(artifacts)
    for event in history.events:
        identifiers.update(event.inputs)
        identifiers.update(event.outputs)
    lines = ["flowchart LR"]

    def label(value: str) -> str:
        return escape(value).replace("|", "&#124;")

    for identifier in sorted(identifiers):
        artifact = artifacts.get(identifier)
        name = artifact.label if artifact is not None else identifier
        node = "a_" + identifier
        lines.append(f'    {node}["{label(name)}<br/>{identifier[:16]}"]')
    for event in history.events:
        event_node = "e_" + event.id
        event_label = f"{event.event_type}<br/>{event.id[:16]}"
        lines.append(f'    {event_node}{{"{label(event_label)}"}}')
        for source in event.inputs:
            lines.append(f"    a_{source} --> {event_node}")
        for target in event.outputs:
            lines.append(f"    {event_node} --> a_{target}")
    return "\n".join(lines) + "\n"


@app.command()
def graph(
    context: typer.Context,
    artifact_id: ArtifactId,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write to a new file.")
    ] = None,
) -> None:
    """Export the recorded ancestry graph as Mermaid flowchart syntax."""
    with _errors():
        rendered = _mermaid(_open(context).history(artifact_id))
        if output is None:
            typer.echo(rendered, nl=False)
            return
        with output.open("x", encoding="utf-8") as handle:
            handle.write(rendered)
        typer.echo(f"Wrote {_safe(str(output))}")


@app.command()
def verify(
    context: typer.Context,
    artifact_id: ArtifactId,
    path: Annotated[
        Path | None, typer.Option(help="Verify a copy here instead of the recorded location.")
    ] = None,
    show_all: Annotated[bool, typer.Option("--all", help="Also list unchanged files.")] = False,
    as_json: JsonFlag = False,
) -> None:
    """Re-hash an artifact and report what changed. Exits 1 unless verified."""
    with _errors():
        report = _open(context).verify(artifact_id, path=path)
        if as_json:
            _json(report.model_dump(mode="json"))
        else:
            typer.echo(f"{report.status.upper()}  {report.artifact_id}")
            if report.location:
                typer.echo(f"Checked: {_safe(report.location)}")
            else:
                typer.echo("Reference artifact: there is no fingerprint to check.")
            groups = ["modified", "missing", "added", "unverified"]
            for group in groups + (["unchanged"] if show_all else []):
                for item in getattr(report, group):
                    typer.echo(f"  {group:10} {_safe(item)}")
            typer.echo(", ".join(f"{len(getattr(report, g))} {g}" for g in (*groups, "unchanged")))
    if not report.ok:
        raise typer.Exit(1)


@app.command("verify-evidence")
def verify_evidence_command(
    document: Annotated[Path, typer.Argument(help="Unsigned evidence JSON file.")],
) -> None:
    """Check the content digest of an exported evidence JSON document."""
    with _errors():
        try:
            data = json.loads(document.read_text(encoding="utf-8"))
        except (ValueError, RecursionError) as error:
            raise InvalidInputError(f"{document} is not valid JSON: {error}") from error
        if not isinstance(data, dict):
            raise InvalidInputError("Evidence document must contain a JSON object")
        from openorigin.evidence import verify_evidence_document

        if verify_evidence_document(data):
            typer.echo("VERIFIED  evidence content digest matches")
        else:
            typer.echo("INVALID  evidence format or content digest mismatch")
            raise typer.Exit(1)


@app.command()
def impact(context: typer.Context, artifact_id: ArtifactId, as_json: JsonFlag = False) -> None:
    """List recorded downstream artifacts that a change here may affect."""
    with _errors():
        report = _open(context).impact(artifact_id)
        if as_json:
            _json(report.model_dump(mode="json"))
            return
        typer.echo(f"Source: {_describe(report.source)}")
        typer.echo(f"Potentially affected artifacts: {len(report.artifacts)}")
        for artifact in report.artifacts:
            typer.echo(f"  {_describe(artifact)}")
        for event in report.events:
            typer.echo(f"  via {_describe_event(event)}")


@app.command()
def export(
    context: typer.Context,
    artifact_id: ArtifactId,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write to a new file.")
    ] = None,
) -> None:
    """Export an unsigned JSON evidence record."""
    with _errors():
        text = json.dumps(_open(context).export_evidence(artifact_id), indent=2)
        if output is None:
            typer.echo(text)
            return
        with output.open("x", encoding="utf-8") as handle:  # never overwrite silently
            handle.write(text + "\n")
        typer.echo(f"Wrote {_safe(str(output))}")
