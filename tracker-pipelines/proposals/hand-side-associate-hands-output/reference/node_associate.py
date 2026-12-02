"""Reference implementation of the pipeline section node.associate (draft).

Note:

- Section ID: node.associate.
- Source: freemocap/skellytracker, commit d683dda49d0ff009b5b60352cba8f0dacaf4767d:
  skellytracker/core/tracker/hand_tracking_stage.py (HandTrack, HandTracks.update) and
  skellytracker/core/temporal_processing/track_association.py (associate).
- Imported section modules: none. Fixtures: none.

A case is one sequence of frames of one camera. A frame is null (an empty input) or a mapping with
`xy` (I rows of P points [x, y]), `score` (I rows of P scores), `present` (I flags) and `side` (I
values: 0 left, 1 right, -1 none). NaN is a missing point. `sided` tells if the input is a sided
port. The result holds `track_ids` and `side`: one item for each frame, null for an empty input,
else one value for each row.
"""

from __future__ import annotations

import itertools
import math
import statistics
from typing import Any

DEFAULTS = {
    "iou_weight": 0.5,
    "keypoint_weight": 0.5,
    "max_match_cost": 0.8,
    "max_age": 10,
    "keypoint_min_score": 0.3,
    "keypoint_distance_px": 200.0,
    "predict_max_gap_ms": 500.0,
    "side_vote_frames": 5,
}
RUNNING_MODES = ("image", "video", "live")
DEFAULT_FPS = 30.0


def valid(point: list[float]) -> bool:
    """A point is not missing when its x and its y are not NaN (pipeline.graph)."""
    return not (math.isnan(point[0]) or math.isnan(point[1]))


def box_of(row: list[list[float]]) -> list[float] | None:
    """The smallest upright box (x1, y1, x2, y2) around the points that are not missing (step 5)."""
    points = [point for point in row if valid(point)]
    if not points:
        return None
    xs, ys = [point[0] for point in points], [point[1] for point in points]
    return [min(xs), min(ys), max(xs), max(ys)]


def iou(a: list[float], b: list[float]) -> float:
    """The IoU of two boxes. 0 when the union has no area (step 6.2)."""
    width = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    height = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - width * height
    return 0.0 if union <= 0.0 else width * height / union


def timestamps(input: dict[str, Any]) -> list[float]:
    """The timestamp_ms of each frame (step 3; pipeline.running, the run parameter fps)."""
    frames = input["frames"]
    if "timestamps_ms" in input:
        stamps = [float(stamp) for stamp in input["timestamps_ms"]]
    elif input["running_mode"] == "video":
        stamps = [index * 1000.0 / input.get("fps", DEFAULT_FPS) for index in range(len(frames))]
    else:
        raise ValueError("live needs one timestamp_ms for each frame")
    if len(stamps) != len(frames):
        raise ValueError("a case needs one timestamp_ms for each frame")
    for last, stamp in zip(stamps, stamps[1:]):  # noqa: B905 (one item shorter)
        if not stamp > last:
            raise ValueError("V-node.associate-3: timestamp_ms must increase from frame to frame")
    return stamps


def predicted(track: dict[str, Any], t: float, p: dict[str, Any]) -> tuple[list[list[float]], list[float]]:
    """The predicted points and the predicted box of a track at the time t (step 6.1)."""
    dt = t - track["t"]
    if not 0 < dt <= p["predict_max_gap_ms"]:
        return track["xy"], track["box"]
    dx, dy = track["v"][0] * dt, track["v"][1] * dt
    box = track["box"]
    return [[x + dx, y + dy] for x, y in track["xy"]], [box[0] + dx, box[1] + dy, box[2] + dx, box[3] + dy]


def match_cost(track: dict[str, Any], points: list[list[float]], box: list[float], row: dict[str, Any], p: dict[str, Any]) -> float:
    """The match cost of one track, at its predicted place, and one candidate row (steps 6.2 to 6.4)."""
    box_cost = 1.0 - iou(box, row["box"])
    low = p["keypoint_min_score"]
    distances = [
        math.hypot(a[0] - b[0], a[1] - b[1])
        for a, b, score_a, score_b in zip(points, row["xy"], track["score"], row["score"], strict=True)
        if score_a >= low and score_b >= low and valid(a) and valid(b)
    ]
    if not distances:
        return box_cost
    point_cost = min(statistics.fmean(distances) / p["keypoint_distance_px"], 1.0)
    return (p["iou_weight"] * box_cost + p["keypoint_weight"] * point_cost) / (p["iou_weight"] + p["keypoint_weight"])


