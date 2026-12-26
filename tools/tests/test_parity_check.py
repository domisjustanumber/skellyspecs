"""The check of the parity files of a model, `tools/parity_check.py`."""

from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
import parity_check
import yaml

# One image of the standard parity image set (ADR-Z6JT).
STANDARD_IMAGE = yaml.safe_load((parity_check.REPO_ROOT / parity_check.PARITY_IMAGES).read_text(encoding="utf-8"))["images"][0]


def parity_folder(tmp_path: Path, **arrays: np.ndarray) -> Path:
    folder = tmp_path / "parity"
    folder.mkdir()
    np.savez_compressed(folder / "m.fp32.npz", **(arrays or {"a__raw_rows": np.arange(3, dtype=np.int32)}))
    manifest = {
        "parity_format": 2, "exporter": "OpenMMLab-Exporter", "commit": "a" * 40, "script": "decisions/scripts/p.py",
        "upstream": {"library": "mmdet", "version": "3.3.0"}, "onnx_runtime": "1.31.1", "seed": 7,
        "images": [{"key": "a", "source": "coco-val2017", "id": STANDARD_IMAGE["id"], "sha256": STANDARD_IMAGE["sha256"], "stop_gap": True},
                   {"key": "b", "made": {"op": "crop", "from": ["a"], "box": [0, 0, 2, 2]}, "pixels_sha256": "c" * 64, "stop_gap": True}],
        "files": [{"path": "m.fp32.npz", "sha256": hashlib.sha256((folder / "m.fp32.npz").read_bytes()).hexdigest(),
                   "raw_limit": {"boxes": 0.05}, "final_limit": {"box": 1.8, "score": 0.02}, "inputs": {"a": "d" * 64}}],
    }
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    return folder


def test_the_parity_check_reads_the_manifest_and_each_array_file(tmp_path: Path) -> None:
    folder = parity_folder(tmp_path)
    assert parity_check.parity_problems(folder) == []
    (folder / "frame.png").write_bytes(b"x")
    (folder / "m.fp32.npz").write_bytes((folder / "m.fp32.npz").read_bytes() + b"\0" * parity_check.PARITY_LIMIT)
    assert parity_check.parity_problems(folder) == [
        "m.fp32.npz: does not have the sha256 of parity.yaml",
        "m.fp32.npz: an array file must be 512 KiB or smaller",
        "m.fp32.npz: not a readable .npz file",
        "frame.png: not parity.yaml and not an array file of parity.yaml",
    ]


def test_the_keypoint_arrays_of_a_one_stage_model_pass(tmp_path: Path) -> None:
    """The check reads no array name: 7 points with no score array (ADR-5DVQ) need no change of the tool."""
    keypoints = np.full((2, 7, 2), np.nan, dtype=np.float32)
    folder = parity_folder(tmp_path, a__final_row_keypoints=keypoints)
    assert parity_check.parity_problems(folder) == []
    # A raw limit for each kind of column of a packed output is a mapping, and the check reads no key of it.
    manifest = yaml.safe_load((folder / "parity.yaml").read_text(encoding="utf-8"))
    manifest["files"][0]["raw_limit"] = {"output0": {"box": 0.05, "score": 0.0001, "keypoint": 0.05}}
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    assert parity_check.parity_problems(folder) == []


