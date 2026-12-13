"""Register a model directory, verify it, change it, and verify again.

Runs entirely inside a temporary directory.
"""

import tempfile
from pathlib import Path

from openorigin import OpenOrigin


def main() -> None:
    with tempfile.TemporaryDirectory() as workspace:
        model = Path(workspace) / "my-model"
        model.mkdir()
        (model / "config.json").write_text('{"hidden_size": 16}', encoding="utf-8")
        (model / "weights.bin").write_bytes(bytes(1024))

        origin = OpenOrigin(Path(workspace) / "openorigin.db")
        artifact = origin.scan(model, name="demo-model", artifact_type="model")
        print("Registered:", artifact.id)
        print("Before change:", origin.verify(artifact.id).status)

        (model / "weights.bin").write_bytes(b"\x01" * 1024)
        report = origin.verify(artifact.id)
        print("After change:", report.status, list(report.modified))


if __name__ == "__main__":
    main()
