"""Reference implementation of the pipeline section node.smooth_keypoints (draft).

Note:

- Section ID: node.smooth_keypoints.
- Source: skellytracker/core/temporal_processing/keypoint_filtering.py (apply_one_euro_filter,
  apply_kalman_filter) and skellytracker/core/temporal_processing/keypoint_reset_policy.py
  (KeypointResetPolicy.should_reset). This section uses time units: dt in seconds from
  `timestamp_ms`, and durations in milliseconds. The reset of this section clears the filter state
  after a time with no valid point. Today the reset policy resets the temporal state of a detector
  after a number of misses, with a back-off.
- Imported section modules: none.

A case is one sequence of frames. Each frame is a list of instance rows, and each row is a list of
points [x, y]. NaN is a missing value. A frame that is null is an empty input. The node runs on it
with each point missing, after the first frame that is not null. A case can also give these values,
with one item for each frame, null for an empty input:

- `present` with row values of `ROW_PADDING`: one value for each row;
- point values of `POINT_MISSING`: one list for each row, with one value for each point;
- `boxes`, the optional input: one box [cx, cy, w, h, rotation] for each row, or null for a row that
  is not present.

A case with no `z` is a `2d` input. `depth_units` holds the depth units of the z of a `3d` input.
Without it, the only unit is `pixel`.

The result holds the row values and the point values that the case gives.
"""

from __future__ import annotations

import math
from typing import Any

# The params of each method.
DEFAULTS = {"max_gap_ms": None, "max_velocity": None, "reset_after_ms": None, "filter_z": False}
# The filter methods, with the defaults of their params.
METHODS = {
    "one_euro": {"min_cutoff": 1.0, "beta": 0.0, "d_cutoff": 1.0, "derivative_from": "estimate", "speed_unit": "px"},
    "kalman": {"process_noise_pos": 30.0, "process_noise_vel": 2700.0, "measurement_noise": 10.0},
}
# The values of the params that are a choice.
CHOICES = {"derivative_from": ("estimate", "input"), "speed_unit": ("px", "box")}
# With the speed unit `box`, a row with a smaller box size, or with a size that is NaN, skips the filter update (step 7).
MIN_BOX_SIZE = 1e-6
# The initial velocity variance of the Kalman filter, in (px/s)²: 10 (px/frame)² at 30 fps.
INITIAL_VELOCITY_VARIANCE = 9000.0
# The run parameter `fps` (pipeline.running): the timestamps of a `video` run with no timestamps.
DEFAULT_FPS = 30.0
RUNNING_MODES = ("image", "video", "live")
# The row values of a case, and their values on a padding row (pipeline.outputs).
ROW_PADDING = {"instance_score": 0.0, "track_ids": -1, "side": -1}
# The point values of a case, and their values on a missing point (pipeline.outputs).
POINT_MISSING = {"score": 0.0, "raw_score": 0.0, "z": math.nan}


def resolve(params: dict[str, Any]) -> dict[str, Any]:
    """Return the params of the node and of its filter in one mapping, with the defaults, or refuse them."""
    unknown = sorted(set(params) - {"filter"} - set(DEFAULTS))
    if unknown:
        raise ValueError(f"unknown params {unknown}")
    group = params.get("filter", {"method": "one_euro"})
    method = group.get("method")
    if method not in METHODS:
        raise ValueError(f"unknown filter method {method!r}")
    foreign = sorted(set(group) - {"method"} - set(METHODS[method]))
    if foreign:
        raise ValueError(f"the filter method {method} does not take {', '.join(foreign)}")
    for name, values in CHOICES.items():
        if name in group and group[name] not in values:
            raise ValueError(f"{name} must be one of {', '.join(values)}")
    return {**DEFAULTS, **params, **METHODS[method], **group}


def alpha(cutoff: float, dt: float) -> float:
    """The smoothing factor of a low-pass filter: 1 / (1 + 1 / (2 pi cutoff dt)), cutoff in Hz, dt in s."""
    return 1.0 / (1.0 + 1.0 / (2.0 * math.pi * cutoff * dt))


def initial_cov(p: dict[str, Any]) -> list[list[float]]:
    """cov_init = diag(10 measurement_noise, INITIAL_VELOCITY_VARIANCE) (node.smooth_keypoints)."""
    return [[p["measurement_noise"] * 10.0, 0.0], [0.0, INITIAL_VELOCITY_VARIANCE]]


def valid(xy: list[float]) -> bool:
    """A point is valid when its x and its y are not NaN (node.smooth_keypoints)."""
    return not (math.isnan(xy[0]) or math.isnan(xy[1]))


def new_point(values: list[float], t: float, p: dict[str, Any]) -> dict[str, Any]:
    """The state of one point on the first frame of its row (node.smooth_keypoints, step 5).

    `values` holds x and y, and z when the node filters it. `seen` holds, for each axis, the input
    of the last frame on which the axis had a measurement.
    """
    ok = valid(values)
    return {
        "pos": [value if ok else math.nan for value in values],
        "d": [0.0 for _ in values],
        "v": [0.0 for _ in values],
        "cov": [initial_cov(p) for _ in values] if p["method"] == "kalman" else None,
        "t_detected": t if ok else None,
        "seen": [value if ok else math.nan for value in values],
    }


