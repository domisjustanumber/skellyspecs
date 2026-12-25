"""Section `post.keypoint.schema`: a reading of the section text, not an implementation.

`tools/make_vectors.py` computes the vectors of the section with it. It has the
calling convention of a reference module: `run(params, input) -> expect`, and a
refusal of the spec raises `ValueError`. It reads only the heading "Decoded
keypoints": the score of a keypoint with no score source, the keypoint clamp and
the missing rule. It has no unprojection and no score map.
"""

from __future__ import annotations

import math
from typing import Any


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
