"""Write the made-up sample of the parity reference files (ADR-YYP7 item 8).

The format is in `model-sidecars/model-addition-workflow/parity.md`, "Reference files". The sample
is for one `object_detector` model with the outputs `boxes` and `scores`, and one made image. No
value comes from a model, an exporter or an upstream library.

Run `uv run --group specs python tools/make_parity_sample.py`. It writes `parity.yaml` and
`s.fp32.npz` into `model-sidecars/examples/parity/`. The bytes of the array file change with each
run, because a zip member holds the time. The arrays do not change.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import yaml

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "model-sidecars" / "examples" / "parity"
SEED = 0
KEY = "flat_gray"
ARRAY_FILE = "s.fp32.npz"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def arrays() -> dict[str, np.ndarray]:
    """Return the arrays of the one image: 5 raw rows and 2 final boxes, from `SEED`."""
    rng = np.random.default_rng(SEED)
    return {
        f"{KEY}__raw_rows": np.arange(5, dtype=np.int32),  # 300 rows or fewer: each row
        f"{KEY}__raw_boxes": rng.uniform(0, 32, (5, 4)).astype(np.float32),
        f"{KEY}__raw_scores": rng.uniform(0, 1, 5).astype(np.float32),
        f"{KEY}__final_boxes": rng.uniform(0, 48, (2, 4)).astype(np.float32),
        f"{KEY}__final_scores": rng.uniform(0, 1, 2).astype(np.float32),
        f"{KEY}__final_classes": np.zeros(2, dtype=np.int32),
    }


def build(folder: Path) -> None:
    """Write the array file and its manifest into `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(folder / ARRAY_FILE, **arrays())
    image = np.full((48, 64, 3), 114, dtype=np.uint8)  # the made image `flat`: uint8, BGR, (H, W, 3)
    tensor = np.full((3, 32, 32), 114, dtype=np.float32)  # a made-up input tensor, with no batch axis
    manifest = {
        "parity_format": 1,
        "exporter": "Example-Exporter",
        "commit": "0" * 40,
        "script": "parity/run_parity.py",
        "upstream": {"library": "example", "version": "0.0.0"},
        "onnx_runtime": "0.0.0",
        "seed": SEED,
        "images": [
            {
                "key": KEY,
                "made": {"op": "flat", "size": [64, 48], "value": 114},
                "pixels_sha256": sha256(image.tobytes()),
                "stop_gap": True,
            }
        ],
        "files": [
            {
                "path": ARRAY_FILE,
                "sha256": sha256((folder / ARRAY_FILE).read_bytes()),
                "raw_limit": {"boxes": 0.05, "scores": 0.0001},
                "final_limit": {"box": 0.01, "score": 0.0001},
                "inputs": {KEY: sha256(tensor.tobytes())},
            }
        ],
    }
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build(SAMPLE_DIR)
