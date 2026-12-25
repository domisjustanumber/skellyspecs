# VW9V — Spec change: depth-of-a-keypoint-in-pixels

**Status:** proposed, 2026-12-25 (skellyspecs session; facts of a Qualcomm-Exporter session).

## Decision

- Section: `post.keypoint.schema`, the new heading
  [Depth](../../post/keypoint/schema.md#depth). `post.unprojection` and
  `post.keypoint.decode.coordinate` link to it.
- Change: the rule for `z` of a keypoint.
  1. `z` is relative to a root of the same instance: a keypoint, or a position that is not a
     keypoint. The model sets the root, the sign and the scale. `z` is not a distance from the
     camera, and a host must not use it as an input of a triangulation.
  2. With `depth_unit: pixel`, `z` takes the scale factor of `x` of each step of the
     unprojection, with no pad, no translation and no rotation.
  3. Step 1, the conversion to model-input pixels: `pixel` 1, `normalized_01` the model input
     width, `normalized_11` half of that width.
  4. Step 2, the depth factor of the resize method: `letterbox` `src_w / n_w`, `stretch`
     `src_w / T_w`, `fit` `1 / s`, `none` 1, `affine_crop` `w / T_w` with `w` the crop width
     after the aspect step.
  5. The rule applies to a `keypoint_coordinates` output, an `instance_keypoints` tensor and a
     packed `z`. With `m` or `mm`, the host does not change `z`.
  6. The `depth_unit` row no longer names a vendor.
  7. No key and no `V-` rule changes. Vectors: nine numeric cases with the new function `depth`
     of `tools/vector_formulas/post_keypoint_schema.py`.
- Target spec version: `2.0.0`.
- Models: the hand landmark model of MediaPipe, weights of 2020, as Qualcomm-Exporter exports it.

## Reason

- The measured file gives `x`, `y` and `z` divided by the model input width 256. With item 3,
  `coordinate_space: normalized_01` and `depth_unit: pixel` describe that output with no change
  of the graph.
- The old text gave no rule for `z` in the unprojection: a host could not give `z` in source
  pixels.
- The depth factor of `affine_crop` is a width ratio. An entry of the matrix `M` is near 0 for
  an ROI with a rotation of 90 degrees, and `z` would be near 0.
- The spec gives no field for the root. The intake records it (row K16).

## Evidence

- The module divides `x`, `y` and `z` by 256
  ([`blazehand_landmark.py:113`](https://github.com/zmurez/MediaPipePyTorch/blob/65f2549ba35cd61dfd29f402f6c21882a32fabb1/blazehand_landmark.py#L113)).
- The newer calculator of MediaPipe scales `z` as `x`: `z` times the width of the crop rectangle
  ([`landmark_projection_calculator.cc:95-96`](https://github.com/google-ai-edge/mediapipe/blob/e41c6b6251f5a469f031e876ccd7d287568b0e2b/mediapipe/calculators/util/landmark_projection_calculator.cc#L95-L96)).
- The node `mediapipe_tasks` of the pipeline spec gives `z` times the image width for a
  `pixel` depth ([Node: MediaPipe Tasks](../../../tracker-pipelines/nodes/mediapipe_tasks.md#behaviour)).
  Item 2 gives the same unit.
- Known difference: the 2020 graph, which is the graph of the measured weights, does not scale
  `z`. It divides `x` and `y` by the input size and `z` by `normalize_z`, default 1.0, and its
  two projection steps copy `z`
  ([`tflite_tensors_to_landmarks_calculator.cc:217-221`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/tflite/tflite_tensors_to_landmarks_calculator.cc#L217-L221),
  [`landmark_projection_calculator.cc:128-130`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/landmark_projection_calculator.cc#L128-L130),
  [`landmark_letterbox_removal_calculator.cc:128-129`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/landmark_letterbox_removal_calculator.cc#L128-L129)).
  Its final `z` is the model value in model-input pixels. `z` of this rule is that value times
  the crop width / 256.
- Not measured: the sign of `z`, and whether `z` has the scale of `x`. Only the case
  `normalized_01` with `affine_crop` has a model. The other spaces and methods follow item 2.
- No landed vector value changes. No landed sidecar has `geometry: 3d`.

## Consequences

- skellytracker, to do: `z` of the `coordinate` decode with the two steps.
- A parity comparison of `z` against the 2020 graph must divide by the depth factor.

## Alternatives rejected

- An unscaled `z` as a second form: it needs a new value of `depth_unit` and a rule for each
  consumer. It is in
  [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added).
- A field for the root: no host reads it now.
- A matrix entry as the depth factor: see Reason.

## Before acceptance

- The user must accept or refuse the change.
- Plan decision: the scaled form, not the unscaled form of the 2020 graph.
- Plan decision: `normalized_11` and the methods with no measured model follow item 2.