def matches(tracks: list[dict[str, Any]], rows: list[dict[str, Any]], t: float, p: dict[str, Any]) -> dict[int, int]:
    """Return candidate index -> track index of the matched pairs (step 6.5)."""
    if not tracks or not rows:
        return {}
    places = [predicted(track, t, p) for track in tracks]
    cost = [[match_cost(track, points, box, row, p) for row in rows] for track, (points, box) in zip(tracks, places, strict=True)]
    # The assignment with the minimum total cost, by a search of each assignment. It pairs each item
    # of the shorter list. A host uses the Hungarian method, which gives the same total. With equal
    # totals, `min` takes the first assignment of this search. That order is not a rule (step 13).
    if len(tracks) <= len(rows):
        options = [list(zip(range(len(tracks)), chosen, strict=True)) for chosen in itertools.permutations(range(len(rows)), len(tracks))]
    else:
        options = [list(zip(chosen, range(len(rows)), strict=True)) for chosen in itertools.permutations(range(len(tracks)), len(rows))]
    best = min(options, key=lambda pairs: math.fsum(cost[k][r] for k, r in pairs))
    return {r: k for k, r in best if cost[k][r] <= p["max_match_cost"]}


def velocity(track: dict[str, Any], row: dict[str, Any], t: float, p: dict[str, Any]) -> list[float]:
    """The velocity of a matched track, in pixels per millisecond (step 7)."""
    dt = t - track["t"]
    moves = [[b[0] - a[0], b[1] - a[1]] for a, b in zip(track["xy"], row["xy"], strict=True) if valid(a) and valid(b)]
    if not (0 < dt <= p["predict_max_gap_ms"]) or not moves:
        return [0.0, 0.0]
    return [statistics.median(move[0] for move in moves) / dt, statistics.median(move[1] for move in moves) / dt]


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Give each row a track id, and vote its side (node.associate, Behaviour)."""
    unknown = sorted(set(params) - set(DEFAULTS))
    if unknown:
        raise ValueError(f"unknown params {unknown}")
    p = {**DEFAULTS, **params}
    if not p["iou_weight"] + p["keypoint_weight"] > 0:
        raise ValueError("V-node.associate-1: iou_weight + keypoint_weight must be greater than 0")
    if not input["sided"] and p["side_vote_frames"] != 1:
        raise ValueError("V-node.associate-2: the input is not a sided port, so side_vote_frames must be 1")
    if input["running_mode"] not in RUNNING_MODES:
        raise ValueError(f"unknown running_mode {input['running_mode']!r}")
    frames = input["frames"]
    if input["running_mode"] == "image":  # step 1
        return {
            "track_ids": [None if frame is None else [-1] * len(frame["present"]) for frame in frames],
            "side": [None if frame is None else list(frame["side"]) for frame in frames],
        }
    tracks: list[dict[str, Any]] = []  # in the order of their ids
    next_id = 0
    out_ids: list[Any] = []
    out_side: list[Any] = []
    for frame, t in zip(frames, timestamps(input), strict=True):
        rows = []
        for i in range(0 if frame is None else len(frame["present"])):
            box = box_of(frame["xy"][i]) if frame["present"][i] else None
            if box is not None:  # a candidate row (step 5)
                rows.append({"index": i, "xy": frame["xy"][i], "score": frame["score"][i], "box": box, "side": frame["side"][i]})
        found = matches(tracks, rows, t, p)
        matched = set(found.values())
        for k, track in enumerate(tracks):  # step 6.6
            if k not in matched:
                track["misses"] += 1
        owners = {r: tracks[k] for r, k in found.items()}
        tracks = [track for track in tracks if track["misses"] <= p["max_age"]]
        for r in range(len(rows)):  # step 6.7
            if r not in owners:
                owners[r] = {"id": next_id, "sides": []}
                tracks.append(owners[r])
                next_id += 1
        ids = None if frame is None else [-1] * len(frame["present"])
        side = None if frame is None else list(frame["side"])
        for r, row in enumerate(rows):
            track = owners[r]
            track["v"] = velocity(track, row, t, p) if "t" in track else [0.0, 0.0]  # step 7
            track.update(xy=row["xy"], score=row["score"], box=row["box"], t=t, misses=0)
            if input["sided"] and row["side"] != -1:  # step 9
                track["sides"] = [*track["sides"], row["side"]][-p["side_vote_frames"] :]
            if input["sided"] and track["sides"]:
                # The most common side. `max` gives the first of the tied sides: the oldest in the list.
                side[row["index"]] = max(track["sides"], key=track["sides"].count)
            ids[row["index"]] = track["id"]
        out_ids.append(ids)
        out_side.append(side)
    return {"track_ids": out_ids, "side": out_side}
