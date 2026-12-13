import pytest

from openorigin.exceptions import ArtifactNotFoundError, CycleError, InvalidInputError


@pytest.fixture
def chain(origin):
    """base + data -> tuned -> quantized, with an evaluation of tuned."""
    ids = {
        name: origin.register(name, artifact_type=kind).id
        for name, kind in [
            ("base", "model"),
            ("data", "dataset"),
            ("tuned", "model"),
            ("quantized", "model"),
            ("bench", "dataset"),
        ]
    }
    origin.record_transformation(
        "fine_tuning",
        input_artifacts=[ids["base"], ids["data"]],
        output_artifact=ids["tuned"],
        metadata={"framework": "pytorch", "epochs": 3},
    )
    origin.record_transformation(
        "quantization", input_artifacts=ids["tuned"], output_artifact=ids["quantized"]
    )
    origin.record_transformation(
        "evaluation", input_artifacts=[ids["tuned"], ids["bench"]], metadata={"f1": 0.9}
    )
    return ids


def test_ancestry(origin, chain):
    history = origin.history(chain["quantized"])
    assert {a.id for a in history.ancestors} == {chain["base"], chain["data"], chain["tuned"]}
    assert [e.event_type for e in history.events] == ["fine_tuning", "quantization"]
    assert history.events[0].metadata == {"framework": "pytorch", "epochs": 3}


def test_history_includes_evaluations_of_the_subject(origin, chain):
    types = [e.event_type for e in origin.history(chain["tuned"]).events]
    assert types == ["fine_tuning", "evaluation"]


def test_impact_follows_recorded_edges(origin, chain):
    report = origin.impact(chain["data"])
    assert {a.id for a in report.artifacts} == {chain["tuned"], chain["quantized"]}
    assert {e.event_type for e in report.events} == {"fine_tuning", "quantization", "evaluation"}
    assert origin.impact(chain["quantized"]).artifacts == ()


def test_sdk_example_without_inputs(origin, model_dir):
    artifact = origin.scan(model_dir)
    event = origin.record_transformation(
        output_artifact=artifact.id, transformation="fine_tuning", metadata={"framework": "x"}
    )
    assert event.outputs == (artifact.id,) and event.inputs == ()


def test_cycles_are_rejected_and_nothing_is_written(origin, chain):
    before = origin.history(chain["quantized"]).events
    for source, target in [("quantized", "base"), ("base", "base")]:
        with pytest.raises(CycleError):
            origin.record_transformation(
                "derivation", input_artifacts=chain[source], output_artifact=chain[target]
            )
    assert origin.history(chain["quantized"]).events == before


@pytest.mark.parametrize(
    "kwargs",
    [
        {"transformation": "training"},
        {"transformation": "evaluation"},
        {"transformation": "magic", "output_artifact": "x"},
        {"transformation": "training", "output_artifact": "x", "metadata": {"a": float("nan")}},
        {"transformation": "training", "output_artifact": "x", "metadata": {"a": object()}},
        {"transformation": "training", "output_artifact": "x", "metadata": {"a": "y" * 70_000}},
        {"transformation": "training", "output_artifact": "x", "occurred_at": "2026-01-01T00:00"},
    ],
)
def test_invalid_events(origin, kwargs):
    with pytest.raises(InvalidInputError):
        origin.record_transformation(**kwargs)


def test_unknown_artifact_is_rejected(origin):
    with pytest.raises(ArtifactNotFoundError):
        origin.record_transformation("training", output_artifact="art_00000000")


def test_evidence_is_deterministic_unsigned_and_path_free(origin, model_dir, chain):
    artifact = origin.scan(model_dir)
    origin.record_transformation(
        "conversion", input_artifacts=chain["quantized"], output_artifact=artifact.id
    )
    first = origin.export_evidence(artifact.id)
    assert first == origin.export_evidence(artifact.id)
    assert first["authenticated"] is False
    assert str(model_dir) not in str(first)
    ids = {a["id"] for a in first["artifacts"]}
    assert all(set(e["inputs"] + e["outputs"]) <= ids for e in first["events"])


def test_evidence_redacts_absolute_link_targets(origin, model_dir, tmp_path, symlink):
    (tmp_path / "private.txt").write_text("x")
    symlink(tmp_path / "private.txt", model_dir / "link")
    artifact = origin.scan(model_dir, allow_partial=True)
    assert "private.txt" not in str(origin.export_evidence(artifact.id))


def test_mermaid_graph_export(tmp_path):
    base = run("register", "base-model", "--type", "model", "--json")
    base_id = json.loads(base.stdout)["id"]
    data_id = json.loads(run("register", "training-data", "--type", "dataset", "--json").stdout)["id"]
    output_id = json.loads(run("register", "tuned-model", "--type", "model", "--json").stdout)["id"]
    run("record", "fine_tuning", "-i", base_id, "-i", data_id, "-o", output_id)

    diagram = run("graph", output_id).stdout
    assert diagram.startswith("flowchart LR")
    assert "fine_tuning" in diagram
    assert f"a_{base_id} --> e_" in diagram
    assert f"a_{data_id} --> e_" in diagram
    assert f"--> a_{output_id}" in diagram

    destination = tmp_path / "lineage.mmd"
    run("graph", output_id, "--output", destination)
    assert destination.read_text(encoding="utf-8") == diagram
    run("graph", output_id, "--output", destination, code=2)
