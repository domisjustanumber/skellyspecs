"""Reference implementation of the section post.keypoint.decode.heatmap.

Section ID: post.keypoint.decode.heatmap (section file model-sidecars/post/keypoint/decode-heatmap.md).
Source commit: none (no host code). The functions come from the section text.
Imported sections: none. Fixtures: none.

The keypoints that the module returns are in model-input pixels. The unprojection and the rule for a
missing keypoint are in other sections.
"""

from __future__ import annotations

from typing import Any

import numpy as np


def activate(heatmap: np.ndarray, activation: str) -> np.ndarray:
    """post.keypoint.decode.heatmap: the activation of each value, in float32."""
    if activation == "sigmoid":
        return np.asarray(1 / (1 + np.exp(-heatmap)), dtype=np.float32)
    return heatmap


def decode(decode_fields: dict[str, Any], heatmap: np.ndarray, offsets: np.ndarray | None) -> dict[str, np.ndarray]:
    """post.keypoint.decode.heatmap: the cells (B, P, 2), the keypoints (B, P, 2) and the scores (B, P).

    `decode_fields` has the fields of `keypoint.decode`. A cell is (col, row). np.argmax on the flat map
    takes the first cell on a tie, and the first NaN in a map that holds a NaN.
    """
    batch, points, height, width = heatmap.shape
    values = activate(heatmap, decode_fields["score_activation"]).reshape(batch, points, height * width)
    flat = np.argmax(values, axis=-1)
    scores = np.clip(np.take_along_axis(values, flat[..., None], axis=-1)[..., 0], 0, 1)
    cells = np.stack([flat % width, flat // width], axis=-1)
    keypoints = (cells + decode_fields["cell_offset"]) * float(decode_fields["stride"])
    if decode_fields["refinement"] == "offsets":
        if offsets is None or offsets.shape != (batch, 2 * points, height, width):
            raise ValueError("keypoint_offsets must have the shape (B, 2 * P, H, W) of the heatmap")
        pairs = offsets.reshape(batch, points, 2, height * width)
        chosen = np.take_along_axis(pairs, flat[..., None, None], axis=-1)[..., 0]
        keypoints = keypoints + decode_fields["offset_scale"] * chosen.astype(np.float64)
    return {"cells": cells, "keypoints": keypoints, "scores": scores}


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """post.keypoint.decode.heatmap, Behaviour: one case.

    params: the fields of `keypoint.decode`. input: `heatmap` (B, P, H, W) and, with
    `refinement: offsets`, `keypoint_offsets` (B, 2 * P, H, W).
    """
    offsets = input.get("keypoint_offsets")
    result = decode(
        params,
        np.asarray(input["heatmap"], dtype=np.float32),
        None if offsets is None else np.asarray(offsets, dtype=np.float32),
    )
    return {
        "cells": result["cells"].tolist(),
        "keypoints": result["keypoints"].tolist(),
        "scores": result["scores"].astype(np.float64).tolist(),
    }
