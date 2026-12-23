# 2P5T — A box with no valid crop gives a keypoint row that is not present

**Status:** absorbed into [`onnx_model.md#behaviour`](../../nodes/onnx_model.md#behaviour), [`boxes_from_points.md#implementer-guidance`](../../nodes/boxes_from_points.md#implementer-guidance), [`graph.md#behaviour`](../../graph.md#behaviour), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user: the owner approved the change of the review of 2026-12-23).

## Decision

1. A top-down `onnx_model` node does not run its model for a present row of `boxes` with no valid crop.
   The row of `keypoints` is a padding row. The run continues, with no error and no warning.
2. A box has no valid crop when the section `pre.resize.affine_crop` refuses its ROI: a value is not
   finite, or the width or the height is not greater than 0 after the aspect step.
3. `boxes_from_points` still gives a box with a width or a height of 0.

Item 2 is a choice of the session that landed the change: the review says "width or height not
above 0, or not finite", and the test is the one that the sidecar spec already has.

## Reason

- `boxes_from_points` gives a box of width 0 for one point. The sidecar spec tells the host to refuse
  the ROI. No text told what the pipeline does then, so an implementation could stop the run at
  a frame where only one point is visible.
- The aspect step can make a crop with an area from a box with a width of 0 and a height greater than
  0. A test of the box before that step would drop a crop that the model can use.

## Consequences

- An implementation must test each box before the crop, and must not stop the run.
- No vector covers this rule, because no reference module runs an `onnx_model` node. The vectors of
  `pre.resize.affine_crop` cover the refusal.

## Alternatives rejected

- **`boxes_from_points` gives no row for such a box.** `min_size_px` can give the box a size, and
  another node can use its centre. A detector can also give a box of width 0.
- **A warning.** The condition can occur on many frames, and it is the same as a row with no person.
