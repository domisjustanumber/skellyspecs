# RRP1 — Spec change: crop-score-and-binary-class-of-a-top-down-keypoint-model

**Status:** absorbed into [`schema.md#crop-score-and-binary-class`](../../post/keypoint/schema.md#crop-score-and-binary-class), [`schema.md#fields`](../../post/keypoint/schema.md#fields), [`schema.md#outputs-keypoint`](../../post/keypoint/schema.md#outputs-keypoint), [`schema.md#keypointdecode`](../../post/keypoint/schema.md#keypointdecode), [`schema.md#validation-rules`](../../post/keypoint/schema.md#validation-rules), [`outputs.md#validation-rules`](../../common/outputs.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Say how sure the model is that the crop really contains its target, and which of two classes it is" with the note "Changed: now works for RTMPose-style models too"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25. On 2026-12-26 a session replaced the model of the entry, and it then allowed the two outputs for each top-down model, also with the `simcc` decode, after the requirement of the user: "R3&4 need to be generic so they can be used by future models that do similar things, not hand specific".

## Decision

- Sections: `common.outputs` and `post.keypoint.schema`, the new heading
  [Crop score and binary class](../../post/keypoint/schema.md#crop-score-and-binary-class).
- Change: two output semantics for a model with `keypoint.estimator_type: top_down`, with
  each decode method.
  1. `semantic: crop_score`: one float value for each crop, shape `(B)` or `(B, 1)`, in `[0, 1]`.
     The graph applies the activation. The host applies none.
  2. `keypoint.decode.min_crop_score`: required with the output, invalid without it, no default.
     An instance is present only when its crop score is `>` the threshold, in float32. Equal,
     smaller and NaN are not present.
  3. Each keypoint of an instance that is not present is missing: coordinates NaN, score `0`.
     A keypoint of a present instance keeps the score of its decode: the `simcc` score, or
     the `1.0` of [ADR-3H63](3H63-score-of-a-keypoint-with-no-score-source.md).
  4. `semantic: binary_class`: one float value in `[0, 1]` for each crop, activated in the graph.
     `keypoint.binary_class: {high: <name>, low: <name>}` gives the two class names. `> 0.5`
     gives `high`. `0.5` or less gives `low`. NaN gives no class, and an instance that is not
     present has no class.
  5. A left and a right class are the side of the anatomy as the model input shows it. The
     author measures which name is `high`.
  6. New rules `V-post.keypoint.schema-14`, `-15` and `-16`. `V-common.outputs-3` lists the two
     semantics as keypoint semantics.
  7. Vectors: thirteen validator cases and fourteen numeric cases, with the new function
     `crop_instance` of `tools/vector_formulas/post_keypoint_schema.py`. No reference module and
     no default of `reference/sidecar_normalize.py` changes: the two fields have no default.
- Target spec version: `2.0.0`.
- Models: the hand landmark model of the hand landmarker of MediaPipe 1.2.2, as
  MediaPipe-Exporter exports it. It is in the
  [scope list](../../changelog.md#scope-of-this-revision).

## Reason

- The names. The pipeline spec has an `instance_score` on each row: the score of the instance
  source, for example of the detector box
  ([Graph](../../../tracker-pipelines/graph.md#behaviour) item 8). The score of this output is
  a different value of the same row. Thus the semantic is not `instance_score`. It is not
  `presence`: a later model has a presence of each point. `crop_score` says what the model
  scores: its crop.
- The threshold is under `keypoint.decode`, because it makes keypoints missing. It has no
  default: see Alternatives rejected.
- `keypoint.binary_class` has no `output` key: the semantic finds the one output.
- Each top-down model has a crop, and a bottom-up model has none.
- The polarity is explicit. The upstream gives the raw value to its label `Right` by a line of
  its graph, not by a property of the tensor (Evidence). Only a measurement on labelled images
  shows the side of a high value, so no rule takes it from the position of a name.

## Evidence

All upstream lines are of google-ai-edge/mediapipe at the commit of version 1.2.2.

- The threshold of the hand flag is strict, with no activation after the tensor, and its
  default is 0.5
  ([`hand_landmarks_detector_graph.cc:306-319`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L306-L319),
  [`thresholding_calculator.cc:123-124`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/thresholding_calculator.cc#L123-L124),
  [`hand_landmarks_detector_graph_options.proto:37`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/proto/hand_landmarks_detector_graph_options.proto#L37)).
  That comparison is in float64. It differs from item 2 only for a score that is equal to the
  float32 value of the threshold.
- The label `Right` gets the raw value of the handedness, and the label `Left` gets `1` minus
  that value
  ([`hand_landmarks_detector_graph.cc:129-141`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L129-L141),
  [`tensors_to_classification_calculator.cc:188-194`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/tensor/tensors_to_classification_calculator.cc#L188-L194)).
- A hand that is not present has no landmarks in the list of that graph
  ([`hand_landmarks_detector_graph.cc:350-352`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L350-L352)).
- Secondary: the hand sidecar of MediaPipe-Exporter at the commit
  `66765a137dc6245b7b53851cb75d040b78f30086` of its branch `v2`, which is local. It has a
  `crop_score` output with `min_crop_score: 0.5` and a `binary_class` output with
  `high: right` and `low: left`. Its entry P9D7 gives the labelled hands of COCO-WholeBody val
  with a box of 60 px or more: 138 of 143 right hands with a class have `high`, and 124 of 139
  left hands have `low`. This session did not run the scripts.
- No landed vector value and no landed sidecar changes.

## Consequences

- skellytracker implements the change (its commit `1e84be2c`, local).
- The exporter writes `min_crop_score` and the class names from a measurement.

## Alternatives rejected

- A default threshold `0.1` or `0.5`: the number of one vendor.
- A list of class names with a positional rule: see Reason.
- Dropped rows for an instance that is not present: the pipeline spec decides the rows.
- [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added)
  lists the forms that this change does not add.

## Notes at acceptance

- No measured model has the two outputs with the `simcc` decode.
