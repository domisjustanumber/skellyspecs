"""Reference implementation of the pipeline section node.smooth_boxes (draft).

Note:

- Section ID: node.smooth_boxes.
- Source: apply_bbox_one_euro of the skellytracker branch sfn26
  (decisions/entries/RA0E-built-in-box-behaviour-of-sfn26.md). Its boxes have no rotation.
- Imported section modules: none.

A case is one sequence of frames. Each frame is a list of instance rows, and each row is a box
[cx, cy, w, h, rotation] or null (the row is not present). A frame that is null is an empty input:
the node does not run. A case also has timestamps_ms, the timestamp_ms of each frame. The running
mode image does not use it.
"""

from __future__ import annotations

import math
from typing import Any

RUNNING_MODES = ("image", "video", "live")
# The filter methods, with the defaults of their params (OneEuroBoxFilter in pipeline_config.py).
METHODS = {"one_euro": {"min_cutoff": 3.0, "beta": 0.02, "d_cutoff": 1.0}}
RESET_AFTER_MS = 500.0


def alpha(cutoff: float, dt: float) -> float:
    """1 / (1 + 1 / (2 pi x cutoff x dt)) (node.smooth_keypoints, Behaviour step 7)."""
    return 1.0 / (1.0 + 1.0 / (2.0 * math.pi * cutoff * dt))


def one_euro_row(state: dict[str, Any] | None, roi: list[float], t: float, params: dict[str, Any]) -> dict[str, Any]:
    """Return the new state of one row for a present box (node.smooth_boxes, Behaviour steps 5 and 6).

    The state holds est and d of the corners [x1, y1, x2, y2] and t_prev.
    """
    cx, cy, w, h = roi[:4]
    corners = [cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0]
    if state is None or t - state["t_prev"] > params["reset_after_ms"]:
        return {"est": corners, "d": [0.0] * 4, "t_prev": t}
    dt = (t - state["t_prev"]) / 1000.0
    if dt <= 0:
        raise ValueError("V-node.smooth_keypoints-3: timestamp_ms must increase from frame to frame")
    est, d = [], []
    for z, before, slope in zip(corners, state["est"], state["d"]):  # noqa: B905 (four values)
        a_d = alpha(params["d_cutoff"], dt)
        slope = a_d * (z - before) / dt + (1.0 - a_d) * slope
        a = alpha(params["min_cutoff"] + params["beta"] * abs(slope), dt)
        est.append(a * z + (1.0 - a) * before)
        d.append(slope)
    # Step 6.2: exchange the estimates of two corners that crossed. The derivatives do not move.
    if est[0] > est[2]:
        est[0], est[2] = est[2], est[0]
    if est[1] > est[3]:
        est[1], est[3] = est[3], est[1]
    return {"est": est, "d": d, "t_prev": t}


def box_of(state: dict[str, Any], rotation: float) -> list[float]:
    """The box of the corner estimates, with the rotation of the input (node.smooth_boxes, step 6.3)."""
    x1, y1, x2, y2 = state["est"]
    return [(x1 + x2) / 2.0, (y1 + y2) / 2.0, x2 - x1, y2 - y1, rotation]


def resolve(params: dict[str, Any]) -> dict[str, Any]:
    """Return the params of the node and of its filter in one mapping, with the defaults, or refuse them."""
    unknown = sorted(set(params) - {"filter", "reset_after_ms"})
    if unknown:
        raise ValueError(f"unknown params {unknown}")
    group = params.get("filter", {"method": "one_euro"})
    method = group.get("method")
    if method not in METHODS:
        raise ValueError(f"unknown filter method {method!r}")
    foreign = sorted(set(group) - {"method"} - set(METHODS[method]))
    if foreign:
        raise ValueError(f"the filter method {method} does not take {', '.join(foreign)}")
    return {"reset_after_ms": RESET_AFTER_MS, **params, **METHODS[method], **group}


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Smooth a sequence of box frames (node.smooth_boxes, Behaviour).

    input holds running_mode, frames and timestamps_ms. The result holds boxes, one output frame for
    each input frame.
    """
    values = resolve(params)
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
    if input["running_mode"] == "image":
        return {"boxes": input["frames"]}
    states: dict[int, dict[str, Any]] = {}
    output = []
    for frame, t in zip(input["frames"], input["timestamps_ms"], strict=True):
        if frame is None:
            # Step 2: an empty input clears the state of each row.
            states.clear()
            output.append(None)
            continue
        out_frame = []
        for i, roi in enumerate(frame):
            if roi is None:
                # Step 4: a row that is not present clears its state.
                states.pop(i, None)
                out_frame.append(None)
                continue
            states[i] = one_euro_row(states.get(i), roi, t, values)
            out_frame.append(box_of(states[i], roi[4]))
        output.append(out_frame)
    return {"boxes": output}
