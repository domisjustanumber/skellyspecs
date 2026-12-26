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
    """7 points with no score array (ADR-5DVQ): `final_limit` needs `keypoint`, and each raw array needs its limit."""
    keypoints = np.full((2, 7, 2), np.nan, dtype=np.float32)
    folder = parity_folder(tmp_path, a__final_row_keypoints=keypoints, a__raw_output0=np.zeros((3, 26), dtype=np.float32))
    assert parity_check.parity_problems(folder) == [
        "m.fp32.npz: raw_limit must have the key output0: the limit of the array <item key>__raw_output0",
        "m.fp32.npz: final_limit must have the key keypoint: the limit of the array <item key>__final_row_keypoints",
    ]
    # A raw limit for each kind of column of a packed output is a mapping, and the check reads no key of it.
    manifest = yaml.safe_load((folder / "parity.yaml").read_text(encoding="utf-8"))
    manifest["files"][0]["raw_limit"] = {"output0": {"box": 0.05, "score": 0.0001, "keypoint": 0.05}}
    manifest["files"][0]["final_limit"] |= {"keypoint": 0.00003}
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    assert parity_check.parity_problems(folder) == []
    # The gate does not look at an image that `inputs` does not list.
    manifest["files"][0]["inputs"] = {}
    (folder / "parity.yaml").write_text(yaml.safe_dump(manifest), encoding="utf-8")
    assert parity_check.parity_problems(folder) == ["m.fp32.npz: the item keys of the arrays are not the keys of inputs: ['a']"]


def coordinate_arrays(key: str, crop_score: float) -> dict[str, np.ndarray]:
    """The arrays of one item of a top-down model with the `coordinate` decode: made-up values."""
    return {
        f"{key}__roi": np.array([10.0, 12.0, 30.0, 30.0, 0.5]),  # float64
        f"{key}__raw_landmarks": np.zeros((21, 3), dtype=np.float32),
        f"{key}__raw_flag": np.float32(crop_score),
        f"{key}__final_keypoints": np.zeros((21, 2)),  # float64
        f"{key}__final_depth": np.zeros(21, dtype=np.float32),
        f"{key}__final_crop_score": np.float32(crop_score),
    }