def one_euro_axis(z: float, est: float, previous: float, d: float, dt: float, size: float, p: dict[str, Any]) -> tuple[float, float]:
    """One one-euro update of one axis. Return the new estimate and derivative (node.smooth_keypoints, step 7).

    `previous` is the estimate or the input of the last detection (`derivative_from`). `size` is
    the box size for the speed unit `box`, else 1.
    """
    a_d = alpha(p["d_cutoff"], dt)
    d = a_d * (z - previous) / (size * dt) + (1.0 - a_d) * d
    a = alpha(p["min_cutoff"] + p["beta"] * abs(d), dt)
    return a * z + (1.0 - a) * est, d


def kalman_predict(est: float, v: float, cov: list[list[float]], dt: float, p: dict[str, Any]) -> tuple[float, list[list[float]]]:
    """Predict one axis: est + v dt and F cov F^T + noise dt, F = [[1, dt], [0, 1]] (node.smooth_keypoints)."""
    c01 = cov[0][1] + dt * cov[1][1]
    c00 = cov[0][0] + dt * cov[1][0] + dt * c01 + p["process_noise_pos"] * dt
    c11 = cov[1][1] + p["process_noise_vel"] * dt
    return est + v * dt, [[c00, c01], [cov[1][0] + dt * cov[1][1], c11]]


def kalman_update(pred: float, v: float, cov: list[list[float]], z: float, p: dict[str, Any]) -> tuple[float, float, list[list[float]]]:
    """Update one axis with the measurement z, H = [1, 0] (node.smooth_keypoints)."""
    s = cov[0][0] + p["measurement_noise"]
    g0, g1 = cov[0][0] / s, cov[1][0] / s
    innovation = z - pred
    updated = [
        [(1.0 - g0) * cov[0][0], (1.0 - g0) * cov[0][1]],
        [cov[1][0] - g1 * cov[0][0], cov[1][1] - g1 * cov[0][1]],
    ]
    return pred + g0 * innovation, v + g1 * innovation, updated


def step_point(s: dict[str, Any], values: list[float], t: float, dt: float, size: float | None, p: dict[str, Any]) -> list[float]:
    """Filter one point of a row that has a state. Change s and return the output of each axis (node.smooth_keypoints, step 6).

    `values` holds x and y, and z when the node filters it. `size` is the box size of the row for the
    speed unit `box`, or None when the row has no box. The point is `detected` when
    `s["t_detected"]` is `t` after the call.
    """
    x, y = values[:2]
    has_est = not math.isnan(s["pos"][0])
    detected = valid(values)
    if detected and has_est and p["max_velocity"] is not None:
        distance = math.sqrt((x - s["seen"][0]) ** 2 + (y - s["seen"][1]) ** 2)
        detected = distance <= p["max_velocity"] * (t - s["t_detected"]) / 1000.0
    previous = list(s["seen"])  # the inputs of the last detection, before step 6.3 changes them
    if detected:
        s["t_detected"] = t
    gap = p["max_gap_ms"]
    hold = not detected and has_est and gap is not None and t - s["t_detected"] <= gap
    box_unit = p.get("speed_unit") == "box"
    out = []
    for axis, z in enumerate(values):
        # x and y have a measurement and an estimate together. z can be NaN on a detected point (step 11).
        measured = detected and not math.isnan(z)
        est = s["pos"][axis]
        has = not math.isnan(est)
        if measured:
            s["seen"][axis] = z
        if p["method"] == "one_euro":
            if measured and has and box_unit and (size is None or not size >= MIN_BOX_SIZE):
                out.append(z)  # the row has no box size, also for a NaN size: the output is the input, and est and d keep their values
                continue
            if measured and has:
                before = previous[axis] if p["derivative_from"] == "input" else est
                est, s["d"][axis] = one_euro_axis(z, est, before, s["d"][axis], dt, size if box_unit else 1.0, p)
            elif measured:
                est = z
            elif not hold:
                est = math.nan
        elif not has:
            s["v"][axis], s["cov"][axis] = 0.0, initial_cov(p)
            est = z if measured else math.nan
        else:
            predicted, s["cov"][axis] = kalman_predict(est, s["v"][axis], s["cov"][axis], dt, p)
            if measured:
                est, s["v"][axis], s["cov"][axis] = kalman_update(predicted, s["v"][axis], s["cov"][axis], z, p)
            elif hold:
                est = predicted
            else:
                est, s["v"][axis] = math.nan, 0.0
        s["pos"][axis] = est
        out.append(est)
    return out


