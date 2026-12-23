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
- point values of `POINT_MISSING`: one list for each row, with one value for each point.

The result holds the row values and the point values that the case gives.
"""

from __future__ import annotations

import math
from typing import Any

# The params of each method.
DEFAULTS = {"max_gap_ms": None, "max_velocity": None, "reset_after_ms": None}
# The filter methods, with the defaults of their params.
METHODS = {
    "one_euro": {"min_cutoff": 1.0, "beta": 0.0, "d_cutoff": 1.0},
    "kalman": {"process_noise_pos": 30.0, "process_noise_vel": 2700.0, "measurement_noise": 10.0},
}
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


def new_point(xy: list[float], t: float, p: dict[str, Any]) -> dict[str, Any]:
    """The state of one point on the first frame of its row (node.smooth_keypoints, step 5)."""
    ok = valid(xy)
    return {
        "pos": [xy[0], xy[1]] if ok else [math.nan, math.nan],
        "d": [0.0, 0.0],
        "v": [0.0, 0.0],
        "cov": [initial_cov(p), initial_cov(p)] if p["method"] == "kalman" else None,
        "t_detected": t if ok else None,
        "xy_detected": [xy[0], xy[1]] if ok else None,
    }


def one_euro_axis(z: float, est: float, d: float, dt: float, p: dict[str, Any]) -> tuple[float, float]:
    """One one-euro update of one axis. Return the new estimate and derivative (node.smooth_keypoints)."""
    a_d = alpha(p["d_cutoff"], dt)
    d = a_d * (z - est) / dt + (1.0 - a_d) * d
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


def step_point(s: dict[str, Any], xy: list[float], t: float, dt: float, p: dict[str, Any]) -> list[float]:
    """Filter one point of a row that has a state. Change s and return [x, y] (node.smooth_keypoints, step 6).

    The point is `detected` when `s["t_detected"]` is `t` after the call.
    """
    x, y = xy
    has_est = not math.isnan(s["pos"][0])
    detected = valid(xy)
    if detected and has_est and p["max_velocity"] is not None:
        distance = math.sqrt((x - s["xy_detected"][0]) ** 2 + (y - s["xy_detected"][1]) ** 2)
        detected = distance <= p["max_velocity"] * (t - s["t_detected"]) / 1000.0
    if detected:
        s["t_detected"], s["xy_detected"] = t, [x, y]
    gap = p["max_gap_ms"]
    hold = not detected and has_est and gap is not None and t - s["t_detected"] <= gap
    if p["method"] == "one_euro":
        if detected and has_est:
            out = []
            for axis, z in enumerate((x, y)):
                estimate, s["d"][axis] = one_euro_axis(z, s["pos"][axis], s["d"][axis], dt, p)
                out.append(estimate)
        elif detected:
            out = [x, y]
        elif hold:
            out = list(s["pos"])
        else:
            out = [math.nan, math.nan]
        s["pos"] = out
        return out
    if not has_est:
        s["v"] = [0.0, 0.0]
        s["cov"] = [initial_cov(p), initial_cov(p)]
        s["pos"] = [x, y] if detected else [math.nan, math.nan]
        return list(s["pos"])
    predicted = [kalman_predict(s["pos"][axis], s["v"][axis], s["cov"][axis], dt, p) for axis in (0, 1)]
    s["cov"] = [cov for _, cov in predicted]
    if detected:
        for axis, z in enumerate((x, y)):
            s["pos"][axis], s["v"][axis], s["cov"][axis] = kalman_update(predicted[axis][0], s["v"][axis], s["cov"][axis], z, p)
    elif hold:
        s["pos"] = [position for position, _ in predicted]
    else:
        s["pos"], s["v"] = [math.nan, math.nan], [0.0, 0.0]
    return list(s["pos"])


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
    """A point value of the output point xy (node.smooth_keypoints, step 11)."""
    keeps = detected if key == "z" else valid(xy)
    return given if keeps else POINT_MISSING[key]


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Smooth a sequence of keypoint frames (node.smooth_keypoints, Behaviour).

    input holds running_mode, frames, and timestamps_ms (live) or timestamps_ms or fps (video). It
    can also hold present with the row values, and the point values. The result holds keypoints, one
    output frame for each input frame, and each row value and point value of input. A row value
    (step 10) is the value of a present input row, the value of the last present input row for a held
    row, else the padding value. Step 11 gives the point values.
    """
    p = resolve(params)
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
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
            if rows.get(i) is None:
                rows[i] = {"points": [new_point(xy, t, p) for xy in row], "t_valid": t}
                out_frame.append([list(xy) for xy in row])
            else:
                out_frame.append([step_point(s, xy, t, dt, p) for s, xy in zip(rows[i]["points"], row)])  # noqa: B905
            if row_keys and not empty and input["present"][k][i]:
                last_present[i] = {key: input[key][k][i] for key in row_keys}
            # Step 10: the values of the last present input row, also for a held row. An output row with no point is padding.
            given = last_present.get(i, ROW_PADDING) if any(valid(xy) for xy in out_frame[-1]) else ROW_PADDING
            for key in row_keys:
                values[key][-1].append(given[key])
            for key in point_keys:
                values[key][-1].append([
                    point_value(key, POINT_MISSING[key] if empty else input[key][k][i][j], xy, s["t_detected"] == t)
                    for j, (s, xy) in enumerate(zip(rows[i]["points"], out_frame[-1]))  # noqa: B905
                ])
            if any(valid(xy) for xy in row):
                rows[i]["t_valid"] = t
            elif p["reset_after_ms"] is not None and t - rows[i]["t_valid"] >= p["reset_after_ms"]:
                rows[i] = None
        output.append(out_frame)
    return {"keypoints": output, **values}
