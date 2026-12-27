"""Section `post.object.selection.nms`: a reading of the section text, not an implementation.

`tools/make_vectors.py` computes the vectors of the section with it. It has the
calling convention of a reference module: `run(params, input) -> expect`, and a
refusal of the spec raises `ValueError`. The steps stop before the unprojection,
unless the case gives `resize`.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from vector_formulas import post_object_decode as decode

CHECKS = decode.SELECTION_CHECKS


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Behaviour. A case with `resize` also does shared steps 3 to 5."""
    pool = []
    for row, (box, score, model_class) in enumerate(decode.candidates(params, input)):
        if not decode.above(score, params["score_threshold"]):
            continue
        class_id = decode.resolve_class(model_class, params)
        if class_id is not None:
            pool.append(decode.Kept(row, box, score, class_id))
    pool.sort(key=lambda c: (-c.score, c.row))
    agnostic = params.get("class_agnostic", False)
    survivors: list[decode.Kept] = []
    points = input.get("keypoints")
    merged: dict[int, Any] = {} if points is None else {c.row: points[c.row] for c in pool}
    if params.get("method", "hard") == "weighted":
        # Weighted merge: the cluster of the first row gives one survivor with the means.
        while pool:
            first = pool[0]
            cluster = [first] + [
                c for c in pool[1:]
                if (agnostic or c.class_id == first.class_id) and decode.iou(first.box, c.box) > params["iou_threshold"]
            ]
            total = sum(c.score for c in cluster)
            # The mean reads the corners in order, as the IoU does.
            boxes = {c.row: [min(c.box[0], c.box[2]), min(c.box[1], c.box[3]), max(c.box[0], c.box[2]), max(c.box[1], c.box[3])] for c in cluster}
            survivors.append(replace(first, box=[sum(c.score * boxes[c.row][k] for c in cluster) / total for k in range(4)]))
            if points is not None:
                merged[first.row] = [
                    [sum(c.score * points[c.row][p][k] for c in cluster) / total for k in (0, 1)]
                    for p in range(len(points[first.row]))
                ]
            members = {c.row for c in cluster}
            pool = [c for c in pool if c.row not in members]
    for cand in pool:
        suppressed = any(
            (agnostic or kept.class_id == cand.class_id)
            and decode.iou(kept.box, cand.box) > params["iou_threshold"]
            for kept in survivors
        )
        if not suppressed:
            survivors.append(cand)
    if "post_nms_top_k" in params:
        survivors = survivors[: params["post_nms_top_k"]]
    survivors = decode.unproject_clamp_and_filter(survivors, params, input)
    threshold = decode.confidence_threshold(params)
    kept = [c for c in survivors if decode.above(c.score, threshold)]
    expect = decode.published(kept, params)
    if points is not None:
        expect["keypoints_xy"] = [merged[c.row] for c in kept]
    return expect
