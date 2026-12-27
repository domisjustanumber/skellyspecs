# 7HRC — Spec change: side-and-absent-instance-of-a-top-down-keypoint-model

**Status:** absorbed into [`onnx_model.md#fields`](../../nodes/onnx_model.md#fields), [`onnx_model.md#behaviour`](../../nodes/onnx_model.md#behaviour), [`onnx_model.md#validation-rules`](../../nodes/onnx_model.md#validation-rules), [`graph.md#behaviour`](../../graph.md#behaviour), [`file.md#behaviour`](../../file.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", whose table has the row "Mark a result as missing, and label it left or right" with the note "Changed: covers any left and right pair, such as feet, ears or eyes"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, and it replaced the user of the entry on 2026-12-26. The same answer accepted the two outputs of the sidecar spec ([ADR-RRP1](../../../model-sidecars/decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).

## Decision

- Sections: `node.onnx_model`, `pipeline.graph` and `pipeline.file`.
- Depends on: the crop score and the binary class of the sidecar spec
  ([ADR-RRP1](../../../model-sidecars/decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md),
  `proposed`). If the user refuses that entry, this change goes back.
- Change: what an `onnx_model` node does with the two new outputs of a top-down keypoint model.
  The rules are for each top-down keypoint model, with the decode `coordinate` or `simcc`.
  1. An instance that is not present by the crop score gives a padding row at its index:
     `present` false, each point missing, `side` -1. No row is dropped, and the order does not
     change. The model ran, so `node_ran` is true. This is no error and no warning.
  2. The `instance_score` of a row stays the score of the instance source. The crop score is not
     an instance score.
  3. New param `side_from_class: {left: <class name>, right: <class name>}`. A node with it sets
     the `side` of each present row from the class of the instance: 0 for the name of `left`, 1
     for the name of `right`, -1 for an instance with no class. A node with no such param gives
     -1 and does not read the class output.
  4. [Graph](../../graph.md#behaviour) item 8 gives the meaning of `side` one time: the side of
     the anatomy as the image shows it. A port is a sided port when a node that sets the side
     made its rows, or when its rows are copied from a sided port.
  5. `keypoint_decode` can also hold `min_crop_score` (`V-node.onnx_model-7`).
  6. New rule `V-node.onnx_model-8` for `side_from_class`.
  7. The resolved form of an export does not hold `side_from_class` when the config does not
     give it ([File](../../file.md#behaviour) item 8). The `pipeline_sha256` of each example
     does not change.
- Target spec version: `2.0.0`.

## Reason

- A row that is dropped or moved breaks the rule that row `i` of each port of one instance
  source is one instance. The padding row is the form of
  [ADR-2P5T](2P5T-a-box-with-no-valid-crop-gives-a-row-that-is-not-present.md).
- Without item 1, a tracking loop does not see a lost instance: for example, each point of a
  coordinate model with no score source has the score 1.0.
- The side needs an explicit param: the class names are labels of the author of the sidecar.
  A node with no param keeps its old outputs.
- The sided port was a property of the instance source. A hand model after a palm detector is
  not an instance source, and the palm port has no side. Thus the property follows the rows.
- The entry is in this log, as
  [ADR-S1BF](S1BF-keypoint-decode-changes-of-an-onnx-model-node.md): its Decision names only
  files of this spec.

## Evidence

- The reference model before the two params and the reference model of this entry give the
  same `pipeline_sha256` for each of the seven files of `tracker-pipelines/examples/`. The
  test `test_an_empty_keypoint_decode_is_absent_and_keeps_the_pipeline_hash` holds one such
  hash.
- No landed vector value changes. The section `node.onnx_model` has no vector file.

## Consequences

- skellytracker, to do: the padding row, the param, the two rules, and the sided port by rows.
- `V-node.associate-2` and `V-pipeline.outputs-4` accept the `keypoints` port of a hand model
  with `side_from_class`.
- The user of the two outputs is the hand landmark model of the hand landmarker of MediaPipe
  1.2.2, whose sidecar has a `crop_score` output and a `binary_class` output
  ([ADR-RRP1](../../../model-sidecars/decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).
  The pipeline file of that model is not written.
- Known difference: that graph gives no landmarks for a hand that is not present, so its list
  has no item for the hand
  ([`hand_landmarks_detector_graph.cc:350-352`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L350-L352)).
  This spec keeps the row.
- Known difference: that graph gives the handedness with its score. A pipeline output holds
  the `side` and no score of the class.
- The loop of that graph for more than one hand is the node `union_boxes`
  ([ADR-2JKJ](2JKJ-union-boxes-and-prev-with-more-than-one-row.md)).
- `keypoint_decode.min_crop_score` is a float in the resolved form: `0` and `0.0` give one
  `pipeline_sha256`. `object_decode` has no such step.
- [Node: MediaPipe Tasks](../../nodes/mediapipe_tasks.md#behaviour) keeps its sentences on the
  label of MediaPipe: they give a measurement of that label.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| An output port for a binary class that is not a side | None. A sidecar can have such a class, and the pipeline gives a class only as the `side` of a row. |

## Alternatives rejected

- The crop score as the `instance_score` of the row: a later node would get two meanings of
  one field. A row field for the crop score waits for a later decision.
- A side from the group name or from the model id: no rule can check it.
- A param `side_from_class: true` with fixed class names `left` and `right`: it cannot swap the
  sides for a mirrored image.

## Notes at acceptance

- Plan decision: the form `side_from_class: {left: <name>, right: <name>}`.
- Plan decision: the sided port by rows.
