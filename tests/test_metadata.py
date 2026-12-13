import shutil

import pytest

from openorigin import ArtifactType
from openorigin.exceptions import (
    ArtifactNotFoundError,
    DuplicateArtifactError,
    EmptyArtifactError,
    IncompleteScanError,
    InvalidInputError,
)


@pytest.mark.parametrize(
    "details",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "a\nb"},
        {"version": "x" * 129},
        {"artifact_type": "chatbot"},
    ],
)
def test_invalid_metadata_is_rejected(origin, model_dir, details):
    with pytest.raises(InvalidInputError):
        origin.scan(model_dir, **details)
    assert origin.list_artifacts() == []


def test_stores_metadata(origin, model_dir):
    artifact = origin.scan(
        model_dir, name=" llama ", version="1.0", artifact_type="model", description="base"
    )
    assert origin.get(artifact.id) == artifact
    assert (artifact.name, artifact.version) == ("llama", "1.0")
    assert artifact.artifact_type == ArtifactType.MODEL
    assert artifact.created_at.tzinfo is not None


def test_duplicate_scan_is_idempotent(origin, model_dir):
    first = origin.scan_with_status(model_dir)
    second = origin.scan_with_status(model_dir)
    assert first.created and not second.created
    assert first.artifact == second.artifact
    assert len(origin.list_artifacts()) == 1


def test_identical_content_elsewhere_is_the_same_artifact(origin, model_dir, tmp_path):
    first = origin.scan(model_dir)
    shutil.copytree(model_dir, tmp_path / "copy")
    second = origin.scan(tmp_path / "copy")
    assert second.id == first.id
    assert second.location == first.location  # original still exists, so it is kept


def test_location_moves_when_the_original_disappears(origin, model_dir, tmp_path):
    origin.scan(model_dir)
    model_dir.rename(tmp_path / "moved")
    moved = origin.scan(tmp_path / "moved")
    assert moved.location == str((tmp_path / "moved").resolve())
    assert origin.verify(moved.id).ok


def test_duplicate_can_fill_blanks_but_not_overwrite(origin, model_dir):
    origin.scan(model_dir)
    assert origin.scan(model_dir, name="other", artifact_type="model").name == "other"
    for conflicting in ({"name": "changed"}, {"artifact_type": "dataset"}):
        with pytest.raises(DuplicateArtifactError):
            origin.scan(model_dir, **conflicting)


def test_empty_directory_is_not_registered(origin, tmp_path):
    (tmp_path / "empty").mkdir()
    with pytest.raises(EmptyArtifactError):
        origin.scan(tmp_path / "empty")


def test_partial_content_needs_opt_in(origin, model_dir, unreadable):
    unreadable("weights.bin")
    with pytest.raises(IncompleteScanError, match=r"weights\.bin"):
        origin.scan(model_dir)
    assert origin.scan(model_dir, allow_partial=True).complete is False


def test_reference_artifacts(origin):
    first = origin.register("squad", version="2.0", artifact_type="dataset")
    assert first.id.startswith("ref_") and first.digest is None
    assert origin.register("squad", version="2.0", artifact_type="dataset").id == first.id
    assert origin.register("squad", version="1.1", artifact_type="dataset").id != first.id


def test_lookup_by_prefix(origin, model_dir):
    artifact = origin.scan(model_dir)
    assert origin.get(artifact.id[:12]).id == artifact.id
    for bad in ("art_", "art_zzzzzzzz"):
        with pytest.raises(ArtifactNotFoundError):
            origin.get(bad)
