import shutil

from openorigin import VerificationStatus


def test_unchanged(origin, model_dir):
    report = origin.verify(origin.scan(model_dir).id)
    assert report.status == VerificationStatus.VERIFIED and report.ok
    assert len(report.unchanged) == 3


def test_reports_modified_missing_added_and_unchanged(origin, model_dir):
    artifact = origin.scan(model_dir)
    (model_dir / "weights.bin").write_bytes(b"\x01\x00" * 1000)  # same size
    (model_dir / "config.json").unlink()
    (model_dir / "extra.py").write_text("print()")
    report = origin.verify(artifact.id)
    assert report.status == VerificationStatus.MODIFIED
    assert report.modified == ("weights.bin",)
    assert report.missing == ("config.json",)
    assert report.added == ("extra.py",)
    assert report.unchanged == ("nested/vocab.txt",)


def test_missing_root(origin, model_dir):
    artifact = origin.scan(model_dir)
    shutil.rmtree(model_dir)
    report = origin.verify(artifact.id)
    assert report.status == VerificationStatus.MISSING and len(report.missing) == 3


def test_verify_a_copy_and_a_renamed_file(origin, model_dir, tmp_path):
    folder = origin.scan(model_dir)
    shutil.copytree(model_dir, tmp_path / "copy")
    assert origin.verify(folder.id, path=tmp_path / "copy").ok
    single = origin.scan(model_dir / "weights.bin")
    shutil.copy(model_dir / "weights.bin", tmp_path / "download.bin")
    assert origin.verify(single.id, path=tmp_path / "download.bin").ok
    (tmp_path / "download.bin").write_bytes(b"tampered")
    assert origin.verify(single.id, path=tmp_path / "download.bin").modified == ("weights.bin",)


def test_file_replaced_by_directory(origin, model_dir):
    artifact = origin.scan(model_dir / "config.json")
    (model_dir / "config.json").unlink()
    (model_dir / "config.json").mkdir()
    assert origin.verify(artifact.id).status == VerificationStatus.MODIFIED


def test_unreadable_file_is_never_reported_verified(origin, model_dir, unreadable):
    artifact = origin.scan(model_dir)
    unreadable("weights.bin")
    report = origin.verify(artifact.id)
    assert report.status == VerificationStatus.INCOMPLETE
    assert report.unverified == ("weights.bin",)


def test_external_symlink_content_is_never_reported_verified(origin, model_dir, tmp_path, symlink):
    target = tmp_path / "blob"
    target.write_text("v1")
    symlink(target, model_dir / "blob")
    artifact = origin.scan(model_dir, allow_partial=True)
    target.write_text("v2")
    report = origin.verify(artifact.id)
    assert report.status == VerificationStatus.INCOMPLETE and report.unverified == ("blob",)


def test_repointed_symlink_is_modified(origin, model_dir, symlink):
    symlink("config.json", model_dir / "link")
    artifact = origin.scan(model_dir)
    assert origin.verify(artifact.id).ok
    (model_dir / "link").unlink()
    symlink("weights.bin", model_dir / "link")
    assert origin.verify(artifact.id).modified == ("link",)


def test_reference_is_unverifiable(origin):
    report = origin.verify(origin.register("hosted-model").id)
    assert report.status == VerificationStatus.UNVERIFIABLE and not report.ok


def test_database_inside_the_scanned_tree_is_ignored(tmp_path):
    from openorigin import OpenOrigin

    (tmp_path / "w").write_text("w")
    origin = OpenOrigin(tmp_path / "records.db")
    assert origin.verify(origin.scan(tmp_path).id).ok
