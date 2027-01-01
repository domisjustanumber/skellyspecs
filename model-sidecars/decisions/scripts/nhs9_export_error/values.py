"""The values of "The comparison with the original" in parity.md (ADR-NHS9). numpy only, so each environment can import it.

A side is a dict for one image: boxes (N, 4) xyxy and scores (N,), classes (N,), and for a pose model points (N, P, 2) and
point_scores (N, P), all in source pixels. `scale` (x, y) changes source pixels to model-input pixels.
"""
import json
from pathlib import Path

import numpy as np

KINDS = ("box", "keypoint", "row_score", "keypoint_score")


def iou(a, b):
    """The IoU of each box of `a` (N, 4) with each box of `b` (M, 4)."""
    low, high = np.maximum(a[:, None, :2], b[None, :, :2]), np.minimum(a[:, None, 2:], b[None, :, 2:])
    shared = np.prod(np.clip(high - low, 0, None), axis=2)
    area = lambda c: np.prod(c[:, 2:] - c[:, :2], axis=1)  # noqa: E731
    union = area(a)[:, None] + area(b)[None] - shared
    return np.divide(shared, union, out=np.zeros_like(shared), where=union > 0)


def pairs(ref, got):
    """One to one, the same class, the largest IoU first, above 0."""
    table = iou(ref["boxes"], got["boxes"]) * (np.asarray(ref["classes"])[:, None] == np.asarray(got["classes"])[None])
    found = []
    while table.size and table.max() > 0:
        i, j = np.unravel_index(table.argmax(), table.shape)
        found.append((int(i), int(j), float(table[i, j])))
        table[i], table[:, j] = 0, 0
    return found


def compare(items):
    """`items` holds (key, ref, got, scale) for each image. Return the raw rows of each kind, and the clear-difference positions.

    A raw row is image, ref row, got row, point, value. -1 is "none". A value that only one side has is infinite.
    """
    raw = {kind: [] for kind in KINDS}
    clear = {"pairs": 0, "one_side_ref": 0, "one_side_got": 0, "moved_boxes": 0, "points": 0, "moved_points": 0, "one_side_points": 0}
    for image, (_, ref, got, scale) in enumerate(items):
        ref, got = ({k: np.asarray(v) if k == "classes" else np.asarray(v, np.float64) for k, v in side.items()} for side in (ref, got))
        pose, scale = "points" in ref, np.asarray(scale, np.float64)
        made = pairs(ref, got)
        for i, j, overlap in made:
            box = np.abs(ref["boxes"][i] - got["boxes"][j]) * np.tile(scale, 2)
            raw["box"].append((image, i, j, -1, box.max()))
            raw["row_score"].append((image, i, j, -1, abs(ref["scores"][i] - got["scores"][j])))
            clear["moved_boxes"] += bool(overlap < 0.9 and box.max() > 1)
            if not pose:
                continue
            here, there = (side["point_scores"][row] > 0 for side, row in ((ref, i), (got, j)))  # the missing rule of the spec
            here, there = here & np.isfinite(ref["points"][i]).all(1), there & np.isfinite(got["points"][j]).all(1)
            far = max(1.0, 0.01 * np.hypot(*((ref["boxes"][i, 2:] - ref["boxes"][i, :2]) * scale)))
            for p in np.flatnonzero(here | there):
                both = here[p] and there[p]
                move = (ref["points"][i, p] - got["points"][j, p]) * scale
                raw["keypoint"].append((image, i, j, p, np.abs(move).max() if both else np.inf))
                raw["keypoint_score"].append((image, i, j, p, abs(ref["point_scores"][i, p] - got["point_scores"][j, p]) if both else np.inf))
                clear["points"] += 1
                clear["one_side_points"] += not both
                clear["moved_points"] += bool(not both or np.hypot(*move) > far)
        clear["pairs"] += len(made)
        for name, side, used, column in (("ref", ref, {i for i, _, _ in made}, 1), ("got", got, {j for _, j, _ in made}, 2)):
            for row in sorted(set(range(len(side["scores"]))) - used):
                clear[f"one_side_{name}"] += 1
                line = [image, -1, -1, -1, np.inf]
                line[column] = row
                raw["box"].append(tuple(line))
                raw["row_score"].append(tuple(line))
                for p in range(side["points"].shape[1]) if pose else ():
                    raw["keypoint"].append((*line[:3], p, np.inf))
                    raw["keypoint_score"].append((*line[:3], p, np.inf))
    return {kind: np.array(rows, np.float64).reshape(-1, 5) for kind, rows in raw.items() if rows}, clear


