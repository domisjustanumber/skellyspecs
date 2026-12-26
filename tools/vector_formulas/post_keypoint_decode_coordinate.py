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
    uses. `input.output` holds `x, y` or `x, y, z` of each keypoint, as the model gives them.
    `input` also holds the values that the Inverse reads, and the two values of the crop.
    """
    space, size = params["coordinate_space"], params["input_size"]
    names = ["x", "y", "z"] if params.get("geometry") == "3d" else ["x", "y"]
    row: list[float] = []
    for values in input["output"]:
        row += post_unprojection.resize_unproject(params["resize"], input, post_unprojection.to_model_pixels(space, values[:2], size))
        if len(names) == 3:
            depth = {"depth_unit": params["depth_unit"], "scale": space, "input_size": size, "resize": params["resize"]}
            row.append(post_keypoint_schema.depth(depth, {**input, "z": values[2]})["z"])
    clamp = {"components": names, "clamp_keypoints": params.get("clamp_keypoints", False)}
    decoded = post_keypoint_schema.run(clamp, {**input, "row": row})
    return post_keypoint_schema.crop_instance(params, {**input, "keypoints": decoded["coordinates"]})
