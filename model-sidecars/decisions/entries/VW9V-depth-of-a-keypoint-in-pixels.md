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
  2. New value `depth_unit: input_pixel`, a pixel of the model input. The host changes `z`
     only in the conversion to model-input pixels, with the scale factor of `x` and no shift:
     `pixel` 1, `normalized_01` the model input width, `normalized_11` half of that width.
  3. The inverse of the resize method does not change `z`. With `input_pixel`, a decoded `z`
     is in model-input pixels, and `x` and `y` are in source-image pixels.
  4. `depth_unit: pixel` is a pixel of the source image: `z` is in the scale of `x` of the
     decoded keypoint. With `pixel`, `m` or `mm`, the model gives `z` in that unit, and the
     host does not change `z`. The rules apply to a `keypoint_coordinates` output, an
     `instance_keypoints` tensor and a packed `z`.
  5. The `depth_unit` row no longer names a vendor.
  6. `V-post.keypoint.schema-9` permits `m`, `mm`, `pixel` and `input_pixel`. Vectors: five
     numeric cases with the new function `depth` of
     `tools/vector_formulas/post_keypoint_schema.py`.
  7. A derived point has `x` and `y` only, also for a model with `keypoint.geometry: 3d`: the
     three forms give no rule for `z`. The one host reads the text so.
- Target spec version: `2.0.0`.
- Models: the hand landmark model of MediaPipe, weights of 2020, as Qualcomm-Exporter exports it.

## Reason

- The measured file gives `x`, `y` and `z` divided by the model input width 256. With item 2,
  `coordinate_space: normalized_01` and `depth_unit: input_pixel` describe that output with no
  change of the graph.
- Item 3 is the graph of the measured weights: its two projection steps copy `z`. The user
  decided on 2026-12-25 that this model follows the 2020 graph exactly. A newer graph has other
  weights and other steps, and it is a separate export.
- The old text gave no rule for `z` in the unprojection.
- Item 4: one label must not have two scales. `pixel` keeps the meaning of the old text, a
  depth with the scale of the image, which an output of the node `mediapipe_tasks` has.
- The spec gives no field for the root. The intake records it (row K16).

## Evidence

- The module divides `x`, `y` and `z` by 256
  ([`blazehand_landmark.py:113`](https://github.com/zmurez/MediaPipePyTorch/blob/65f2549ba35cd61dfd29f402f6c21882a32fabb1/blazehand_landmark.py#L113)).
- The 2020 graph divides `x` and `y` by the input size and `z` by `normalize_z`, default 1.0,
  and its two projection steps copy `z`
  ([`tflite_tensors_to_landmarks_calculator.cc:217-221`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/tflite/tflite_tensors_to_landmarks_calculator.cc#L217-L221),
  [`landmark_projection_calculator.cc:128-130`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/landmark_projection_calculator.cc#L128-L130),
  [`landmark_letterbox_removal_calculator.cc:128-129`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/landmark_letterbox_removal_calculator.cc#L128-L129)).
  Its final `z` is the model value in model-input pixels, as item 3 gives it.
- Known difference: the newer calculator of MediaPipe scales `z` as `x`, with the width of the
  crop rectangle
  ([`landmark_projection_calculator.cc:95-96`](https://github.com/google-ai-edge/mediapipe/blob/e41c6b6251f5a469f031e876ccd7d287568b0e2b/mediapipe/calculators/util/landmark_projection_calculator.cc#L95-L96)).
  The node `mediapipe_tasks` of the pipeline spec gives `z` times the image width
  ([Node: MediaPipe Tasks](../../../tracker-pipelines/nodes/mediapipe_tasks.md#behaviour)).
  Thus that node gives `pixel`, and the measured model gives `input_pixel`.
- Not measured: the sign of `z`, and whether `z` has the scale of `x`. Only the case
  `normalized_01` with `affine_crop` has a model. The other spaces follow item 2. No measured
  model gives `pixel`.
- No landed vector value changes. No landed sidecar has `geometry: 3d`.

## Consequences

- skellytracker, to do: `z` of the `coordinate` decode, with the conversion of item 2 only.
- A consumer that needs `z` in the scale of the source image multiplies an `input_pixel`
  value by the crop width divided by the model input width. The spec has no rule for it, and
  an output holds no crop width.

## Alternatives rejected

- `z` with the scale factor of `x` of the inverse of the resize method: it is not the graph of
  the measured weights. It is in
  [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added).
- A field for the root: no host reads it now.

## Before acceptance

- The user must accept or refuse the change.
- The user decided on 2026-12-25: the form of the 2020 graph, not the scaled form.
- Plan decision: `normalized_11` follows item 2 with no measured model.
- Plan decision: the name `input_pixel`. `pixel` stays a value of a sidecar with no measured
  model and no conversion of the host.
