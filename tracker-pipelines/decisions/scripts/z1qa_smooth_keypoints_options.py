# script-purpose: record (it made the evidence of one decision entry; no step runs it)
"""Compute the vector cases of the options `derivative_from`, `speed_unit` and `filter_z` of `smooth_keypoints`.

The script is a second calculation of the cases that ADR-Z1QA adds to
`tracker-pipelines/vectors/node.smooth_keypoints.yaml`. It follows the Behaviour text of
`tracker-pipelines/nodes/smooth_keypoints.md`, steps 3 to 8 and 11. It does not import the
reference module `tracker-pipelines/reference/node_smooth_keypoints.py`, and it has no number of
the proposal. It handles one instance row, no speed limit and no reset: the new cases use none of
them.

It writes a vector file with the new cases and their `expect`. `tools/make_vectors.py land` then
computes each case again with the reference module and refuses the file when a value differs by
more than the tolerance of the vector file.

Run it from the repository root:

    uv run --group specs python tracker-pipelines/decisions/scripts/z1qa_smooth_keypoints_options.py <output file>
    uv run --group specs python tools/make_vectors.py land <output file> --replaces
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import yaml

NAN = math.nan
SPEED = {"method": "one_euro", "min_cutoff": 0.5, "beta": 0.1, "d_cutoff": 2}
KALMAN = {"method": "kalman", "process_noise_pos": 4, "process_noise_vel": 0.5, "measurement_noise": 2}
MOVE = [[[[0, 0]]], [[[10, 0]]], [[[20, 5]]], [[[30, 5]]]]
BOX_4 = [0, 0, 6, 2, 0]
REFUSED = {"running_mode": "video", "frames": [[[[0, 0]]]]}

CASES = [
    {
        "id": "derivative-from-input",
        "note": "the frames and the other params of one-euro-speed-coefficient. The line of d reads the input of the frame "
        "before in place of the estimate: 10 and then 20 for x. At 1000 ms the two are equal, so the output is that of "
        "one-euro-speed-coefficient",
        "params": {"filter": {**SPEED, "derivative_from": "input"}},
        "input": {"running_mode": "video", "fps": 1, "frames": MOVE},
    },
    {
        "id": "derivative-from-input-after-a-hold",
        "note": "the point is held at 2000 ms. At 3000 ms the line of d reads the input of the last detection, 10 at 1000 "
        "ms, with the dt of one frame",
        "params": {"filter": {**SPEED, "derivative_from": "input"}, "max_gap_ms": 1000},
        "input": {"running_mode": "video", "fps": 1, "frames": [[[[0, 0]]], [[[10, 0]]], [[[NAN, NAN]]], [[[40, 0]]]]},
    },
    {
        "id": "speed-unit-box-divides-the-speed-by-the-box-size",
        "note": "the frames and the other params of one-euro-speed-coefficient. The box size is (w + h) / 2: 4 at 1000 ms, "
        "20 at 2000 ms and 2 at 3000 ms. The speed is in box sizes per second, so a large box gives a small speed and more "
        "smoothing. The rotation of a box has no effect",
        "params": {"filter": {**SPEED, "speed_unit": "box"}},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": MOVE,
            "boxes": [[BOX_4], [BOX_4], [[0, 0, 10, 30, 0.5]], [[0, 0, 2, 2, 0]]],
        },
    },
    {
        "id": "speed-unit-box-row-with-no-box-size-gives-its-input",
        "note": "at 2000 ms the row of boxes is not present, at 3000 ms the input boxes is empty, and at 4000 ms the box "
        "size is 0, which is less than 1e-6. On these frames the output is the input, and est and d keep their values. At "
        "5000 ms the filter runs again with the estimate and the derivative of 1000 ms",
        "params": {"filter": {**SPEED, "speed_unit": "box"}},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": [*MOVE, [[[40, 5]]], [[[50, 5]]]],
            "boxes": [[BOX_4], [BOX_4], [None], None, [[0, 0, 0, 0, 0]], [BOX_4]],
        },
    },
    {
        "id": "speed-unit-box-with-derivative-from-input",
        "note": "the row of boxes is not present at 2000 ms, so the output is the input. That frame is a detection: at "
        "3000 ms the line of d reads its input (20, 5), and the line of est reads the estimate of 1000 ms",
        "params": {"filter": {**SPEED, "derivative_from": "input", "speed_unit": "box"}},
        "input": {"running_mode": "video", "fps": 1, "frames": MOVE, "boxes": [[BOX_4], [BOX_4], [None], [BOX_4]]},
    },
    {
        "id": "filter-z-smooths-z-as-a-third-axis",
        "note": "a 3d case with two points. z of point 0 has the filter of x and y. Point 1 is detected at 1000 ms with z "
        "NaN: its z is NaN and the z axis loses its estimate, so at 2000 ms its z is the input and at 3000 ms the filter "
        "runs again. x and y of point 1 do not change",
        "params": {"filter": dict(SPEED), "filter_z": True},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": [[[[0, 0], [100, 50]]], [[[10, 0], [100, 50]]], [[[20, 5], [100, 50]]], [[[30, 5], [100, 50]]]],
            "z": [[[1, 7]], [[3, NAN]], [[6, 8]], [[2, 9]]],
        },
    },
    {
        "id": "filter-z-holds-the-estimate-of-z",
        "note": "the point is held at 2000 ms: its z is the estimate of z, as x and y. At 3000 ms the hold ends and z is "
        "NaN. At 4000 ms the point starts again with the z of the input. Without filter_z, the held point has z NaN "
        "(point-values-of-a-refused-point-and-a-held-point)",
        "params": {"max_gap_ms": 1000, "filter_z": True},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": [[[[0, 0]]], [[[10, 0]]], [[[NAN, NAN]]], [[[NAN, NAN]]], [[[40, 0]]]],
            "z": [[[1]], [[3]], [[NAN]], [[NAN]], [[5]]],
        },
    },
    {
        "id": "filter-z-kalman-predicts-z-in-a-gap",
        "note": "the frames and the params of kalman-gap-predicts, with a z that grows by 1 for each frame. In the gap, z "
        "is the prediction of its own axis",
        "params": {"filter": dict(KALMAN), "max_gap_ms": 2000, "filter_z": True},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": [[[[0, 0]]], [[[10, 0]]], [[[20, 0]]], [[[NAN, NAN]]], [[[NAN, NAN]]], [[[NAN, NAN]]]],
            "z": [[[0]], [[1]], [[2]], [[NAN]], [[NAN]], [[NAN]]],
        },
    },
    {
        "id": "filter-z-with-the-speed-unit-box-and-derivative-from-input",
        "note": "z reads the box size of x and y, 4 and then 20, and the z of the input of the frame before",
        "params": {"filter": {**SPEED, "derivative_from": "input", "speed_unit": "box"}, "filter_z": True},
        "input": {
            "running_mode": "video",
            "fps": 1,
            "frames": MOVE[:3],
            "boxes": [[BOX_4], [BOX_4], [[0, 0, 10, 30, 0]]],
            "z": [[[1]], [[3]], [[6]]],
        },
    },
    {
        "id": "image-mode-passes-through-with-each-option",
        "note": "image mode keeps no state, so the output is the input, also for z",
        "params": {"filter": {**SPEED, "derivative_from": "input", "speed_unit": "box"}, "filter_z": True},
        "input": {
            "running_mode": "image",
            "frames": [[[[0, 0]]], [[[10, 0]]]],
            "boxes": [[BOX_4], [BOX_4]],
            "z": [[[1]], [[3]]],
        },
    },
    {
        "id": "refused-speed-unit-box-with-no-boxes-input",
        "checks": ["refused"],
        "params": {"filter": {"method": "one_euro", "speed_unit": "box"}},
        "input": dict(REFUSED),
        "expect": {"error": "V-node.smooth_keypoints-4"},
    },
    {
        "id": "refused-boxes-input-with-the-speed-unit-px",
        "checks": ["refused"],
        "params": {},
        "input": {**REFUSED, "boxes": [[BOX_4]]},
        "expect": {"error": "V-node.smooth_keypoints-4"},
    },
    {
        "id": "refused-boxes-input-with-the-method-kalman",
        "checks": ["refused"],
        "params": {"filter": {"method": "kalman"}},
        "input": {**REFUSED, "boxes": [[BOX_4]]},
        "expect": {"error": "V-node.smooth_keypoints-4"},
    },
    {
        "id": "refused-speed-unit-in-the-method-kalman",
        "note": "no rule: V-pipeline.graph-7 refuses speed_unit, a param of the method one_euro, in the method kalman",
        "checks": ["refused"],
        "params": {"filter": {"method": "kalman", "speed_unit": "box"}},
        "input": {**REFUSED, "boxes": [[BOX_4]]},
        "expect": {"error": "no-rule"},
    },
    {
        "id": "refused-filter-z-with-a-2d-input",
        "note": "the input has no z, so its geometry is 2d",
        "checks": ["refused"],
        "params": {"filter_z": True},
        "input": dict(REFUSED),
        "expect": {"error": "V-node.smooth_keypoints-6"},
    },
    {
        "id": "refused-filter-z-with-a-depth-unit-that-is-not-pixel",
        "note": "the input has two groups. The depth unit of the second group is mm",
        "checks": ["refused"],
        "params": {"filter_z": True},
        "input": {**REFUSED, "z": [[[1]]], "depth_units": ["pixel", "mm"]},
        "expect": {"error": "V-node.smooth_keypoints-6"},
    },
]


def alpha(cutoff: float, dt: float) -> float:
    return 1 / (1 + 1 / (2 * math.pi * cutoff * dt))


class OneEuroAxis:
    """One axis of step 7. `last_input` is the input of the last frame on which the axis had a measurement."""

    def __init__(self, value: float, group: dict) -> None:
        self.min_cutoff = group.get("min_cutoff", 1.0)
        self.beta = group.get("beta", 0.0)
        self.d_cutoff = group.get("d_cutoff", 1.0)
        self.from_input = group.get("derivative_from", "estimate") == "input"
        self.per_box = group.get("speed_unit", "px") == "box"
        self.est = value
        self.d = 0.0
        self.last_input = value

    def step(self, value: float, measured: bool, hold: bool, dt: float, size: float | None) -> float:
        before, self.last_input = self.last_input, value if measured else self.last_input
        if measured and not math.isnan(self.est):
            if self.per_box and (size is None or size < 1e-6):
                return value
            a_d = alpha(self.d_cutoff, dt)
            difference = value - (before if self.from_input else self.est)
            speed = difference / (size * dt) if self.per_box else difference / dt
            self.d = a_d * speed + (1 - a_d) * self.d
            a = alpha(self.min_cutoff + self.beta * abs(self.d), dt)
            self.est = a * value + (1 - a) * self.est
        elif measured:
            self.est = value
        elif not hold:
            self.est = NAN
        return self.est


class KalmanAxis:
    """One axis of step 8, with the 2 x 2 covariance as four numbers."""

    def __init__(self, value: float, group: dict) -> None:
        self.q_pos = group.get("process_noise_pos", 30.0)
        self.q_vel = group.get("process_noise_vel", 2700.0)
        self.r = group.get("measurement_noise", 10.0)
        self.est = value
        self.start()

    def start(self) -> None:
        self.v = 0.0
        self.p00, self.p01, self.p10, self.p11 = 10 * self.r, 0.0, 0.0, 9000.0

    def step(self, value: float, measured: bool, hold: bool, dt: float, size: float | None) -> float:  # noqa: ARG002
        if math.isnan(self.est):
            self.start()
            self.est = value if measured else NAN
            return self.est
        # cov⁻ = F · cov · Fᵀ + noise, with F = [[1, dt], [0, 1]].
        m00 = self.p00 + dt * (self.p10 + self.p01) + dt * dt * self.p11 + self.q_pos * dt
        m01 = self.p01 + dt * self.p11
        m10 = self.p10 + dt * self.p11
        m11 = self.p11 + self.q_vel * dt
        predicted = self.est + self.v * dt
        self.p00, self.p01, self.p10, self.p11 = m00, m01, m10, m11
        if measured:
            s = m00 + self.r
            g0, g1 = m00 / s, m10 / s
            self.est = predicted + g0 * (value - predicted)
            self.v += g1 * (value - predicted)
            self.p00, self.p01 = (1 - g0) * m00, (1 - g0) * m01
            self.p10, self.p11 = m10 - g1 * m00, m11 - g1 * m01
        elif hold:
            self.est = predicted
        else:
            self.est, self.v = NAN, 0.0
        return self.est


def tidy(value: float) -> float:
    return value if math.isnan(value) else round(value, 6) + 0.0


def expect(case: dict) -> dict:
    params, given = case["params"], case["input"]
    has_z = "z" in given
    if given["running_mode"] == "image":
        return {"keypoints": given["frames"], **({"z": given["z"]} if has_z else {})}
    group = params.get("filter", {"method": "one_euro"})
    axis_type = KalmanAxis if group["method"] == "kalman" else OneEuroAxis
    filter_z = params.get("filter_z", False) and has_z
    gap = params.get("max_gap_ms")
    points: list[dict] = []
    keypoints, depths = [], []
    for k, frame in enumerate(given["frames"]):
        t = k * 1000.0 / given["fps"]
        dt = 1.0 / given["fps"]
        box = given["boxes"][k][0] if given.get("boxes") and given["boxes"][k] is not None else None
        size = None if box is None else (box[2] + box[3]) / 2
        row, row_z = [], []
        for j, (x, y) in enumerate(frame[0]):
            z = given["z"][k][0][j] if has_z else NAN
            detected = not (math.isnan(x) or math.isnan(y))
            if k == 0:  # step 5: the output is the input
                start = [x, y, z] if detected else [NAN, NAN, NAN]
                points.append({"axes": [axis_type(value, group) for value in start], "t_detected": t if detected else None})
                row.append([x, y])
                row_z.append(z if detected else NAN)
                continue
            point = points[j]
            has_est = not math.isnan(point["axes"][0].est)
            if detected:
                point["t_detected"] = t
            hold = not detected and has_est and gap is not None and t - point["t_detected"] <= gap
            out_x = point["axes"][0].step(x, detected, hold, dt, size)
            out_y = point["axes"][1].step(y, detected, hold, dt, size)
            row.append([out_x, out_y])
            if filter_z:
                row_z.append(point["axes"][2].step(z, detected and not math.isnan(z), hold, dt, size))
            else:  # step 11 with `filter_z: false`: the z of a detected point is the z of the input
                row_z.append(z if detected else NAN)
        keypoints.append([[[tidy(value) for value in xy] for xy in row]])
        depths.append([[tidy(value) for value in row_z]])
    return {"keypoints": keypoints, **({"z": depths} if has_z else {})}


def main(target: str) -> None:
    cases = [case if "expect" in case else {**case, "expect": expect(case)} for case in CASES]
    data = {"section": "node.smooth_keypoints", "tolerance": 0.000000001, "unverified": "The cases are new.", "cases": cases}
    Path(target).write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[1])