def point(values, share):
    """`np.quantile` with its linear rule, but correct for infinite values."""
    values = np.sort(values)
    place = (len(values) - 1) * share
    low, high, part = values[int(np.floor(place))], values[int(np.ceil(place))], place % 1
    return float(low if part == 0 or low == high else low + (high - low) * part)


def report(items, out, name, **extra):
    """Write the raw rows and one JSON line with the statistics. `largest` is over the finite values."""
    raw, clear = compare(items)
    Path(out).mkdir(parents=True, exist_ok=True)
    result = {"name": name, "images": len(items), **extra}
    for kind, rows in raw.items():
        np.save(Path(out) / f"{name}.{kind}.npy", rows)
        value = rows[:, 4]
        assert not np.isnan(value).any()
        finite = value[np.isfinite(value)]
        result[kind] = {"median": point(value, 0.5), "p95": point(value, 0.95), "p95_finite": point(finite, 0.95), "largest": float(finite.max()),
                        "pairs": len(finite), "one_side": int(len(value) - len(finite)), "mean": float(finite.mean())}
    rows = clear["pairs"] + clear["one_side_ref"] + clear["one_side_got"]
    clear["share_rows"] = (clear["moved_boxes"] + clear["one_side_ref"] + clear["one_side_got"]) / rows
    clear["share_points"] = clear["moved_points"] / clear["points"] if clear["points"] else 0.0
    means = [result[kind]["mean"] for kind in ("row_score", "keypoint_score") if kind in result]
    clear["pass"] = max(means) <= 0.05 and clear["share_rows"] <= 0.1 and clear["share_points"] <= 0.1
    result["clear"] = clear
    (Path(out) / f"{name}.json").write_text(json.dumps(result), encoding="utf-8")
    print(json.dumps(result), flush=True)
    return result


if __name__ == "__main__":
    ref = {"boxes": [[0, 0, 10, 10], [50, 50, 60, 60], [90, 90, 99, 99]], "scores": [0.9, 0.8, 0.7], "classes": [0, 0, 1],
           "points": np.zeros((3, 2, 2)), "point_scores": np.array([[1, 1], [1, 0], [1, 1.0]])}
    got = {"boxes": [[50, 50, 60, 61], [0, 0, 10, 10.5], [90, 90, 99, 99]], "scores": [0.79, 0.9, 0.7], "classes": [0, 0, 0],
           "points": np.zeros((3, 2, 2)) + 0.25, "point_scores": np.array([[1, 0], [1, 0], [1, 1.0]])}
    raw, clear = compare([("a", ref, got, (2, 2))])
    assert sorted(raw["box"][:, 4]) == [1, 2, np.inf, np.inf] and (clear["one_side_ref"], clear["one_side_got"]) == (1, 1)
    # 4 points of 2 pairs: one is missing on the two sides, one on one side. 2 one-side rows give 2 points each.
    assert sorted(raw["keypoint"][:, 4]) == [0.5, 0.5] + [np.inf] * 5
    assert point(np.array([1, 2, np.inf]), 0.5) == 2 and point(np.array([1, 2, np.inf]), 0.75) == np.inf and point(np.array([1.0, 2]), 0.5) == 1.5
    print("ok")
