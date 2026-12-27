"""Reference implementation of the pipeline section node.union_boxes (draft).

Note:

- Section ID: node.union_boxes.
- Source: the section text tracker-pipelines/nodes/union_boxes.md. Its rule `keep: first` follows
  HandAssociationCalculator of google-ai-edge/mediapipe at 2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f
  (mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc, lines 82 to 113).
  Its rule `keep: last` follows AssociationCalculator of the same commit
  (mediapipe/calculators/util/association_calculator.h, lines 130 to 202).
- Imported section modules: none. Fixtures: none.

A value is None (an empty input) or one row or None (a padding row) for each instance. A row is a
mapping with `box` ([cx, cy, w, h, rotation]) and the other values of the row.
"""

from __future__ import annotations

from typing import Any

# The params of UnionBoxesParams in tracker-pipelines/reference/pipeline_config.py: those with no default, and the default.
REQUIRED = ("keep", "max_instances", "image_overlap_test")
DEFAULTS = {"iou_threshold": 0.5}


def upright(box: list[float]) -> tuple[float, float, float, float]:
    """The corners of the upright box of a row: the rotation is not used (node.union_boxes, step 3)."""
    cx, cy, w, h = box[:4]
    return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2


def iou(a: list[float], b: list[float]) -> float:
    """The IoU of the upright boxes of two rows, as the IoU of the sidecar section post.object.selection.nms."""
    ax1, ay1, ax2, ay2 = upright(a)
    bx1, by1, bx2, by2 = upright(b)
    ax1, ax2, ay1, ay2 = min(ax1, ax2), max(ax1, ax2), min(ay1, ay2), max(ay1, ay2)
    bx1, bx2, by1, by2 = min(bx1, bx2), max(bx1, bx2), min(by1, by2), max(by1, by2)
    inter = max(0.0, min(ax2, bx2) - max(ax1, bx1)) * max(0.0, min(ay2, by2) - max(ay1, by1))
    return inter / ((ax2 - ax1) * (ay2 - ay1) + (bx2 - bx1) * (by2 - by1) - inter) if inter else 0.0


def output_schema(params: dict[str, Any], input: dict[str, Any]) -> dict[str, bool]:
    """The field `tracked` of the output schema: false, whatever `input.tracked` of the inputs is (node.union_boxes, step 6)."""
    return {"tracked": False}


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Give the candidates that stay by the rule of `keep`, in candidate order (node.union_boxes, Behaviour).

    params holds keep, max_instances and image_overlap_test, and optionally iou_threshold.
    input holds `values`, one value for each item of the `inputs` list, and optionally
    `running_mode` (`video` when absent). With the mode `image` and `image_overlap_test: false`,
    each candidate stays. The result holds boxes: None for an empty output, else max_instances
    rows, each a copy of its candidate or None for a padding row.
    """
    unknown = sorted(set(params) - {*REQUIRED, *DEFAULTS})
    if unknown or params.get("keep") not in ("first", "last") or not set(REQUIRED) <= set(params):
        raise ValueError(f"V-pipeline.graph-7: keep must be first or last, {REQUIRED} have no default, and the node has no param {unknown}")
    params = {**DEFAULTS, **params}
    items = [[row for row in value or [] if row is not None] for value in input["values"]]
    candidates = [row for item in items for row in item]

    def overlap(a: dict[str, Any], b: dict[str, Any]) -> bool:
        return iou(a["box"], b["box"]) > params["iou_threshold"]

    if not params["image_overlap_test"] and input.get("running_mode") == "image":
        stay = candidates
    elif params["keep"] == "last":
        stay = [row for index, row in enumerate(candidates) if not any(overlap(row, later) for later in candidates[index + 1 :])]
    else:
        stay = list(items[0]) if items else []
        for row in candidates[len(stay) :]:
            if not any(overlap(row, other) for other in stay):
                stay.append(row)
    if not stay:
        return {"boxes": None}
    rows = stay[: params["max_instances"]]
    return {"boxes": rows + [None] * (params["max_instances"] - len(rows))}
