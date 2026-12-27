"""Reference implementation of the pipeline section node.unique_keypoints (draft).

Note:

- Section ID: node.unique_keypoints.
- Source: the section text tracker-pipelines/nodes/unique_keypoints.md. Its rule follows
  HandLandmarksDeduplicationCalculator of google-ai-edge/mediapipe at 2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f
  (mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc, lines 163 to 224).
- Imported section modules: none. Fixtures: none.

A value is None (an empty input) or one row or None (a padding row) for each instance. A row is a
mapping with `xy` (one [x, y] for each point, NaN for a missing point) and the other values of the row.
"""

from __future__ import annotations

import math
from itertools import combinations
from typing import Any

PARAMS = ("base_points", "distance_ratio", "min_points", "iou_threshold")


def base_length(xy: list[list[float]], base: list[int]) -> float | None:
    """The largest distance between two of the base points, or None when one is missing (node.unique_keypoints, step 3)."""
    points = [xy[index] for index in base]
    if not all(math.isfinite(value) for point in points for value in point):
        return None
    return max(math.dist(p, q) for p, q in combinations(points, 2))


def point_box(xy: list[list[float]]) -> tuple[float, float, float, float]:
    """The box along the image axes around the points that are not missing (node.unique_keypoints, step 4)."""
    points = [point for point in xy if math.isfinite(point[0]) and math.isfinite(point[1])]
    xs, ys = [point[0] for point in points], [point[1] for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def iou(a: tuple[float, float, float, float], b: tuple[float, float, float, float]) -> float:
    """The IoU of two boxes with sorted corners, as the IoU of the sidecar section post.object.selection.nms."""
    inter = max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter) if inter else 0.0


def duplicate(params: dict[str, Any], base: list[int], a: list[list[float]], b: list[list[float]]) -> bool:
    """Tell if the row b is a duplicate of the row a (node.unique_keypoints, steps 5 and 6)."""
    lengths = base_length(a, base), base_length(b, base)
    if lengths[0] is None or lengths[1] is None:
        return False
    limit = params["distance_ratio"] * max(lengths)
    # A NaN distance is not less than the limit, so a missing point is never near.
    near = sum(1 for p, q in zip(a, b, strict=True) if math.dist(p, q) < limit)
    return near >= params["min_points"] and iou(point_box(a), point_box(b)) > params["iou_threshold"]


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Tell which rows stay: each candidate that is a duplicate of no earlier candidate that stays (node.unique_keypoints, Behaviour).

    params holds the four params. input holds point_names (the point names of the input, known at
    load) and keypoints. The result holds present: None for an empty output, else one boolean for
    each row. A row with true is a copy of its input row, and a row with false is a padding row.
    """
    if set(params) != set(PARAMS):
        raise ValueError(f"V-pipeline.graph-7: the node needs exactly the params {list(PARAMS)}")
    names = input["point_names"]
    base_points = params["base_points"]
    if len(base_points) < 2 or len(set(base_points)) != len(base_points) or not set(base_points) <= set(names):
        raise ValueError("V-node.unique_keypoints-1: base_points must hold two or more point names of the input, each one time only")
    if params["min_points"] > len(names):
        raise ValueError("V-node.unique_keypoints-2: min_points is greater than the number of points of the input")
    rows = input["keypoints"]
    if rows is None or all(row is None for row in rows):
        return {"present": None}
    base = [names.index(name) for name in params["base_points"]]
    stay: list[int] = []
    for index, row in enumerate(rows):
        if row is not None and not any(duplicate(params, base, rows[other]["xy"], row["xy"]) for other in stay):
            stay.append(index)
    return {"present": [index in stay for index in range(len(rows))]}