def test_a_whole_file_of_a_reference_on_the_input_tensor(tmp_path: Path) -> None:
    """A top-down model with the `coordinate` decode: two items, and the instance of one is not present (ADR-V2EK)."""
    good = coordinate_arrays("a_roi0", 0.9) | coordinate_arrays("a_roi1", 0.1)
    folder = parity_folder(tmp_path, **good)
    path = folder / "parity.yaml"
    base = yaml.safe_load(path.read_text(encoding="utf-8"))
    named = {"final_keypoints": "lib.map_back, lib 1.0", "final_depth": "lib.Model.forward, lib 1.0", "final_crop_score": "lib.Model.forward, lib 1.0"}
    reference = {
        "upstream_functions": named,
        "input_environment": {"package": "opencv-contrib-python 5.1.0.95", "accelerated_branch": "ippIP AVX2 (l9)", "threads": 1, "system": "Windows, x86-64"},
        "input_check": {"accepted_differences": ["the border repeats the edge"], "inputs": "the pixels of each crop that touch no border", "maximum": 0.0},
    }
    limits = {"keypoint": 0.00026, "depth": 0.00015, "crop_score": 0.000002}

    def problems(arrays: dict = good, final_limit: dict = limits, inputs: tuple = ("a_roi0", "a_roi1"), raw_limit: tuple = ("landmarks", "flag"), **manifest: object) -> list[str]:
        np.savez_compressed(folder / "m.fp32.npz", **arrays)
        base["files"][0] |= {
            "sha256": hashlib.sha256((folder / "m.fp32.npz").read_bytes()).hexdigest(), "final_limit": final_limit,
            "raw_limit": dict.fromkeys(raw_limit, 0.0002), "inputs": {key: "d" * 64 for key in inputs},
        }
        path.write_text(yaml.safe_dump({key: value for key, value in (base | reference | manifest).items() if value is not None}), encoding="utf-8")
        return parity_check.parity_problems(folder)

    assert problems() == []
    assert problems(upstream_functions={**named, "final_classes": "constant: one class"})[0].startswith("m.fp32.npz: upstream_functions must have exactly one key")
    assert problems(upstream_functions={**named, "final_boxes": "lib.nms, lib 1.0"}) == [
        "m.fp32.npz: upstream_functions must have exactly one key for each kind of final array: ['final_crop_score', 'final_depth', 'final_keypoints']"
    ]
    for bad in ({}, [], "lib.nms", {"final_keypoints": ""}, {"raw_rows": "lib.nms"}):
        assert problems(upstream_functions=bad) == ["parity.yaml upstream_functions must map each kind of final array, for example final_boxes, to the name of its upstream function"]
    # The three keys of the reference come together.
    assert problems(input_check=None) == [f"parity.yaml must have each of {sorted(parity_check.PARITY_OPTIONAL_KEYS)}, or none of them"]
    assert problems(upstream_functions=None, input_environment=None, input_check=None) == ["m.fp32.npz: a file of a top-down model with the coordinate decode needs upstream_functions"]
    assert problems(input_environment={**reference["input_environment"], "threads": 28})[0].startswith("parity.yaml input_environment must have exactly the keys")
    assert problems(input_check={**reference["input_check"], "maximum": 0.68})[0].startswith("parity.yaml input_check must have exactly the keys")
    assert problems(input_check={**reference["input_check"], "accepted_differences": []})[0].startswith("parity.yaml input_check must have exactly the keys")
    # The arrays and the limits of the form.
    assert problems(final_limit={"bins": 1}) == ["m.fp32.npz: final_limit must have exactly the keys ['crop_score', 'depth', 'keypoint']: keypoint, and one for each other kind of final array"]
    assert problems(inputs=("a_roi0",)) == ["m.fp32.npz: the item keys of the arrays are not the keys of inputs: ['a_roi1']"]
    assert problems(raw_limit=("landmarks",)) == ["m.fp32.npz: raw_limit must have the key flag: the limit of the array <item key>__raw_flag"]
    for kind in ("roi", "raw_landmarks", "final_depth"):
        assert problems({name: array for name, array in good.items() if name != f"a_roi1__{kind}"}) == [f"m.fp32.npz: each item must have the array <item key>__{kind}: ['a_roi1']"]
    assert problems({name: array for name, array in good.items() if not name.endswith("__roi")}) == ["m.fp32.npz: the file must have the array <item key>__roi"]
    assert problems(good | {"a_roi0__roi": good["a_roi0__roi"][:4].astype(np.float32)}) == ["m.fp32.npz: a_roi0__roi must be float64 with the shape (5)"]
    assert problems(good | {"a_roi1__final_keypoints": np.zeros((21, 2), dtype=np.float32)}) == ["m.fp32.npz: a_roi1__final_keypoints must be float64 with the shape (P, 2)"]
    assert problems(good | {"a_roi1__final_keypoints": np.zeros((21, 3))}) == ["m.fp32.npz: a_roi1__final_keypoints must be float64 with the shape (P, 2)"]


def test_the_decision_of_the_package_must_be_the_rule_on_the_stored_value() -> None:
    """Checks 1 and 2 of the gate of a top-down model with the `coordinate` decode (ADR-V2EK)."""
    passes = parity_check.decision_passes
    assert passes(0.9, 0.5, 2e-6, True) and passes(0.05, 0.5, 2e-6, False) and passes(float("nan"), 0.5, 2e-6, False)
    assert not passes(0.05, 0.5, 2e-6, True)  # a package with no padding row: it gives each instance as present
    assert not passes(0.9, 0.5, 1e-4, False) and not passes(0.1, 0.5, 1e-4, True)  # an inverted class
    assert passes(0.500001, 0.5, 2e-6, False) and passes(0.500001, 0.5, 2e-6, True)  # within the limit of the threshold
    assert not passes(0.50001, 0.5, 2e-6, False)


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
        f"parity.yaml must have exactly the keys {sorted(parity_check.PARITY_KEYS)}, with parity_format 2; {sorted(parity_check.PARITY_OPTIONAL_KEYS)} is optional"
    ]
    (folder / "parity.yaml").write_text("parity_format: 3\n", encoding="utf-8")
    assert parity_check.parity_problems(folder)[0].startswith("parity.yaml must have exactly the keys")
