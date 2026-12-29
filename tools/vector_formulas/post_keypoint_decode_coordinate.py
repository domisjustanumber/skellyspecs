"""Section `post.keypoint.decode.coordinate`: a reading of the section text, not an implementation.

`tools/make_vectors.py` computes the vectors of the section with it. It has the
calling convention of a reference module: `run(params, input) -> expect`. `run`
reads the single-person form: one output `keypoint_coordinates` for one crop. It
joins the formulas of the sections that the form uses: the unprojection, and the
headings "Depth", "Decoded keypoints" and "Crop score and binary class" of the
keypoint schema.
"""

from __future__ import annotations

from typing import Any

from vector_formulas import post_keypoint_schema, post_unprojection


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Single-person form: the decoded keypoints of one crop.

    `params.coordinate_space`, `params.clamp_keypoints`, `params.depth_unit` and
    `params.min_crop_score` are the fields of `keypoint.decode`. `params.geometry` and
    `params.binary_class` are the fields of `keypoint`. `params.input_size` is [height, width]
    of the model input, and `params.resize` holds the `input.resize` fields that the Inverse
    uses. `params.components` is `components` of the output. `input.output` holds the values
    of each keypoint in that order, as the model gives them: `x, y` or `x, y, z` when the
    output has no `components`. `input` also holds the values that the Inverse reads, and the
    two values of the crop.
    """
    space, size = params["coordinate_space"], params["input_size"]
    names = ["x", "y", "z"] if params.get("geometry") == "3d" else ["x", "y"]
    components = params.get("components", names)
    row: list[float] = []
    scores: list[float] = []
    for values in input["output"]:
        value = dict(zip(components, values, strict="components" in params))  # with no `components`, the formula reads no other value of the axis
        row += post_unprojection.resize_unproject(params["resize"], input, post_unprojection.to_model_pixels(space, [value["x"], value["y"]], size))
        if len(names) == 3:
            depth = {"depth_unit": params["depth_unit"], "scale": space, "input_size": size, "resize": params["resize"]}
            row.append(post_keypoint_schema.depth(depth, {**input, "z": value["z"]})["z"])
        if "score" in value:
            scores.append(value["score"])
    clamp = {"components": names, "clamp_keypoints": params.get("clamp_keypoints", False)}
    decoded = post_keypoint_schema.run(clamp, {**input, "row": row})
    scored = {"scores": scores} if "score" in components else {}
    return post_keypoint_schema.crop_instance(params, {**input, "keypoints": decoded["coordinates"], **scored})
