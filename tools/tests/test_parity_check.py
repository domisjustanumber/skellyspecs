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


def test_an_accepted_array_can_have_another_number_of_rows(tmp_path: Path) -> None:
    """The `__accepted_` arrays of an item have the type and the columns of the final arrays, and one number of rows (ADR-DAB4)."""

    def rows(kind: str, count: int) -> dict[str, np.ndarray]:
        return {f"a__{kind}_boxes": np.zeros((count, 4), np.float32), f"a__{kind}_scores": np.zeros(count, np.float32), f"a__{kind}_classes": np.zeros(count, np.int32)}

    def problems(name: str, arrays: dict[str, np.ndarray]) -> list[str]:
        (tmp_path / name).mkdir()
        return parity_check.parity_problems(parity_folder(tmp_path / name, **arrays))

    final, fewer = rows("final", 3), rows("accepted", 2)
    unequal = ["m.fp32.npz: the arrays of a that the gate uses must have the same number of rows: each __accepted_ array, and each __final_ array with no __accepted_ array"]
    assert problems("fewer", final | fewer) == []
    assert problems("more", final | rows("accepted", 4)) == []
    assert problems("only-the-scores", final | {"a__accepted_scores": np.zeros(3, np.float32)}) == []
    assert problems("no-classes", final | {name: array for name, array in fewer.items() if "classes" not in name}) == unequal
    assert problems("unequal", final | fewer | {"a__accepted_scores": np.zeros(3, np.float32)}) == unequal
    assert problems("type", final | fewer | {"a__accepted_scores": np.zeros(2)}) == ["m.fp32.npz: a__accepted_scores must have the type and the columns of a__final_scores"]
    assert problems("columns", final | fewer | {"a__accepted_boxes": np.zeros((2, 5), np.float32)}) == ["m.fp32.npz: a__accepted_boxes must have the type and the columns of a__final_boxes"]
    assert problems("no-final", final | fewer | {"a__accepted_box": np.zeros((2, 4), np.float32)}) == ["m.fp32.npz: a__accepted_box takes the place of no array: a__final_box is missing"]
    # The rows of a top-down model are its keypoints: no step can remove one.
    person = {"a__final_keypoints": np.zeros((17, 2), np.float32), "a__accepted_keypoints": np.zeros((16, 2), np.float32)}
    assert problems("person", person) == ["m.fp32.npz: a__accepted_keypoints must have the type and the shape of a__final_keypoints"]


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
    for wrong in ({"keypoint": 0.05, "keypoint_scores": 0.0001}, {"keypoint": 0.05, "keypoint_score": "0.0001"}, {}, -0.05, float("inf"), "0.05", True, None):
        assert raw_problems(wrong) == [f"m.fp32.npz: raw_limit landmarks must be a number of 0 or more, or a mapping from the kinds {kinds} to such numbers"]

    # A model of a chain reference: the record of the chain run, and no final array (ADR-BJ1D).
    # A chain with one final output is the simple case of the form (ADR-DP0T).
    raw = {name: array for name, array in good.items() if "__final_" not in name}
    limit = {"median": 0.1, "p95": 1.0, "missing": 0.005, "extra": 0.005, "other_class": 0.005, "depth_median": 0.1, "depth_p95": 1.0}
    measured = {"median": 0.07, "p95": 0.7, "missing": 0.003, "extra": 0.001, "other_class": 0.002, "depth_median": 0.06, "depth_p95": 0.4}
    # `missing` is (upstream - pairs) / upstream, and `extra` is (sidecar - pairs) / upstream.
    counts = {"upstream": 1000, "sidecar": 998, "pairs": 997}
    image = {"limit": {key: 3 * value for key, value in limit.items()}, "measured": {key: 3 * value for key, value in measured.items()}, "counts": {"upstream": 1000, "sidecar": 994, "pairs": 991}}
    stepwise = {"limit": limit, "measured": measured, "counts": counts}
    hands = {
        "model": "hand-landmarks", "upstream_output": "hand_landmarks and handedness", "pairing": "the mean distance of the points, below 20 px, the smallest first",
        "depth": True, "class": True, "parts": {"image": image, "stepwise": stepwise},
    }
    chain = {
        "models": ["palm-detector", "hand-landmarks"], "pipeline": "hands.pipeline.yaml, " + "a" * 64, "inputs": "a recording of 3 files, " + "b" * 64,
        "environment": "program 1.2.2, IMAGE and VIDEO; opencv-python 4.10.0.84", "final_outputs": {"hands.keypoints": hands},
        "controls": [{"value": "the rotation target of the palm box", "wrong": "90 degrees", "measured": {"hands.keypoints": {"stepwise": {"median": 0.06}, "image": {"median": 5.8}}}}],
        "source_checks": [],
    }

    def chain_problems(arrays: dict = raw, final_limit: dict | None = None, **change: object) -> list[str]:
        return problems(arrays, final_limit or {}, chain_check=chain | change)

    def one(**change: object) -> dict:
        """`final_outputs` with a change of the one final output."""
        return {"hands.keypoints": hands | change}

    def part(**change: object) -> dict:
        return one(parts={"image": image, "stepwise": stepwise | change})

    def control(measured: dict) -> list[dict]:
        return [{**chain["controls"][0], "measured": measured}]

    at = "parity.yaml chain_check final_outputs.hands.keypoints"
    assert chain_problems() == []
    # A pipeline with no `@prev` input has only the part `image`: a control cannot name the other part.
    assert chain_problems(final_outputs=one(parts={"image": image}), controls=control({"hands.keypoints": {"image": {"median": 5.8}}})) == []
    assert chain_problems(final_outputs=one(parts={"image": image}))[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(good, limits) == ["m.fp32.npz: a file of a model of a chain reference has no final array, and its final_limit is {}"]
    # A guard: the final score array is a final array, which the tool of before ADR-P1QC also refused here.
    assert chain_problems(raw | {f"{key}__final_keypoint_scores": np.zeros(21, dtype=np.float32) for key in ("a_roi0", "a_roi1")}) == ["m.fp32.npz: a file of a model of a chain reference has no final array, and its final_limit is {}"]
    assert chain_problems(final_outputs=part(measured={**measured, "p95": 2.0})) == [f"{at} parts.stepwise: the measured p95 is above its limit"]
    assert chain_problems(final_outputs=part(measured={"median": 0.07})) == [f"{at} parts.stepwise: measured must have a number for each key of limit"]
    assert chain_problems(final_outputs=part(limit={"median": 0.1}))[0].startswith(f"{at} parts.stepwise must have limit, measured and counts")
    assert chain_problems(final_outputs=part(limit={**limit, "max": 5}))[0].startswith(f"{at} parts.stepwise must have limit, measured and counts")
    # A limit that is not finite is no limit.
    assert chain_problems(final_outputs=part(limit={**limit, "p95": float("inf")}))[0].startswith(f"{at} parts.stepwise must have limit, measured and counts")
    # A part with no instance of a side, or with no pair, compares nothing (ADR-DP0T): each count is 1 or more.
    for wrong in ({**counts, "upstream": 0}, {**counts, "pairs": 0}, {**counts, "sidecar": 0}, {**counts, "pairs": 999}, {**counts, "pairs": 997.0}, {**counts, "pairs": True}, {"upstream": 1000, "pairs": 997}, {**counts, "frames": 9}, None):
        assert chain_problems(final_outputs=part(counts=wrong)) == [f"{at} parts.stepwise: counts must have a whole number of 1 or more for exactly ['pairs', 'sidecar', 'upstream'], and pairs is not above upstream or sidecar"]
    assert chain_problems(final_outputs=one(parts={"image": image, "stepwise": {"limit": limit, "measured": measured}}))[0].startswith(f"{at} parts.stepwise must have limit, measured and counts")
    # The measured `missing` and `extra` agree with the counts, within one half of the fourth decimal place.
    assert chain_problems(final_outputs=part(counts={"upstream": 1000, "sidecar": 999, "pairs": 996})) == [
        f"{at} parts.stepwise: the measured missing does not agree with counts: (upstream - pairs) / upstream is 0.0040",
        f"{at} parts.stepwise: the measured extra does not agree with counts: (sidecar - pairs) / upstream is 0.0030",
    ]
    rounded = {"upstream": 4876, "sidecar": 4866, "pairs": 4861}  # 15 / 4876 is 0.00308, and 5 / 4876 is 0.00103
    assert chain_problems(final_outputs=part(counts=rounded, measured={**measured, "missing": 0.0031})) == []
    assert chain_problems(final_outputs=part(counts=rounded)) == [f"{at} parts.stepwise: the measured missing does not agree with counts: (upstream - pairs) / upstream is 0.0031"]
    # The depth and the class of a final output need their limits, and a 2D output with one class has none.
    for key in ("depth_median", "other_class"):
        without = {name: value for name, value in limit.items() if name != key}
        assert chain_problems(final_outputs=part(limit=without))[0].startswith(f"{at} parts.stepwise must have limit, measured and counts")
    assert chain_problems(final_outputs=one(depth=False))[0].startswith(f"{at} parts.image must have limit, measured and counts")
    assert chain_problems(final_outputs=one(depth="yes"))[0].startswith(f"{at} must have exactly the keys")
    for empty in ("pairing", "upstream_output"):
        assert chain_problems(final_outputs=one(**{empty: ""}))[0].startswith(f"{at} must have exactly the keys")
    assert chain_problems(final_outputs=one(parts={"stepwise": hands["parts"]["stepwise"]}))[0].startswith(f"{at} parts must have the part image")
    assert chain_problems(final_outputs=one(parts=hands["parts"] | {"free": image}))[0].startswith(f"{at} parts must have the part image")
    assert chain_problems(final_outputs={})[0].startswith("parity.yaml chain_check final_outputs must have one final output or more")
    # The key of a final output is a port of the pipeline file: `<node id>.<port name>`, with no `@prev`.
    for wrong in ("all hands!", "hands.keypoints@prev", "hands", "Hands.keypoints", 7):
        assert chain_problems(final_outputs={wrong: hands})[0].startswith("parity.yaml chain_check final_outputs must have one final output or more")
    for wrong in (["hand-landmarks"], ["palm-detector", "hand-landmarks", "hand-landmarks"]):
        assert chain_problems(models=wrong) == ["parity.yaml chain_check models must list two or more models, each one time"]
    assert chain_problems(controls=[]) == ["parity.yaml chain_check controls must have one negative control or more"]
    # A negative control must fail in one part or more: here it fails in no part.
    assert chain_problems(controls=control({"hands.keypoints": {"stepwise": {"median": 0.09}, "image": {"median": 0.2}}})) == ["parity.yaml chain_check controls[1] fails in no part: no measured quantity is above its limit"]
    # `measured` of a control names the final output, then the part: the form of before ADR-DP0T is refused.
    for wrong in ({"image": {"median": 5.8}}, {"hands.keypoints": {"free": {"median": 5.8}}}, {"face.keypoints": {"image": {"median": 5.8}}}, {"hands.keypoints": {}}):
        assert chain_problems(controls=control(wrong))[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(controls=[{"value": "x", "measured": {"hands.keypoints": {"image": {"median": 5.8}}}}])[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    assert chain_problems(pipeline="")[0].startswith("parity.yaml chain_check must have exactly the keys")
    # The form of before ADR-DP0T, with `pairing`, `final_output` and `parts` of the chain run, is refused.
    old_form = {key: value for key, value in chain.items() if key != "final_outputs"} | {"pairing": hands["pairing"], "final_output": {"depth": True, "class": True}, "parts": hands["parts"]}
    refused = problems(raw, {}, chain_check=old_form)
    assert refused[0].startswith("parity.yaml chain_check must have exactly the keys")
    assert refused[0].endswith("The keys ['final_output', 'pairing', 'parts'] are of the form before ADR-DP0T: final_outputs replaces ['final_output', 'pairing', 'parts']")
    assert "before ADR-DP0T" not in chain_problems(pipeline="")[0]
    # The model of a final output is a model of the chain, and the last model has a final output.
    assert chain_problems(final_outputs=one(model="face-landmarks")) == [f"{at}: model must be a model of models", "parity.yaml chain_check: the last model of models must be the model of one final output or more"]
    assert chain_problems(final_outputs=one(model="palm-detector")) == ["parity.yaml chain_check: the last model of models must be the model of one final output or more"]
    # A control that fails in no part is in `source_checks`, with the line of the upstream source (ADR-5WFS).
    item = {"value": "clamp_boxes", "wrong": "true", "measured": {"hands.keypoints": {"image": image["measured"]}}, "source": "graph.cc, lines 275 to 350"}
    assert chain_problems(source_checks=[item]) == []
    assert chain_problems(source_checks=None) == ["parity.yaml chain_check source_checks must be a list: [] when each control fails"]
    assert problems(raw, {}, chain_check={key: value for key, value in chain.items() if key != "source_checks"})[0].startswith("parity.yaml chain_check must have exactly the keys")
    without = {key: value for key, value in item.items() if key != "source"}
    wrong_measured = ({"hands.keypoints": {"image": {"median": 0.2}}}, {"hands.keypoints": {"free": image["measured"]}}, {"image": image["measured"]})
    for wrong in ({**item, "source": ""}, {**item, "wrong": ""}, without, {**item, "accepted": "x"}, "clamp_boxes", *({**item, "measured": measured_form} for measured_form in wrong_measured)):
        assert chain_problems(source_checks=[wrong])[0].startswith("parity.yaml chain_check source_checks[1] must have exactly the keys")
    assert chain_problems(source_checks=[{**item, "measured": {"hands.keypoints": {"image": {**image["measured"], "p95": 9.0}}}}]) == ["parity.yaml chain_check source_checks[1] fails in a part: it is an item of controls"]
    assert chain_problems(source_checks=[{**item, "value": chain["controls"][0]["value"]}]) == ["parity.yaml chain_check source_checks[1] is also a value of controls, or is two times in source_checks"]
    assert chain_problems(source_checks=[item, item]) == ["parity.yaml chain_check source_checks[2] is also a value of controls, or is two times in source_checks"]

    # A chain with several final outputs (ADR-DP0T): each one has its model, its pairing rule and its limits.
    flat = {key: value for key, value in limit.items() if key in parity_check.CHAIN_QUANTITIES}
    low = {"limit": flat, "measured": {key: value / 2 for key, value in flat.items()}, "counts": {"upstream": 400, "sidecar": 400, "pairs": 399}}
    body = {"model": "body-landmarks", "upstream_output": "pose_landmarks", "pairing": "the one instance of each side", "depth": False, "class": False, "parts": {"image": low}}
    several = {
        "models": ["body-detector", "body-landmarks", "hand-landmarks"],
        "final_outputs": {"body.keypoints": body | {"no_stepwise": "the program does not give the two crop points that body_box.keypoints@prev needs"}, "hands.keypoints": hands},
    }

    def outputs(**change: object) -> dict:
        """`final_outputs` of the chain with two final outputs, with a change of the final output `body.keypoints`."""
        return {"hands.keypoints": hands, "body.keypoints": several["final_outputs"]["body.keypoints"] | change}

    assert chain_problems(**several) == []
    hands_measured = {"stepwise": measured}  # only the final output `hands.keypoints` has the part `stepwise`
    # The limits are those of the final output: a 2D output has no depth limit, and the 3D output keeps its own.
    assert chain_problems(**several | {"final_outputs": outputs(parts={"image": image})})[0].startswith("parity.yaml chain_check final_outputs.body.keypoints parts.image must have limit, measured and counts")
    # A control fails when a quantity of one final output is above the limit of that final output.
    assert chain_problems(**several, controls=control({"body.keypoints": {"image": {"median": 0.2}}, "hands.keypoints": {"image": {"median": 0.2}}})) == []
    assert chain_problems(**several, controls=control({"body.keypoints": {"image": {"median": 0.09}}, "hands.keypoints": {"image": {"median": 0.2}}})) == ["parity.yaml chain_check controls[1] fails in no part: no measured quantity is above its limit"]
    # A source check names each final output of a part: one that it leaves out can be above its limit.
    both = {"body.keypoints": {"image": low["measured"]}, "hands.keypoints": {"image": image["measured"]}}
    assert chain_problems(**several, source_checks=[{**item, "measured": both}]) == []
    assert chain_problems(**several, source_checks=[{**item, "measured": {"hands.keypoints": hands_measured}}]) == []
    assert chain_problems(**several, source_checks=[item]) == ["parity.yaml chain_check source_checks[1] names a part and not each final output of that part: an output that it leaves out can be above its limit"]
    # A final output with no part `stepwise` has the key `no_stepwise` with its reason, and a control cannot name that part.
    assert chain_problems(**several, controls=control({"body.keypoints": {"stepwise": {"median": 5.8}}}))[0].startswith("parity.yaml chain_check controls[1] must have exactly the keys")
    plain = {key: value for key, value in several["final_outputs"]["body.keypoints"].items() if key != "no_stepwise"}
    assert chain_problems(**several | {"final_outputs": {"hands.keypoints": hands, "body.keypoints": plain}}) == ["parity.yaml chain_check: a final output has the part stepwise or no_stepwise, so each one must have one of the two: ['body.keypoints']"]
    # `no_stepwise` is the reason: a string that is not empty.
    for wrong in ("", " ", {"reason": "x"}, True, None):
        assert chain_problems(**several | {"final_outputs": outputs(no_stepwise=wrong)})[0].startswith("parity.yaml chain_check final_outputs.body.keypoints must have exactly the keys")
    assert chain_problems(**several | {"final_outputs": outputs(parts={"image": low, "stepwise": low})}) == ["parity.yaml chain_check final_outputs.body.keypoints has the part stepwise and no_stepwise: only one of the two"]
    # It needs the stepwise run of another final output: a chain run with only the part `image` cannot have the key.
    image_only = {"hands.keypoints": hands | {"parts": {"image": image}, "no_stepwise": "x"}}
    assert chain_problems(final_outputs=image_only, controls=control({"hands.keypoints": {"image": {"median": 5.8}}})) == ["parity.yaml chain_check: no_stepwise needs one final output or more with the part stepwise"]

    # A copy check is beside a part (ADR-DP0T): it has the quantities of that part, and its own limits.
    copy = {"copied": "the crop of each model: image_to_tensor.cc, lines 100 to 180, in place of pre.resize.affine_crop", "code": "parity/upstream_crop.py", "final_outputs": {"body.keypoints": {"image": low}, "hands.keypoints": {"image": image}}}

    def copy_problems(**change: object) -> list[str]:
        return chain_problems(**several, copy_check=copy | change)

    assert copy_problems() == []
    assert copy_problems(final_outputs={"hands.keypoints": {"stepwise": hands["parts"]["stepwise"]}}) == []
    assert copy_problems(final_outputs={"body.keypoints": {"image": {**low, "measured": {**low["measured"], "p95": 2.0}}}}) == ["parity.yaml chain_check copy_check final_outputs.body.keypoints.image: the measured p95 is above its limit"]
    assert copy_problems(final_outputs={"body.keypoints": {"image": image}})[0].startswith("parity.yaml chain_check copy_check final_outputs.body.keypoints.image must have limit, measured and counts")
    # A copy check has its own counts.
    assert copy_problems(final_outputs={"body.keypoints": {"image": {**low, "counts": {**counts, "pairs": 0}}}})[0].startswith("parity.yaml chain_check copy_check final_outputs.body.keypoints.image: counts must have a whole number of 1 or more")
    # It does not replace a part: the final output `body.keypoints` has no part `stepwise`, so it has no copy check there.
    for wrong in ({"stepwise": low}, {}, {"image": low, "free": low}):
        assert copy_problems(final_outputs={"body.keypoints": wrong}) == ["parity.yaml chain_check copy_check final_outputs.body.keypoints must have one part or more of the parts of that final output: a copy check does not replace a part"]
    for wrong in ({"copied": ""}, {"code": ""}, {"final_outputs": {}}, {"final_outputs": {"face.keypoints": {"image": low}}}, {"limit": flat}):
        assert copy_problems(**wrong)[0].startswith("parity.yaml chain_check copy_check must have exactly the keys")
    assert chain_problems(**several, copy_check={key: value for key, value in copy.items() if key != "copied"})[0].startswith("parity.yaml chain_check copy_check must have exactly the keys")
    assert chain_problems(**several, unproven=[])[0].startswith("parity.yaml chain_check must have exactly the keys")

    # A same-frame check is beside the part `stepwise` (ADR-2R1V): the steps that read the port of the final
    # output with `no_stepwise` get the output of the upstream program, and the check has its own limits.
    same = {"port": "body.keypoints", "code": "parity/same_frame.py", "final_outputs": {"hands.keypoints": stepwise}}
    under = "parity.yaml chain_check same_frame_check"

    def same_problems(**change: object) -> list[str]:
        return chain_problems(**several, same_frame_check=same | change)

    def compared(**change: object) -> dict:
        return {"hands.keypoints": stepwise | change}

    assert same_problems() == []
    assert chain_problems(**several, copy_check=copy, same_frame_check=same) == []
    assert same_problems(final_outputs=compared(limit={key: 2 * value for key, value in limit.items()})) == []
    # The port is the port of a final output with `no_stepwise`: a chain run with no such final output has no same-frame check.
    for wrong in ("hands.keypoints", "face.keypoints"):
        assert same_problems(port=wrong) == [f"{under}: port must be the port of a final output with no_stepwise"]
    assert chain_problems(same_frame_check=same | {"port": "hands.keypoints"}) == [f"{under}: port must be the port of a final output with no_stepwise"]
    # A chain run with two final outputs with `no_stepwise` has no same-frame check: only the key makes the finding.
    two = {"final_outputs": several["final_outputs"] | {"feet.keypoints": several["final_outputs"]["body.keypoints"]}}
    assert chain_problems(**several | two) == []
    assert chain_problems(**several | two, same_frame_check=same) == [f"{under}: a chain run with two or more final outputs with no_stepwise has no same-frame check"]
    # It compares another final output, which has the part `stepwise`: it does not replace that part.
    assert same_problems(final_outputs={"body.keypoints": low}) == [f"{under} final_outputs.body.keypoints must be a final output that has the part stepwise: the check does not replace that part"]
    # It has the quantities of that part, and the rules of a part: the limit, and the counts with their two rates.
    assert same_problems(final_outputs=compared(measured={**measured, "p95": 2.0})) == [f"{under} final_outputs.hands.keypoints: the measured p95 is above its limit"]
    assert same_problems(final_outputs={"hands.keypoints": low})[0].startswith(f"{under} final_outputs.hands.keypoints must have limit, measured and counts")
    assert same_problems(final_outputs=compared(counts={"upstream": 1000, "sidecar": 999, "pairs": 996})) == [
        f"{under} final_outputs.hands.keypoints: the measured missing does not agree with counts: (upstream - pairs) / upstream is 0.0040",
        f"{under} final_outputs.hands.keypoints: the measured extra does not agree with counts: (sidecar - pairs) / upstream is 0.0030",
    ]
    for wrong in ({"port": ""}, {"code": ""}, {"final_outputs": {}}, {"final_outputs": {"face.keypoints": stepwise}}, {"copied": "x"}):
        assert same_problems(**wrong)[0].startswith(f"{under} must have exactly the keys")
    assert chain_problems(**several, same_frame_check={key: value for key, value in same.items() if key != "code"})[0].startswith(f"{under} must have exactly the keys")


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
