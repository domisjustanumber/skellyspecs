"""Reference implementation of the pipeline section node.union_boxes (draft).

Note:

- Section ID: node.union_boxes.
- Source: the section text tracker-pipelines/nodes/union_boxes.md. Its rule `keep: last` follows
  AssociationCalculator of google-ai-edge/mediapipe at b133b0f2004c831c2be004291d3fcf7a378a48f4
  (mediapipe/calculators/util/association_calculator.h, lines 137 to 211).
- Imported section modules: none. Fixtures: none.

A value is None (an empty input) or one row or None (a padding row) for each instance. A row is a
mapping with `box` ([cx, cy, w, h, rotation]) and the other values of the row.
"""

from __future__ import annotations

from typing import Any

# The default of UnionBoxesParams in tracker-pipelines/reference/pipeline_config.py. `keep` and `max_instances` have none.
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
    """Give the candidates that no later candidate overlaps, in candidate order (node.union_boxes, Behaviour).

    params holds keep and max_instances, and optionally iou_threshold. input holds `values`, one
    value for each item of the `inputs` list. The result holds boxes: None for an empty output, else
    max_instances rows, each a copy of its candidate or None for a padding row.
    """
    unknown = sorted(set(params) - {"keep", "max_instances", *DEFAULTS})
    if unknown or params.get("keep") != "last" or "max_instances" not in params:
        raise ValueError(f"V-pipeline.graph-7: keep must be last, max_instances has no default, and the node has no param {unknown}")
    params = {**DEFAULTS, **params}
    candidates = [row for value in input["values"] for row in value or [] if row is not None]
    if not candidates:
        return {"boxes": None}
    stay = [
        row
        for index, row in enumerate(candidates)
        if not any(iou(row["box"], later["box"]) > params["iou_threshold"] for later in candidates[index + 1 :])
    ]
    rows = stay[: params["max_instances"]]
    return {"boxes": rows + [None] * (params["max_instances"] - len(rows))}
