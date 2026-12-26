"""Reference implementation of the pipeline section node.union_boxes (draft).

Note:

- Section ID: node.union_boxes.
- Source: the section text tracker-pipelines/nodes/union_boxes.md. Its rule `keep: first` follows
  HandAssociationCalculator of google-ai-edge/mediapipe at 2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f
  (mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc, lines 82 to 113).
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


def depends_on_previous_frame(params: dict[str, Any], input: dict[str, Any]) -> dict[str, bool]:
    """Whether an item of the `inputs` of the node depends on the previous frame (node.union_boxes, step 4).

    input holds `inputs`, the port references of the node, and `nodes`: for each node id of the
    file, the port references of its inputs, with its `run_if`. A reference with `@prev` depends
    on the previous frame. Another reference depends on it when an input of its node does. The
    same-frame edges make no cycle (V-pipeline.graph-4), so the search ends.
    """
    nodes = input["nodes"]

    def depends(ref: str) -> bool:
        return ref.endswith("@prev") or any(depends(other) for other in nodes.get(ref.split(".")[0], []))

    return {"depends": any(depends(ref) for ref in input["inputs"])}


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Give the candidates of the first item, then each later candidate that overlaps no candidate that stays (node.union_boxes, Behaviour).

    params holds keep and max_instances, and optionally iou_threshold. input holds `values`, one
    value for each item of the `inputs` list, and optionally `running_mode` and
    `depends_on_previous_frame` (the result of the function of that name for the node; false
    when absent). With the mode `image` and a true value, each candidate stays. The result
    holds boxes: None for an empty output, else max_instances rows,
    each a copy of its candidate or None for a padding row.
    """
    unknown = sorted(set(params) - {"keep", "max_instances", *DEFAULTS})
    if unknown or params.get("keep") != "first" or "max_instances" not in params:
        raise ValueError(f"V-pipeline.graph-7: keep must be first, max_instances has no default, and the node has no param {unknown}")
    params = {**DEFAULTS, **params}
    items = [[row for row in value or [] if row is not None] for value in input["values"]]
    stay = list(items[0]) if items else []
    test = not (input.get("running_mode") == "image" and input.get("depends_on_previous_frame", False))
    for row in (row for item in items[1:] for row in item):
        if not (test and any(iou(row["box"], other["box"]) > params["iou_threshold"] for other in stay)):
            stay.append(row)
    if not stay:
        return {"boxes": None}
    rows = stay[: params["max_instances"]]
    return {"boxes": rows + [None] * (params["max_instances"] - len(rows))}