def test_a_reference_on_the_input_tensor_names_the_function_of_each_final_array(tmp_path: Path) -> None:
    """The arrays of a top-down model with the `coordinate` decode, with `upstream_functions` (ADR-V2EK)."""
    arrays = {
        "a_roi0__roi": np.array([10.0, 12.0, 30.0, 30.0, 0.5]),  # float64
        "a_roi0__raw_landmarks": np.zeros((21, 3), dtype=np.float32),
        "a_roi0__raw_flag": np.float32(0.9),
        "a_roi0__final_keypoints": np.zeros((21, 2)),  # float64
        "a_roi0__final_depth": np.zeros(21, dtype=np.float32),
        "a_roi0__final_crop_score": np.float32(0.9),
    }
    folder = parity_folder(tmp_path, **arrays)
    path = folder / "parity.yaml"
    manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert parity_check.parity_problems(folder) == []  # a reference on the image: no `upstream_functions`

    def problems(functions: object) -> list[str]:
        path.write_text(yaml.safe_dump({**manifest, "upstream_functions": functions}), encoding="utf-8")
        return parity_check.parity_problems(folder)

    named = {"final_keypoints": "lib.map_back, lib 1.0", "final_depth": "lib.Model.forward, lib 1.0", "final_crop_score": "lib.Model.forward, lib 1.0"}
    assert problems(named) == []
    assert problems({**named, "final_boxes": "lib.nms, lib 1.0"}) == [
        "m.fp32.npz: upstream_functions must have exactly one key for each kind of final array: ['final_crop_score', 'final_depth', 'final_keypoints']"
    ]
    del named["final_depth"]
    assert problems(named)[0].startswith("m.fp32.npz: upstream_functions must have exactly one key")
    for bad in ({}, [], "lib.nms", {"final_keypoints": ""}, {"raw_rows": "lib.nms"}):
        assert problems(bad) == ["parity.yaml upstream_functions must map each kind of final array, for example final_boxes, to the name of its upstream function"]


def test_an_array_file_of_300_kib_is_in_the_limit(tmp_path: Path) -> None:
    """ADR-5NVK: the limit of a parity array file is 512 KiB, not 256 KiB."""
    folder = parity_folder(tmp_path)
    (folder / "m.fp32.npz").write_bytes((folder / "m.fp32.npz").read_bytes() + bytes(300 * 1024))
    assert not [p for p in parity_check.parity_problems(folder) if "KiB or smaller" in p]


def test_the_parity_check_refuses_an_image_that_is_not_in_the_standard_set(tmp_path: Path) -> None:
    """A dataset image needs the id and the sha256 of the list, and `from` of a made image names an image of the list."""
    folder = parity_folder(tmp_path)
    manifest = yaml.safe_load((folder / "parity.yaml").read_text(encoding="utf-8"))
    crop = manifest["images"][1]
    manifest["images"] += [
        {**manifest["images"][0], "key": "wrong-hash", "sha256": "b" * 64},
        {**manifest["images"][0], "key": "wrong-id", "id": -1},
        {**crop, "key": "by-id", "made": {**crop["made"], "from": [STANDARD_IMAGE["id"]]}},
        {**crop, "key": "by-list-key", "made": {**crop["made"], "from": [STANDARD_IMAGE["key"]]}},
        {**crop, "key": "unknown", "made": {**crop["made"], "from": ["wrong-hash"]}},
    ]
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    assert parity_check.parity_problems(folder) == [
        f"parity.yaml images[3] is not an image of {parity_check.PARITY_IMAGES}, with its source, id and sha256",
        f"parity.yaml images[4] is not an image of {parity_check.PARITY_IMAGES}, with its source, id and sha256",
        f"parity.yaml images[7]: from 'wrong-hash' is not an image of {parity_check.PARITY_IMAGES}",
    ]
    assert parity_check.parity_problems(folder, repo=tmp_path) == [f"{parity_check.PARITY_IMAGES} is not a readable list of the standard parity image set"]


def test_the_parity_check_refuses_an_object_array_and_a_bad_manifest(tmp_path: Path) -> None:
    folder = parity_folder(tmp_path, a=np.array([{"x": 1}], dtype=object))
    assert parity_check.parity_problems(folder) == ["m.fp32.npz: a.npy is not a plain array: an array file holds only numeric .npy arrays"]
    (folder / "m.fp32.npz").write_bytes(b"not a zip")
    assert "m.fp32.npz: not a readable .npz file" in parity_check.parity_problems(folder)
    old = {**yaml.safe_load((folder / "parity.yaml").read_text(encoding="utf-8")), "parity_format": 1}
    (folder / "parity.yaml").write_text(yaml.safe_dump(old), encoding="utf-8")
    assert parity_check.parity_problems(folder) == [
        f"parity.yaml must have exactly the keys {sorted(parity_check.PARITY_KEYS)}, with parity_format 2; ['upstream_functions'] is optional"
    ]
    (folder / "parity.yaml").write_text("parity_format: 3\n", encoding="utf-8")
    assert parity_check.parity_problems(folder)[0].startswith("parity.yaml must have exactly the keys")
