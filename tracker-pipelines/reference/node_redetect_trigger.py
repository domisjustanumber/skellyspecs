"""Reference implementation of the pipeline section node.redetect_trigger (draft).

Note:

- Section ID: node.redetect_trigger.
- Source: skellytracker/core/temporal_processing/bbox_policy.py (BBoxPolicy.should_redetect, its
  checks and predict_bbox_from_keypoints) and skellytracker/core/tracker/detection_stage.py
  (DetectionStage.run). Today the boxes have no rotation. The check box_missing is new in the section.
- Imported section modules: none.

A case is one sequence of frames. Each frame holds frame_index, previous_keypoints and previous_boxes.
previous_keypoints is a list of instance rows, and each row is a list of points [x, y, score] or
null (the row is not present). previous_boxes is a list of instance rows, and each row is a box
[cx, cy, w, h, rotation] or null (the row is not present). An input that is null is empty. A frame
with no previous_keypoints key has previous_keypoints not connected. The result is True for each
frame where the node gives true (the flag redetect).
"""

from __future__ import annotations

import math
from typing import Any

FIELDS = {
    "min_keypoint_score": {"threshold": 0.3},
    "keypoints_within_bbox_ratio": {"threshold": 0.5},
    "bbox_area_collapse": {"min_area_ratio": 0.25, "expand_ratio": 1.10, "min_score": 0.0},
    "box_missing": {},
}
RUNNING_MODES = ("image", "video", "live")


def resolve_check(check: dict[str, Any]) -> dict[str, Any]:
    """Return one fitness check with its defaults, or refuse it (V-pipeline.graph-7)."""
    name = check.get("check")
    if name not in FIELDS:
        raise ValueError(f"unknown fitness check {name!r}")
    foreign = sorted(set(check) - {"check"} - set(FIELDS[name]))
    if foreign:
        raise ValueError(f"the check {name} has no field {foreign}")
    empty = sorted(key for key, value in check.items() if value is None)
    if empty:
        raise ValueError(f"the check {name} has no value for {empty}")
    return {**FIELDS[name], **check}


def valid(point: list[float]) -> bool:
    """A point is valid when x and y are not NaN (node.redetect_trigger)."""
    return not (math.isnan(point[0]) or math.isnan(point[1]))


def inside(point: list[float], roi: list[float]) -> bool:
    """True when the point is in the box, edges included (node.redetect_trigger)."""
    cx, cy, w, h, rotation = roi
    dx, dy = point[0] - cx, point[1] - cy
    u = math.cos(rotation) * dx + math.sin(rotation) * dy
    v = -math.sin(rotation) * dx + math.cos(rotation) * dy
    return abs(u) <= w / 2.0 and abs(v) <= h / 2.0


def area_collapsed(row: list[list[float]], roi: list[float], check: dict[str, Any]) -> bool:
    """The check bbox_area_collapse for one row with a box (node.redetect_trigger)."""
    points = [p for p in row if valid(p) and (check["min_score"] <= 0 or p[2] >= check["min_score"])]
    if not points:
        return True
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    width, height = max(xs) - min(xs), max(ys) - min(ys)
    if width <= 0 or height <= 0:
        return True
    grow = check["expand_ratio"]
    expected = roi[2] * roi[3]
    return expected > 0 and width * grow * height * grow < check["min_area_ratio"] * expected


def fails(
    check: dict[str, Any], row: list[list[float]] | None, roi: list[float] | None, connected: bool
) -> bool:
    """True when one fitness check fails for one instance row (node.redetect_trigger, Behaviour).

    connected is True when previous_keypoints is connected. A row of None is missing.
    """
    kind = check["check"]
    if kind == "box_missing":
        return roi is None
    if row is None:
        return kind == "bbox_area_collapse" and connected and roi is not None
    points = [p for p in row if valid(p)]
    if kind == "min_keypoint_score":
        return bool(points) and sum(p[2] for p in points) / len(points) < check["threshold"]
    if roi is None:
        return False
    if kind == "keypoints_within_bbox_ratio":
        return bool(points) and sum(inside(p, roi) for p in points) / len(points) < check["threshold"]
    return area_collapsed(row, roi, check)


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Decide for each frame of a sequence if a new detection is needed (node.redetect_trigger, Behaviour).

    input holds running_mode and frames. The result holds triggered, one boolean for each frame.
    """
    unknown = sorted(set(params) - {"max_frames_without_redetect", "fitness_checks"})
    if unknown:
        raise ValueError(f"unknown params {unknown}")
    if "max_frames_without_redetect" not in params:
        raise ValueError("the param max_frames_without_redetect is required")
    maximum = params["max_frames_without_redetect"]
    checks = [resolve_check(check) for check in params.get("fitness_checks", [])]
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
    last = None
    triggered = []
    for frame in input["frames"]:
        n = frame["frame_index"]
        if input["running_mode"] == "image" or last is None or n - last >= maximum:
            hit = True
        else:
            keypoints, boxes = frame.get("previous_keypoints"), frame["previous_boxes"]
            count = max(len(keypoints or []), len(boxes or []))
            hit = any(
                fails(
                    check,
                    keypoints[i] if keypoints is not None and i < len(keypoints) else None,
                    boxes[i] if boxes is not None and i < len(boxes) else None,
                    "previous_keypoints" in frame,
                )
                for check in checks
                for i in range(max(count, 1))
            )
        if hit:
            last = n
        triggered.append(hit)
    return {"triggered": triggered}
