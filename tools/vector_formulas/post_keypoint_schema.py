"""Section `post.keypoint.schema`: a reading of the section text, not an implementation.

`tools/make_vectors.py` computes the vectors of the section with it. It has the
calling convention of a reference module: `run(params, input) -> expect`, and a
refusal of the spec raises `ValueError`. `run` reads only the heading "Decoded
keypoints": the score of a keypoint with no score source, the keypoint clamp and
the missing rule. It has no unprojection and no score map. `crop_instance` reads
the heading "Crop score and binary class", and `depth` reads the heading "Depth".
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from vector_form import defect
from vector_formulas import pre_resize_affine_crop, pre_resize_fit, pre_resize_letterbox


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, list[Any]]:
    """Decoded keypoints: the keypoints of one packed row, after the missing rule.

    `params.components` is `packed_keypoints.components`. `input.row` holds the keypoint
    columns of one row. A keypoint with no `score` component has no score source.
    `params.clamp_keypoints` is `keypoint.decode.clamp_keypoints`. With `true`, `input.src_w`
    and `input.src_h` give the size of the source image.
    """
    components = params["components"]
    names = [name for name in ("x", "y", "z") if name in components]
    row, width = input["row"], len(components)
    coordinates, scores = [], []
    for start in range(0, len(row), width):
        values = dict(zip(components, row[start : start + width], strict=True))
        if params.get("clamp_keypoints"):
            for name, top in (("x", input["src_w"]), ("y", input["src_h"])):
                if not math.isnan(values[name]):  # NaN stays NaN
                    values[name] = min(max(values[name], 0), top)
        point = [values[name] for name in names]
        score = values.get("score", 1.0)
        missing = not score > 0 or not all(math.isfinite(value) for value in point)  # `not score > 0` is true for NaN
        coordinates.append([math.nan] * len(point) if missing else point)
        scores.append(0.0 if missing else score)
    return {"coordinates": coordinates, "scores": scores}


def crop_instance(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Crop score and binary class: one instance of a top-down model.

    `params.min_crop_score` is `keypoint.decode.min_crop_score`, and `params.binary_class` is
    `keypoint.binary_class`. Each is present only when the sidecar has the output.
    `input.crop_score` and `input.class_value` are the two output values of the crop.
    `input.keypoints` holds the coordinates of each keypoint after the unprojection.
    `input.scores` holds the score of the decode of each keypoint. It is absent for a model
    with no keypoint score source: each score is then `1.0`.
    """
    present = True
    if "min_crop_score" in params:
        present = bool(np.float32(input["crop_score"]) > np.float32(params["min_crop_score"]))  # false for NaN
    name = None
    if present and "binary_class" in params:
        value = np.float32(input["class_value"])
        if not np.isnan(value):
            name = params["binary_class"]["high" if value > np.float32(0.5) else "low"]
    coordinates, scores = [], []
    for point, score in zip(input["keypoints"], input.get("scores", [1.0] * len(input["keypoints"])), strict=True):
        missing = not present or not score > 0 or not all(math.isfinite(value) for value in point)  # `not score > 0` is true for NaN
        coordinates.append([math.nan] * len(point) if missing else point)
        scores.append(0.0 if missing else score)
    return {"present": present, "class": name, "coordinates": coordinates, "scores": scores}


def depth(params: dict[str, Any], input: dict[str, Any]) -> dict[str, float]:
    """Depth: `z` of one decoded keypoint, in the unit `keypoint.decode.depth_unit`.

    `params.scale` is the space of the decoded coordinates. `params.input_size` is [height,
    width] of the model input. `params.resize` holds the `input.resize` fields that the depth
    factor uses. `input` holds `z` and the values that the resize of the image reads: `src_w`
    and `src_h`, or `roi` or `bbox_xyxy` for the affine crop.
    """
    z = input["z"]
    if params["depth_unit"] != "pixel":
        return {"z": z}
    t_w = params["input_size"][1]
    z *= {"pixel": 1, "normalized_01": t_w, "normalized_11": t_w / 2}[params["scale"]]
    resize = params["resize"]
    method = resize["method"]
    if method == "letterbox":
        factor = input["src_w"] / pre_resize_letterbox.run(resize, input)["n_w"]
    elif method == "stretch":
        factor = input["src_w"] / t_w
    elif method == "fit":
        factor = 1 / pre_resize_fit.run(resize, input)["scale"]
    elif method == "affine_crop":
        factor = pre_resize_affine_crop.run(resize, {key: input[key] for key in ("roi", "bbox_xyxy") if key in input})["crop_w"] / t_w
    elif method == "none":
        factor = 1
    else:
        defect(f"unknown resize method {method!r}")
    return {"z": z * factor}
