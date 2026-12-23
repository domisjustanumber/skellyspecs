"""Reference implementation of the sidecar section post.object.selection.top_k.

Note:

- Section ID: post.object.selection.top_k (model-sidecars/post/object/selection-top-k.md, heading
  "Behaviour", steps 1 to 7).
- Source: the section text at skellyspecs 1e971bf9a5eb1920d55557f20016cc67285690be. No host code of
  an exporter is a source. Roboflow-Exporter runs the decode of skellytracker.
- Imported section modules: post.object.decode (post_object_decode: the score order and shared
  steps 1, 2, 4, 5 and 6) and post.unprojection (post_unprojection: the box_space conversion of
  shared step 2 and the unprojection of shared step 3). post_unprojection imports
  pre.resize.letterbox (pre_resize_letterbox) and pre.resize.affine_crop (pre_resize_affine_crop).
- Fixtures: none.

The functions work on one image. The batch axis B is a loop outside this module.

Precision: the activation and each score comparison are in float32 (skellytracker ADR-XXZ8 item 3).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

import post_object_decode
import post_unprojection

# The decode fields that a sidecar with selection: top_k must not have (V-post.object.selection.top_k-1).
EXCLUDED_FIELDS = ("nms", "max_detections", "scores_output", "score_field")


def activate(class_logits: Any, activation: str) -> np.ndarray:
    """Return the scores p = score_activation(class_logits) in float32 (step 1).

    sigmoid is 1 / (1 + exp(-x)) on the float32 value of each logit. A large negative logit gives
    the score 0.
    """
    logits = np.asarray(class_logits, dtype=np.float32)
    if activation == "none":
        return logits
    if activation == "sigmoid":
        with np.errstate(over="ignore"):
            return np.float32(1) / (np.float32(1) + np.exp(-logits))
    raise ValueError(f"unknown score_activation {activation!r}")


def select_top_k(scores: Any, top_k: int) -> tuple[np.ndarray, np.ndarray]:
    """Return the rows and the class indexes of the best (row, class) pairs (steps 2 to 4).

    scores are (Q, C). The flat index is row * C + class. The order is the descending score. A tie
    goes to the lower flat index. The result has min(top_k, Q * C) pairs.
    """
    if isinstance(top_k, bool) or not isinstance(top_k, int) or top_k < 1:
        raise ValueError(f"V-post.object.selection.top_k-1: top_k must be a positive integer, got {top_k!r}")
    p = np.asarray(scores)
    flat = post_object_decode.score_order(p.reshape(-1))[:top_k]
    return flat // p.shape[1], flat % p.shape[1]


def decode_image(
    boxes: Any,
    class_logits: Any,
    decode: Mapping[str, Any],
    classes: Any,
    input_size: Any = None,
    resize: Mapping[str, Any] | None = None,
    source: Mapping[str, Any] | None = None,
    confidence_threshold: float | None = None,
) -> dict[str, Any]:
    """Run the decode of selection: top_k for one image (steps 1 to 7).

    boxes are the (Q, 4) boxes of the primary output, in box_format and box_space. class_logits are
    (Q, C), with the class axis last. decode is the decode block. classes is object.classes.
    input_size is [height, width] of the model input. A box_space other than pixel needs it. resize
    is the input.resize block. None stops before shared steps 3 to 5: the boxes then stay in
    model-input pixels. source holds src_w and src_h. resize needs it. confidence_threshold is a
    caller value for the last filter. None uses min_score.

    The result has rows (the input rows in output order), scores, class_indices and boxes. One row
    can be in the result with several classes. No NMS runs.
    """
    for key in EXCLUDED_FIELDS:
        if key in decode:
            raise ValueError(f"V-post.object.selection.top_k-1: a sidecar with selection: top_k must not have {key}")
    scores = activate(class_logits, decode.get("score_activation", "none"))
    rows, indexes = select_top_k(scores, decode.get("top_k"))
    # Step 5. A dropped pair gives its place to no other pair.
    class_indices = post_object_decode.filter_classes(indexes, classes, decode)
    named = class_indices >= 0
    rows, class_indices = rows[named], class_indices[named]
    # Step 6: shared steps 2 to 5.
    out_boxes = post_object_decode.to_xyxy(np.asarray(boxes, np.float64).reshape(-1, 4)[rows], decode)
    scale = decode.get("box_space", "pixel")
    if scale != "pixel":
        if input_size is None:
            raise ValueError(f"box_space {scale!r} needs input_size, the model input size")
        out_boxes = np.asarray(
            [
                [*post_unprojection.to_model_pixels(scale, box[:2], input_size),
                 *post_unprojection.to_model_pixels(scale, box[2:], input_size)]
                for box in out_boxes.tolist()
            ],
            np.float64,
        ).reshape(-1, 4)
    if resize is not None:
        if source is None:
            raise ValueError("resize needs source: src_w and src_h of the source image")
        out_boxes = np.asarray(
            [
                [*post_unprojection.resize_inverse(resize, source, box[:2]),
                 *post_unprojection.resize_inverse(resize, source, box[2:])]
                for box in out_boxes.tolist()
            ],
            np.float64,
        ).reshape(-1, 4)
        out_boxes = post_object_decode.clamp(out_boxes, decode, source["src_w"], source["src_h"])
        keep = post_object_decode.size_mask(out_boxes, decode)
        rows, class_indices, out_boxes = rows[keep], class_indices[keep], out_boxes[keep]
    # Step 7: shared step 6.
    kept_scores = scores[rows, class_indices]
    keep = post_object_decode.confidence_mask(kept_scores, post_object_decode.confidence_threshold(decode, confidence_threshold))
    return {"rows": rows[keep], "scores": kept_scores[keep], "class_indices": class_indices[keep], "boxes": out_boxes[keep]}


def run(params: dict[str, Any], input: dict[str, Any]) -> dict[str, Any]:
    """Run one vector case of post.object.selection.top_k and return its expect mapping.

    params holds the decode fields and classes (object.classes). A case with resize also holds
    input_size and resize. input holds boxes and class_logits. A case with resize also holds src_w
    and src_h.
    """
    decode = {key: value for key, value in params.items() if key not in ("classes", "input_size", "resize")}
    resize = params.get("resize")
    source = None if resize is None else {"src_w": input["src_w"], "src_h": input["src_h"]}
    found = decode_image(input["boxes"], input["class_logits"], decode, params["classes"], params.get("input_size"), resize, source)
    return {
        "kept_rows": [int(row) for row in found["rows"]],
        "scores": [float(value) for value in found["scores"]],
        "class_indices": [int(value) for value in found["class_indices"]],
        "boxes_xyxy": [[float(value) for value in box] for box in found["boxes"]],
        "boxes_space": "model_input" if resize is None else "source",
    }
