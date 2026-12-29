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
    # A raw limit for each kind of column of a packed output is a mapping, and each key of it is a kind of `RAW_LIMIT_KINDS`.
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


def test_a_whole_file_of_a_top_down_coordinate_model(tmp_path: Path) -> None:
    """A top-down model with the `coordinate` decode: two items, and the instance of one is not present (ADR-BJ1D)."""
    good = coordinate_arrays("a_roi0", 0.9) | coordinate_arrays("a_roi1", 0.1)
    folder = parity_folder(tmp_path, **good)
    path = folder / "parity.yaml"
    base = yaml.safe_load(path.read_text(encoding="utf-8"))
    limits = {"keypoint": 0.00026, "depth": 0.00015, "crop_score": 0.000002}

    def problems(arrays: dict = good, final_limit: dict = limits, inputs: tuple = ("a_roi0", "a_roi1"), raw_limit: tuple = ("landmarks", "flag"), **manifest: object) -> list[str]:
        np.savez_compressed(folder / "m.fp32.npz", **arrays)
        base["files"][0] |= {
            "sha256": hashlib.sha256((folder / "m.fp32.npz").read_bytes()).hexdigest(), "final_limit": final_limit,
            "raw_limit": dict.fromkeys(raw_limit, 0.0002), "inputs": {key: "d" * 64 for key in inputs},
        }
        path.write_text(yaml.safe_dump(base | manifest), encoding="utf-8")
        return parity_check.parity_problems(folder)

    assert problems() == []
    # `chain_check` is the only optional key of the manifest.
    assert problems(upstream_functions={"final_keypoints": "lib.map_back, lib 1.0"})[0].startswith("parity.yaml must have exactly the keys")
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

    # A `score` component (ADR-P1QC): the final score array and `keypoint_score` of `final_limit` come together.
    scores = good | {f"{key}__final_keypoint_scores": np.zeros(21, dtype=np.float32) for key in ("a_roi0", "a_roi1")}
    with_score = ["m.fp32.npz: final_limit must have exactly the keys ['crop_score', 'depth', 'keypoint', 'keypoint_score']: keypoint, and one for each other kind of final array"]
    assert problems(scores, limits | {"keypoint_score": 0.00002}) == []
    assert problems(scores) == with_score
    # A guard: the tool of before ADR-P1QC also refused `keypoint_score` with no score array.
    assert problems(final_limit=limits | {"keypoint_score": 0.00002}) == ["m.fp32.npz: final_limit must have exactly the keys ['crop_score', 'depth', 'keypoint']: keypoint, and one for each other kind of final array"]
    # Its `raw_limit` is a mapping, and the check refuses a value or a key that gives a raw value no limit.
    kinds = sorted(parity_check.RAW_LIMIT_KINDS)

    def raw_problems(value: object) -> list[str]:
        base["files"][0]["raw_limit"] = {"landmarks": value, "flag": 0.0001}
        path.write_text(yaml.safe_dump(base), encoding="utf-8")
        return parity_check.parity_problems(folder)

    assert problems() == []
    assert raw_problems({"keypoint": 0.05, "keypoint_score": 0.0001}) == []  # a guard: the tool of before also permitted it
    for wrong in ({"keypoint": 0.05, "keypoint_scores": 0.0001}, {"keypoint": 0.05, "keypoint_score": "0.0001"}, {}, -0.05, "0.05", True, None):
        assert raw_problems(wrong) == [f"m.fp32.npz: raw_limit landmarks must be a number of 0 or more, or a mapping from the kinds {kinds} to such numbers"]

    # A model of a chain reference: the record of the chain run, and no final array (ADR-BJ1D).
    raw = {name: array for name, array in good.items() if "__final_" not in name}
    limit = {"median": 0.1, "p95": 1.0, "missing": 0.005, "extra": 0.005, "other_class": 0.005, "depth_median": 0.1, "depth_p95": 1.0}
    measured = {"median": 0.07, "p95": 0.7, "missing": 0.003, "extra": 0.001, "other_class": 0.002, "depth_median": 0.06, "depth_p95": 0.4}
    image = {"limit": {key: 3 * value for key, value in limit.items()}, "measured": {key: 3 * value for key, value in measured.items()}}
    chain = {
        "models": ["palm-detector", "hand-landmarks"], "pipeline": "hands.pipeline.yaml, " + "a" * 64, "inputs": "a recording of 3 files, " + "b" * 64,
        "environment": "program 1.2.2, IMAGE and VIDEO; opencv-python 4.10.0.84", "pairing": "the mean distance of the points, below 20 px, the smallest first",
        "final_output": {"depth": True, "class": True}, "parts": {"image": image, "stepwise": {"limit": limit, "measured": measured}},
        "controls": [{"value": "the rotation target of the palm box", "wrong": "90 degrees", "measured": {"stepwise": {"median": 0.06}, "image": {"median": 5.8}}}],
        "source_checks": [],
    }

    def chain_problems(arrays: dict = raw, final_limit: dict | None = None, **change: object) -> list[str]:
        return problems(arrays, final_limit or {}, chain_check=chain | change)

    def part(**change: object) -> dict:
        return {"image": image, "stepwise": {"limit": limit, "measured": measured} | change}

    assert chain_problems() == []
    # A pipeline with no `@prev` input has only the part `image`: a control cannot name the other part.
    image_control = [{**chain["controls"][0], "measured": {"image": {"median": 5.8}}}]
    assert chain_problems(parts={"image": image}, controls=image_control) == []
    assert chain_problems(parts={"image": image})[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(good, limits) == ["m.fp32.npz: a file of a model of a chain reference has no final array, and its final_limit is {}"]
    # A guard: the final score array is a final array, which the tool of before ADR-P1QC also refused here.
    assert chain_problems(raw | {f"{key}__final_keypoint_scores": np.zeros(21, dtype=np.float32) for key in ("a_roi0", "a_roi1")}) == ["m.fp32.npz: a file of a model of a chain reference has no final array, and its final_limit is {}"]
    assert chain_problems(parts=part(measured={**measured, "p95": 2.0})) == ["parity.yaml chain_check parts.stepwise: the measured p95 is above its limit"]
    assert chain_problems(parts=part(measured={"median": 0.07})) == ["parity.yaml chain_check parts.stepwise: measured must have a number for each key of limit"]
    assert chain_problems(parts=part(limit={"median": 0.1}))[0].startswith("parity.yaml chain_check parts.stepwise must have limit and measured")
    assert chain_problems(parts=part(limit={**limit, "max": 5}))[0].startswith("parity.yaml chain_check parts.stepwise must have limit and measured")
    # The depth and the class of the final output need their limits, and a 2D output with one class has none.
    for key in ("depth_median", "other_class"):
        without = {name: value for name, value in limit.items() if name != key}
        assert chain_problems(parts=part(limit=without))[0].startswith("parity.yaml chain_check parts.stepwise must have limit and measured")
    assert chain_problems(final_output={"depth": False, "class": True})[0].startswith("parity.yaml chain_check parts.image must have limit and measured")
    assert chain_problems(final_output={"depth": True})[0].startswith("parity.yaml chain_check must have exactly the keys")
    assert chain_problems(parts={"stepwise": chain["parts"]["stepwise"]})[0].startswith("parity.yaml chain_check parts must have the part image")
    assert chain_problems(parts=chain["parts"] | {"free": image})[0].startswith("parity.yaml chain_check parts must have the part image")
    assert chain_problems(models=["hand-landmarks"]) == ["parity.yaml chain_check models must list two or more models"]
    assert chain_problems(controls=[]) == ["parity.yaml chain_check controls must have one negative control or more"]
    # A negative control must fail in one part or more: here it fails in no part.
    assert chain_problems(controls=[{**chain["controls"][0], "measured": {"stepwise": {"median": 0.09}, "image": {"median": 0.2}}}]) == ["parity.yaml chain_check controls[1] fails in no part: no measured quantity is above its limit"]
    assert chain_problems(controls=[{**chain["controls"][0], "measured": {"free": {"median": 5.8}}}])[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(controls=[{"value": "x", "measured": {"image": {"median": 5.8}}}])[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(pairing="")[0].startswith("parity.yaml chain_check must have exactly the keys")
    # A control that fails in no part is in `source_checks`, with the line of the upstream source (ADR-5WFS).
    item = {"value": "clamp_boxes", "wrong": "true", "measured": {"image": image["measured"]}, "source": "graph.cc, lines 275 to 350"}
    assert chain_problems(source_checks=[item]) == []
    assert chain_problems(source_checks=None) == ["parity.yaml chain_check source_checks must be a list: [] when each control fails"]
    assert problems(raw, {}, chain_check={key: value for key, value in chain.items() if key != "source_checks"})[0].startswith("parity.yaml chain_check must have exactly the keys")
    without = {key: value for key, value in item.items() if key != "source"}
    for wrong in ({**item, "source": ""}, {**item, "wrong": ""}, without, {**item, "accepted": "x"}, "clamp_boxes", {**item, "measured": {"image": {"median": 0.2}}}, {**item, "measured": {"free": image["measured"]}}):
        assert chain_problems(source_checks=[wrong])[0].startswith("parity.yaml chain_check source_checks[1] must have exactly the keys")
    assert chain_problems(source_checks=[{**item, "measured": {"image": {**image["measured"], "p95": 9.0}}}]) == ["parity.yaml chain_check source_checks[1] fails in a part: it is an item of controls"]
    assert chain_problems(source_checks=[{**item, "value": chain["controls"][0]["value"]}]) == ["parity.yaml chain_check source_checks[1] is also a value of controls, or is two times in source_checks"]
    assert chain_problems(source_checks=[item, item]) == ["parity.yaml chain_check source_checks[2] is also a value of controls, or is two times in source_checks"]


def test_the_decision_of_the_package_must_be_the_rule_on_the_stored_value() -> None:
    """Checks 1 and 2 of the gate of a top-down model with the `coordinate` decode (ADR-BJ1D)."""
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
