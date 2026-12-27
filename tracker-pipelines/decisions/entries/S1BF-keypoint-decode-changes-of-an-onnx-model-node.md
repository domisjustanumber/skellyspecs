# S1BF — Spec change: keypoint-decode-changes-of-an-onnx-model-node

**Status:** absorbed into [`onnx_model.md#fields`](../../nodes/onnx_model.md#fields), [`onnx_model.md#behaviour`](../../nodes/onnx_model.md#behaviour), [`onnx_model.md#validation-rules`](../../nodes/onnx_model.md#validation-rules), [`file.md#behaviour`](../../file.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", which has the sentence "There are also two small rules: a pipeline can turn the "keep points inside the image" setting on or off, and it can't change how a model merges its boxes."; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25. The sidecar field of the entry is accepted ([ADR-T862](../../../model-sidecars/decisions/entries/T862-keypoint-clamp-to-the-source-image.md)). The open question of the Notes at acceptance is closed: the YOLO26 pose pipeline of skellytracker keeps `clamp_keypoints: false`. On 2026-12-27 the user ran that pipeline on a webcam, beside the pipeline that was there before, with a test guide. Step 7 of the guide was "Come close, so your legs are out of view". For the right side, the guide said "Keep your upper body correct. Missing legs should be grey or `outside`, not bunched along the bottom edge" and "the model file does that by default, but this pipeline already turns it off. Number 7 shows whether you like it that way." The user answered: "yolo26 tests are good. Only tested with 1 person". This is an answer to the test, and not to a separate question. A session then told the user that the pipeline keeps the points where they are, and the user did not object (PR: pending).

## Decision

- Section: `node.onnx_model`.
- Change: the new param `keypoint_decode` of the `onnx_model` node.
  1. `keypoint_decode` is a mapping. Its default is `{}`. It holds the fields of the sidecar
     block `keypoint.decode` that the pipeline file changes for one node.
  2. The allowed names are a closed list. The list has one name: `clamp_keypoints`. Its value is
     `true` or `false`. A number or a text is not a boolean.
  3. A field that `keypoint_decode` does not hold keeps the value of the sidecar, or the default
     of the sidecar spec when the sidecar does not have the field.
  4. New rule `V-node.onnx_model-7`: each name in `keypoint_decode` must be `clamp_keypoints`,
     and its value must be a boolean. When `keypoint_decode` is not empty, the `role` of the
     sidecar must include `keypoint_detector`. With the value of `keypoint_decode`, the sidecar
     must obey `V-post.keypoint.schema-13` of the sidecar spec: a pipeline cannot set `true` for
     a resize method that the sidecar spec refuses.
  5. No value changes during a run.
  6. The reference model checks the names and the type of each value. The host checks the role
     at load, because that check needs the sidecar.
  7. The section no longer says that there is no param for the fields of `keypoint.decode`. That
     sentence came from skellytracker ADR-88WQ item 7, with the condition "until a keypoint
     field can be tuned". `clamp_keypoints` is such a field.
  8. The resolved form of an export does not hold an empty `keypoint_decode`
     ([File](../../file.md#behaviour) item 8). The `pipeline_sha256` and the `upstream_sha256` of a
     pipeline with no field in `keypoint_decode` thus do not change.
- Target spec version: `2.0.0`.
- Source: the user decided on 2026-12-25 that a pipeline can change the clamp field of a sidecar.
- Depends on: the field `keypoint.decode.clamp_keypoints` of the sidecar spec
  ([ADR-T862](../../../model-sidecars/decisions/entries/T862-keypoint-clamp-to-the-source-image.md),
  `proposed`). This entry lands only with that entry.
- Supersedes: none.

## Reason

- A sidecar describes the upstream output of its model, so the YOLO26 pose sidecar has
  `clamp_keypoints: true`. A clamped keypoint is on the border of the image. For motion capture,
  the position that the model gives outside the image can be the better value. That choice is a
  choice of a pipeline, not of the model.
- `object_decode` takes each field that the sidecar spec allows in `object.decode`. The other
  fields of `keypoint.decode` are `method`, `coordinate_space` and `depth_unit`. They tell the
  host how to read the model outputs. A change of one of them gives wrong keypoints, not a tuned
  result. Thus `keypoint_decode` has a closed list.

## Consequences

- The hashes of a pipeline change only when its file gives a field in `keypoint_decode`. A tap
  that an earlier host recorded for each other pipeline still replays.
- No pipeline file changes. Each landed example stays valid.
- skellytracker, to do: the param, the rule, and the change of `clamp_keypoints` before the
  decode of the node.
- The section has no vector file. A test of `tools/tests/test_pipeline_schema.py` checks the
  names and the value type.
- A new name in the list is a spec change of this section.

## Evidence

The reference model of commit `3bf40f1` of this repository is the model before the param. For
each of the seven pipeline files of `tracker-pipelines/examples/`, it gives the same
`pipeline_sha256` as the reference model of this entry, for example
`7ed8af46774bdc831a3018ac244b2dd902d0f14d6ce8104189705c820520878e` for
`yolox-rtmw-wholebody.pipeline.yaml` with its `schema_version` of that commit. The test
`test_an_empty_keypoint_decode_is_absent_and_keeps_the_pipeline_hash` holds the hash that the
model before the param gave for its small config.

## Alternatives rejected

- `keypoint_decode: {}` in the resolved form, as `object_decode: {}`: the hashes of each pipeline
  with an `onnx_model` node then change, and each recorded tap of such a pipeline is lost.

- Each field of `keypoint.decode`, with a check at load, as `object_decode` does: see "Reason".
- A boolean param `clamp_keypoints` of the node: a second field that a pipeline can change then
  needs a second param. One mapping follows the form of `object_decode`.
- A run parameter: the value belongs to one model of the graph, not to the run.

## Notes at acceptance

- Open question of the user: whether the YOLO26 pose pipeline of skellytracker sets
  `clamp_keypoints` to `false`. This entry adds no pipeline file.
