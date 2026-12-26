"""Reference implementation of the pipeline section node.gate.

Note:

- Section ID: node.gate.
- Source: the section text tracker-pipelines/nodes/gate.md.
- Imported section modules: none. Fixtures: none.
"""

from __future__ import annotations

import math
from typing import Any

import pipeline_config

INSTANCE_TYPES = ("boxes", "keypoints")
FLAG_MODES = ("is_true", "is_false")


def score(condition_type: str, row: dict[str, Any], columns: list[int] | None = None) -> float:
    """Return the score of one present row of condition (node.gate, Fields).

    A boxes row holds instance_score: the score of the row. A keypoints row holds xy and score: the score of the row is the
    mean score of the points whose x and y are not NaN, or 0 when each point is NaN. columns holds the
    columns of the param points; None counts each point.
    """
    if condition_type == "boxes":
        return row["instance_score"]
    used = range(len(row["xy"])) if columns is None else columns
    seen = [row["score"][j] for j in used if not (math.isnan(row["xy"][j][0]) or math.isnan(row["xy"][j][1]))]
    return sum(seen) / len(seen) if seen else 0.0


def point_columns(params: dict[str, Any], condition_type: str, point_names: list[str] | None, rule: str) -> list[int] | None:
    """Return the columns of the param points, or None with no points. Raise with rule when points is not allowed.

    A name that points gives two times counts one time.
    """
    points = params.get("points")
    if points is None:
        return None
    if params["mode"] != "score_above":
        raise ValueError(f"{rule}: points is only for the mode score_above")
    if condition_type != "keypoints":
        raise ValueError(f"{rule}: points needs a keypoints port, not {condition_type}")
    unknown = sorted(set(points) - set(point_names or []))
    if unknown:
        raise ValueError(f"{rule}: the port has no point {', '.join(unknown)}")
    return [j for j, name in enumerate(point_names or []) if name in points]


def passes(params: dict[str, Any], condition_type: str, rows: list[Any], columns: list[int] | None = None) -> bool:
    """The test of a list of present rows of condition (node.gate, step 2)."""
    if params["mode"] == "is_empty":
        return not rows
    if params["mode"] == "is_present":
        return bool(rows)
    return any(score(condition_type, row, columns) > params["threshold"] for row in rows)


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Pass value or give an empty output, from a test on condition (node.gate).

    params holds mode and, for score_above, threshold and an optional points. input holds value_type
    and condition_type (the port types, known at load), point_names with points (the point names of
    condition, known at load), and value and condition. A value of an instance port is None
    (empty) or one row or None (an empty row) for each instance. A flag is True or False. The result
    holds value in the same form.
    """
    mode, threshold = params["mode"], params.get("threshold")
    if (mode == "score_above") != (threshold is not None):
        raise ValueError("V-node.gate-1: the mode score_above needs a threshold, and the other modes have none")
    condition_type = input["condition_type"]  # value_type is boxes or keypoints, so it does not change the result
    if mode in FLAG_MODES and condition_type != "flag":
        raise ValueError(f"V-node.gate-4: {mode} needs a flag condition, not {condition_type}")
    if mode not in FLAG_MODES and condition_type not in INSTANCE_TYPES:
        raise ValueError(f"V-node.gate-2: {mode} needs a boxes or keypoints condition, not {condition_type}")
    columns = point_columns(params, condition_type, input.get("point_names"), "V-node.gate-5")
    value, condition = input["value"], input["condition"]
    by_row = condition_type in INSTANCE_TYPES
    if by_row and condition is not None and value is not None and len(condition) != len(value):
        raise ValueError(f"V-node.gate-3: value has {len(value)} rows and condition has {len(condition)}")
    if value is None:
        return {"value": None}
    if condition_type == "flag":
        return {"value": value if condition is (mode == "is_true") else None}
    conditions = condition or [None] * len(value)
    return {
        "value": [
            row if row is not None and passes(params, condition_type, [] if test is None else [test], columns) else None
            for row, test in zip(value, conditions)  # noqa: B905 (V-node.gate-3)
        ]
    }


def load(params: dict[str, Any], input: dict[str, Any]) -> dict[str, bool]:
    """Run a load case of the vector file on the reference model (`pipeline_config.load`)."""
    return pipeline_config.load(params, input)
