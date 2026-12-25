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
    """Crop score and binary class: one instance of a top-down model with no keypoint score source.

    `params.min_crop_score` is `keypoint.decode.min_crop_score`, and `params.binary_class` is
    `keypoint.binary_class`. Each is present only when the sidecar has the output.
    `input.crop_score` and `input.class_value` are the two output values of the crop.
    `input.keypoints` holds the coordinates of each keypoint after the unprojection.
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
    for point in input["keypoints"]:
        missing = not present or not all(math.isfinite(value) for value in point)
        coordinates.append([math.nan] * len(point) if missing else point)
        scores.append(0.0 if missing else 1.0)
    return {"present": present, "class": name, "coordinates": coordinates, "scores": scores}


def depth(params: dict[str, Any], input: dict[str, Any]) -> dict[str, float]:
    """Depth: `z` of one keypoint in model-input pixels and in source-image pixels.

    `params.depth_unit` is `keypoint.decode.depth_unit`. `params.scale` is the space of the
    decoded coordinates. `params.input_size` is [height, width] of the model input.
    `params.resize` holds the `input.resize` fields that the depth factor uses. `input` holds
    `z` and the values of the resize of the image: `src_w` and `n_w` (letterbox), `src_w`
    (stretch), `s` (fit) or `roi` (affine_crop).
    """
    z = input["z"]
    if params["depth_unit"] != "pixel":
        return {"model_z": z, "source_z": z}
    t_w = params["input_size"][1]
    model_z = z * {"pixel": 1, "normalized_01": t_w, "normalized_11": t_w / 2}[params["scale"]]
    resize = params["resize"]
    method = resize["method"]
    if method == "letterbox":
        factor = input["src_w"] / input["n_w"]
    elif method == "stretch":
        factor = input["src_w"] / t_w
    elif method == "fit":
        factor = 1 / input["s"]
    elif method == "none":
        factor = 1
    else:
        # The crop size of the affine crop, in float32, as its normative steps give it.
        w, h = (np.float32(value) for value in input["roi"][2:4])
        e = np.float32(resize["expand_ratio"])
        w, h = w * e, h * e
        a = np.float32(t_w / params["input_size"][0])
        if resize["maintain_aspect_ratio"] and not w > h * a:
            w = h * a
        factor = float(w) / t_w
    return {"model_z": model_z, "source_z": model_z * factor}
