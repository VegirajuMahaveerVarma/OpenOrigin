"""Record a fine-tune -> quantize -> evaluate pipeline and query it.

The "models" are tiny placeholder files; no training happens.
"""

import tempfile
from pathlib import Path

from openorigin import OpenOrigin


def main() -> None:
    with tempfile.TemporaryDirectory() as workspace:
        root = Path(workspace)
        origin = OpenOrigin(root / "openorigin.db")

        # Declared by name only: there are no local files to fingerprint.
        base = origin.register("example-base-model", version="1.0", artifact_type="model")

        def placeholder(filename: str, content: str, kind: str) -> str:
            (root / filename).write_text(content, encoding="utf-8")
            return origin.scan(root / filename, artifact_type=kind).id

        data = placeholder("train.jsonl", '{"text": "hello"}\n', "dataset")
        tuned = placeholder("tuned.bin", "tuned weights", "model")
        small = placeholder("tuned-int8.bin", "quantized weights", "model")

        origin.record_transformation(
            "fine_tuning",
            input_artifacts=[base.id, data],
            output_artifact=tuned,
            metadata={"framework": "pytorch", "epochs": 3},
        )
        origin.record_transformation(
            "quantization", input_artifacts=tuned, output_artifact=small, metadata={"bits": 8}
        )
        origin.record_transformation(
            "evaluation", input_artifacts=small, metadata={"accuracy": 0.5, "note": "made up"}
        )

        history = origin.history(small)
        print("Ancestors:", ", ".join(a.label for a in history.ancestors))
        print("Events:", ", ".join(e.event_type for e in history.events))
        affected = origin.impact(data).artifacts
        print("Affected if the dataset changes:", ", ".join(a.label for a in affected))


if __name__ == "__main__":
    main()
