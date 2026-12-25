# S1BF — Spec change: keypoint-decode-changes-of-an-onnx-model-node

**Status:** proposed, 2026-12-25 (skellyspecs session; no issue).

## Decision

- Section: `node.onnx_model`.
- Change: the new param `keypoint_decode` of the `onnx_model` node.
  1. `keypoint_decode` is a mapping. Its default is `{}`. It holds the fields of the sidecar
     block `keypoint.decode` that the pipeline file changes for one node.
  2. The allowed names are a closed list. The list has one name: `clamp_keypoints`. Its value is
     a boolean.
  3. A field that `keypoint_decode` does not hold keeps the value of the sidecar, or the default
     of the sidecar spec when the sidecar does not have the field.
  4. New rule `V-node.onnx_model-7`: each name in `keypoint_decode` must be `clamp_keypoints`,
     and its value must be a boolean. When `keypoint_decode` is not empty, the `role` of the
     sidecar must include `keypoint_detector`.
  5. No value changes during a run.
  6. The reference model checks the names and the type of each value. The host checks the role
     at load, because that check needs the sidecar.
  7. The section no longer says that there is no param for the fields of `keypoint.decode`. That
     sentence came from skellytracker ADR-88WQ item 7, with the condition "until a keypoint
     field can be tuned". `clamp_keypoints` is such a field.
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

- `pipeline_sha256` and `upstream_sha256` change for each pipeline with an `onnx_model` node. The
  hash holds each param with its default
  ([Timing](../../timing.md#behaviour) item 5), and each such node gets `keypoint_decode: {}`. A
  tap that an earlier host recorded for such a pipeline does not replay (`V-pipeline.taps-3`).
- No pipeline file changes. Each landed example stays valid.
- skellytracker, to do: the param, the rule, and the change of `clamp_keypoints` before the
  decode of the node.
- The section has no vector file. A test of `tools/tests/test_pipeline_schema.py` checks the
  names and the value type.
- A new name in the list is a spec change of this section.

## Alternatives rejected

- Each field of `keypoint.decode`, with a check at load, as `object_decode` does: see "Reason".
- A boolean param `clamp_keypoints` of the node: a second field that a pipeline can change then
  needs a second param. One mapping follows the form of `object_decode`.
- A run parameter: the value belongs to one model of the graph, not to the run.

## Before acceptance

- The user must accept or refuse the text. The user decided the override on 2026-12-25.
- Open question of the user: whether the YOLO26 pose pipeline of skellytracker sets
  `clamp_keypoints` to `false`. This entry adds no pipeline file.
- Plan decision: the resolved form holds `keypoint_decode: {}`, as it holds `object_decode: {}`.
  The alternative is a param that is absent when it is empty: the hashes then do not change.