def timestamps(input: dict[str, Any]) -> list[float]:
    """The timestamp_ms of each frame (node.smooth_keypoints, step 3; pipeline.running, the run parameter fps).

    `live` needs `timestamps_ms`. `video` uses `timestamps_ms` when the case gives it, else
    frame_index × 1000 / fps.
    """
    frames = input["frames"]
    if "timestamps_ms" in input:
        stamps = [float(stamp) for stamp in input["timestamps_ms"]]
    elif input["running_mode"] == "video":
        fps = input.get("fps", DEFAULT_FPS)
        stamps = [index * 1000.0 / fps for index in range(len(frames))]
    else:
        raise ValueError("live needs one timestamp_ms for each frame")
    if len(stamps) != len(frames):
        raise ValueError("a case needs one timestamp_ms for each frame")
    for last, stamp in zip(stamps, stamps[1:]):  # noqa: B905 (one item shorter)
        if not stamp > last:
            raise ValueError("V-node.smooth_keypoints-3: timestamp_ms must increase from frame to frame")
    return stamps


def point_value(key: str, given: float, xy: list[float], detected: bool) -> float:
    """A point value of the output point xy that the node does not filter (node.smooth_keypoints, step 11)."""
    keeps = detected if key == "z" else valid(xy)
    return given if keeps else POINT_MISSING[key]


def box_size(input: dict[str, Any], k: int, i: int) -> float | None:
    """The size (w + h) / 2 of row i of the input `boxes` on frame k, or None for no box (node.smooth_keypoints, step 7)."""
    boxes = input.get("boxes")
    box = boxes[k][i] if boxes is not None and boxes[k] is not None else None
    return None if box is None else (box[2] + box[3]) / 2.0


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Smooth a sequence of keypoint frames (node.smooth_keypoints, Behaviour).

    input holds running_mode, frames, and timestamps_ms (live) or timestamps_ms or fps (video). It
    can also hold present with the row values, the point values and boxes. The result holds
    keypoints, one output frame for each input frame, and each row value and point value of input. A
    row value (step 10) is the value of a present input row, the value of the last present input row
    for a held row, else the padding value. Step 11 gives the point values. With filter_z, z is a
    third axis of the filter.
    """
    p = resolve(params)
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
    if ("boxes" in input) != (p.get("speed_unit") == "box"):
        raise ValueError("V-node.smooth_keypoints-4: the input boxes and the speed unit box need each other")
    filter_z = p["filter_z"]
    if filter_z and ("z" not in input or any(unit != "pixel" for unit in input.get("depth_units", ()))):
        raise ValueError("V-node.smooth_keypoints-6: filter_z needs a 3d input whose z has only the depth unit pixel")
    row_keys = [key for key in ROW_PADDING if key in input]
    point_keys = [key for key in POINT_MISSING if key in input]
    if input["running_mode"] == "image":
        return {"keypoints": input["frames"], **{key: input[key] for key in (*row_keys, *point_keys)}}
    rows: dict[int, Any] = {}
    last_present: dict[int, dict[str, Any]] = {}
    shape: list[int] = []
    last_t: float | None = None
    output = []
    values: dict[str, list[Any]] = {key: [] for key in (*row_keys, *point_keys)}
    for k, (frame, t) in enumerate(zip(input["frames"], timestamps(input))):  # noqa: B905 (the lengths are equal)
        if frame is None and not shape:
            for items in (output, *values.values()):
                items.append(None)
            continue
        empty = frame is None
        dt = math.nan if last_t is None else (t - last_t) / 1000.0
        last_t = t
        if empty:
            frame = [[[math.nan, math.nan] for _ in range(shape[1])] for _ in range(shape[0])]
        shape = [len(frame), len(frame[0])]
        out_frame = []
        for items in values.values():
            items.append([])
        for i, row in enumerate(frame):
            axes = [
                [*xy, math.nan if empty else input["z"][k][i][j]] if filter_z else list(xy)
                for j, xy in enumerate(row)
            ]
            if rows.get(i) is None:
                rows[i] = {"points": [new_point(values, t, p) for values in axes], "t_valid": t}
                filtered = [list(s["pos"][:2]) + list(values[2:]) if valid(values) else [math.nan for _ in values] for s, values in zip(rows[i]["points"], axes)]  # noqa: B905
                out_frame.append([list(xy) for xy in row])
            else:
                size = box_size(input, k, i)
                filtered = [step_point(s, values, t, dt, size, p) for s, values in zip(rows[i]["points"], axes)]  # noqa: B905
                out_frame.append([values[:2] for values in filtered])
            if row_keys and not empty and input["present"][k][i]:
                last_present[i] = {key: input[key][k][i] for key in row_keys}
            # Step 10: the values of the last present input row, also for a held row. An output row with no point is padding.
            given = last_present.get(i, ROW_PADDING) if any(valid(xy) for xy in out_frame[-1]) else ROW_PADDING
            for key in row_keys:
                values[key][-1].append(given[key])
            for key in point_keys:
                values[key][-1].append([
                    point[2] if key == "z" and filter_z
                    else point_value(key, POINT_MISSING[key] if empty else input[key][k][i][j], xy, s["t_detected"] == t)
                    for j, (s, xy, point) in enumerate(zip(rows[i]["points"], out_frame[-1], filtered))  # noqa: B905
                ])
            if any(valid(xy) for xy in row):
                rows[i]["t_valid"] = t
            elif p["reset_after_ms"] is not None and t - rows[i]["t_valid"] >= p["reset_after_ms"]:
                rows[i] = None
        output.append(out_frame)
    return {"keypoints": output, **values}
