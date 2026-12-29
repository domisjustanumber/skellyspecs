"""Reference implementation of the pipeline section node.smooth_keypoint_scores (draft).

Note:

- Section ID: node.smooth_keypoint_scores.
- Source: the section text tracker-pipelines/nodes/smooth_keypoint_scores.md. Its blend follows
  LowPassFilter::Apply of google-ai-edge/mediapipe at 2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f
  (mediapipe/util/filtering/low_pass_filter.cc, lines 25 to 36).
- Imported section modules: none. Fixtures: none.

A case is one sequence of frames. A frame is None (an empty input) or a list of instance rows. A row
is None (the row is not present) or a list of points [x, y, score]. NaN is a missing value.
`set_period_frames` is optional: one item for each frame, None or the value that `set_params` gives
to `period_frames` before that frame.
"""

from __future__ import annotations

import math
from typing import Any

RUNNING_MODES = ("image", "video", "live")


def period_of(value: Any) -> int:
    """Return a legal `period_frames`, or refuse the value (V-pipeline.graph-7)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("V-pipeline.graph-7: period_frames must be a whole number that is 1 or more")
    return value


def empty(frame: list[Any] | None) -> bool:
    """Tell if a `keypoints` value is empty: it has no present row (pipeline.graph, Behaviour item 5)."""
    return frame is None or all(row is None for row in frame)


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Blend the score of each point over the frames of a sequence (node.smooth_keypoint_scores, Behaviour).

    params holds period_frames. input holds running_mode and frames, and it can hold
    set_period_frames. The result holds scores: one item for each frame. An item is None for an
    empty output. Else it has one item for each row: None for a padding row, else the output score
    of each point. Each other value of a point and of a row is that of the input.
    """
    if set(params) != {"period_frames"}:
        raise ValueError("V-pipeline.graph-7: the node needs exactly the param period_frames")
    period = period_of(params["period_frames"])
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
    frames = input["frames"]
    image = input["running_mode"] == "image"
    state: dict[tuple[int, int], float] = {}
    output: list[Any] = []
    for frame, new_period in zip(frames, input.get("set_period_frames") or [None] * len(frames), strict=True):
        if new_period is not None:
            # Step 9: a new value changes the weight and no state value.
            period = period_of(new_period)
        if empty(frame):
            # Step 2: the node does not run (pipeline.graph, Behaviour item 6), and the state stays.
            output.append(None)
            continue
        weight = 1.0 / (1.0 + period)
        out_frame: list[Any] = []
        for i, row in enumerate(frame):
            if row is None:
                # Step 7: a row that is not present keeps its state.
                out_frame.append(None)
                continue
            scores = []
            for j, (x, y, score) in enumerate(row):
                if image or math.isnan(x) or math.isnan(y):
                    # Step 1: the mode image keeps no state. Step 6: a point with no measurement passes.
                    scores.append(score)
                    continue
                before = state.get((i, j))
                state[i, j] = score if before is None else weight * score + (1.0 - weight) * before
                scores.append(state[i, j])
            out_frame.append(scores)
        output.append(out_frame)
    return {"scores": output}
