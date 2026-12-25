# RRP1 — Spec change: crop-score-and-binary-class-of-a-top-down-keypoint-model

**Status:** proposed, 2026-12-25 (skellyspecs session; facts of a Qualcomm-Exporter session).

## Decision

- Sections: `common.outputs` and `post.keypoint.schema`, the new heading
  [Crop score and binary class](../../post/keypoint/schema.md#crop-score-and-binary-class).
- Change: two output semantics for a top-down model with the `coordinate` decode.
  1. `semantic: crop_score`: one float value for each crop, shape `(B)` or `(B, 1)`, in `[0, 1]`.
     The graph applies the activation. The host applies none.
  2. `keypoint.decode.min_crop_score`: required with the output, invalid without it, no default.
     An instance is present only when its crop score is `>` the threshold, in float32. Equal,
     smaller and NaN are not present.
  3. Each keypoint of an instance that is not present is missing: coordinates NaN, score `0`.
     A keypoint of a present instance keeps the score `1.0` of
     [ADR-3H63](3H63-score-of-a-keypoint-with-no-score-source.md).
  4. `semantic: binary_class`: one float value in `[0, 1]` for each crop, activated in the graph.
     `keypoint.binary_class: {high: <name>, low: <name>}` gives the two class names. `> 0.5`
     gives `high`. `0.5` or less gives `low`. NaN gives no class, and an instance that is not
     present has no class.
  5. A left and a right class are the side of the anatomy as the model input shows it. The
     author measures which name is `high`.
  6. New rules `V-post.keypoint.schema-14`, `-15` and `-16`. `V-common.outputs-3` lists the two
     semantics as keypoint semantics.
  7. Vectors: twelve validator cases and nine numeric cases, with the new function
     `crop_instance` of `tools/vector_formulas/post_keypoint_schema.py`. No reference module and
     no default of `reference/sidecar_normalize.py` changes: the two fields have no default.
- Target spec version: `2.0.0`.
- Models: the hand landmark model of MediaPipe, weights of 2020, as Qualcomm-Exporter exports it.
  It is not in the [scope list](../../changelog.md#scope-of-this-revision).

## Reason

- The names. The pipeline spec has an `instance_score` on each row: the score of the instance
  source, for example of the detector box
  ([Graph](../../../tracker-pipelines/graph.md#behaviour) item 8). The score of this output is
  a different value of the same row. Thus the semantic is not `instance_score`. It is not
  `presence`: a later model has a presence of each point. `crop_score` says what the model
  scores: its crop.
- The threshold is under `keypoint.decode`, because it makes keypoints missing. It has no
  default: a default would be the number of one vendor.
- `keypoint.binary_class` has no `output` key: the semantic finds the output, as for each other
  output, and `V-post.keypoint.schema-14` allows one such output.
- The polarity is explicit. One source labels a high value `Left` for a mirrored input, and
  another reads it as a right hand (Evidence). A rule from the position of a label is wrong for
  one of them.
- The sections are `stable`, so the text has no `draft` status: the change adds no section.

## Evidence

- The module gives the two values after a sigmoid
  ([`blazehand_landmark.py:111-113`](https://github.com/zmurez/MediaPipePyTorch/blob/65f2549ba35cd61dfd29f402f6c21882a32fabb1/blazehand_landmark.py#L111-L113)).
- Threshold `0.1`, strict, no activation after the tensor
  ([`hand_landmark_cpu.pbtxt:121-130`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/hand_landmark_cpu.pbtxt#L121-L130),
  [`thresholding_calculator.cc:118-119`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/thresholding_calculator.cc#L118-L119)).
  That comparison is in float64. It differs from item 2 only for a score that is equal to the
  float32 value of the threshold.
- The first label gets the raw value, and the labels are `Left`, `Right`
  ([`tflite_tensors_to_classification_calculator.cc:143-153`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/tflite/tflite_tensors_to_classification_calculator.cc#L143-L153),
  [`handedness.txt`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/models/handedness.txt)).
- The guidance of the section gives the sources for the application of Qualcomm AI Hub Models.
- No landed vector value and no landed sidecar changes.

## Consequences

- skellytracker, to do: the two semantics, the three rules, the check of each crop and the
  class of each instance.
- The exporter writes `min_crop_score: 0.1` and the two class names. Secondary, its entry 1Z5W
  with the script `decisions/scripts/1z5w_handedness.py` (Qualcomm-Exporter, branch `v2`,
  local): in images that are not mirrored, a value above 0.5 is the right hand of the person
  for 91 of 97 right hands, and 5 of 59 left hands have such a value.
- The other steps of the 2020 graph that the sidecar steps do not have are in the
  [open work](../open-work.md#choices-to-revisit), with their measured effect.

## Alternatives rejected

- The name `instance_score`: see Reason.
- A default threshold `0.1` or `0.5`: the number of one vendor.
- A list of class names with a positional rule: see Reason.
- Dropped rows for an instance that is not present: the row layout is a decision of the
  pipeline spec.
- [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added)
  lists the forms that this change does not add.

## Before acceptance

- The user must accept or refuse the change.
- Plan decision: the names `crop_score`, `min_crop_score` and `binary_class`.
- Plan decision: the range `[0, 1)` of the threshold.
- Plan decision: the float32 comparison, as each other score comparison of the spec.
