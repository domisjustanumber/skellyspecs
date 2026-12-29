---
id: post.keypoint.decode.coordinate
title: Coordinate decode
kind: postprocessor
selectors:
  - keypoint.decode.method=coordinate
  - outputs[].semantic=keypoint_coordinates
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  decode: skellytracker/core/detectors/generic/keypoint_detector.py::GenericKeypointDetector._decode_coordinates  # partial: the single-person form. The packed form is in `post.keypoint.bottom_up`. No `instance_keypoints` tensor.
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/pipelines/test_onnx_model_node.py
vectors: vectors/post.keypoint.decode.coordinate.yaml
status: {spec: stable, validate: implemented, decode: partial}
---

# Coordinate decode

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint.decode.coordinate_space` | enum | no | For `coordinate` only. It must not be present when an output has [`packed_keypoints`](bottom-up.md#packed_keypoints-bottom-up-packed-rows): the packed keypoints use `object.decode.box_space` (skellytracker ADR-90CE). The value is the space of the decoded coordinates: `pixel` (raw pixels in the input image; default), `normalized_01` ([0, 1] fraction of the input) or `normalized_11` ([-1, 1] centered on the input). |

`keypoint.decode.coordinate_space` is a field of [`keypoint.decode`](schema.md#keypointdecode). That section defines the other `keypoint.decode` fields.

`components` of a `keypoint_coordinates` output is a field of [`outputs` (keypoint)](schema.md#outputs-keypoint).

## Behaviour

- `coordinate` — the coordinates are already decoded (no argmax). They are in the space of the model input image, as `coordinate_space` sets, or as `object.decode.box_space` sets for packed keypoints. The host unprojects them to the source image. There are three forms:
  - single-person — one output with `semantic: keypoint_coordinates`. With no `components`, the values of each keypoint are `x, y`, or `x, y, z` when `keypoint.geometry: 3d` (skellytracker ADR-90CE). With `components`, the shape is `(B, P, len(components))`. `z` is root-relative depth (in `depth_unit`; [Depth](schema.md#depth)).
  - bottom-up, separate tensors — a primary detection output plus an `instance_keypoints` output.
  - bottom-up, packed — a `packed_detections` output that carries `packed_keypoints`.
- Score range ([Decoded keypoints](schema.md#decoded-keypoints)). A packed keypoint `score` is in `[0, 1]`, because the model activates it ([`packed_keypoints`](bottom-up.md#packed_keypoints-bottom-up-packed-rows)). The `score` value of an `instance_keypoints` tensor is in `[0, 1]` ([Bottom-up keypoints](bottom-up.md#fields)). [Decoded keypoints](schema.md#decoded-keypoints) gives the score of a keypoint with no score source.
- Components of the single-person form ([ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)). `components` of the `keypoint_coordinates` output gives the order of the values of each keypoint on the last axis. The shape is then `(B, P, len(components))`. Value `c` of a keypoint is at index `components.index(c)`. With no `components`, the host reads index 0 as `x`, index 1 as `y` and, for `keypoint.geometry: 3d`, index 2 as `z`. It reads no other value of the last axis, and no rule gives the size of that axis.
- The `score` component. With `score` in `components`, each keypoint of the output has a score source: the score of its decode is that value ([Decoded keypoints](schema.md#decoded-keypoints)). The value is in `[0, 1]`: the graph applies the activation, and the host applies none. The sidecar has no score map ([`V-post.keypoint.score_map-6`](score-map.md#validation-rules)). Each later step does not change: the unprojection, the depth, the keypoint clamp, the crop score, the missing rule and the derived points. Thus the missing rule of [Decoded keypoints](schema.md#decoded-keypoints) reads this score: a keypoint with a `score` of exactly `0` is missing, also when its coordinates are finite.

[Shape key](schema.md#shape-key)

## Validation rules

### Keypoint (`keypoint_detector`)

- [ ] `V-post.keypoint.decode.coordinate-1` `keypoint.decode.coordinate_space` must not be present unless `keypoint.decode.method: coordinate`. If it is present, it must be `pixel`, `normalized_01` or `normalized_11`.
- [ ] `V-post.keypoint.decode.coordinate-2` `outputs[].components` must not be present on an output unless its `semantic` is `keypoint_coordinates`. If it is present, it must be a list of unique values from `x`, `y`, `z` and `score`. The list must contain `x` and `y`. It must contain `z` if and only if `keypoint.geometry: 3d`. When the last dimension of the `shape` of the output is concrete, it must equal `len(components)`. When the last dimension of the entry of the output in `sizes.<size>.onnx.output_shapes` is concrete, it must equal `len(components)` ([ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)).

See also [Keypoint schema](schema.md#validation-rules) and [Bottom-up keypoints](bottom-up.md#validation-rules).

## Implementer guidance

- Read the values of a `keypoint_coordinates` output by the name of each component, as for `packed_keypoints`. Add no check of the last dimension for an output with no `components`: `V-post.keypoint.decode.coordinate-2` checks it only when `components` is present, so a file that was valid before loads as before. Do not write a default into `components` at load ([ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)).
- The RTMO `coordinate_space: pixel` is not verified. The probe of OpenMMLab-Exporter only checks that the sidecar says `pixel`. The kept keypoints fall inside their own box. That does not show whether the coordinates are in the 640 x 640 model-input space or in source pixels. (OpenMMLab-Exporter [`notes/decisions/scripts/rtmo_sidecar_probe.py:136`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/scripts/rtmo_sidecar_probe.py#L136) and [`notes/decisions/0020-rtmo-sidecar-contract.md:65-67`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/0020-rtmo-sidecar-contract.md#L65-L67))
- Include z in a 3D parity check. The historical landmark parity of Qualcomm-Exporter on seeded noise (max abs error): face (468 x 3, input 192) 4.58e-05 in fp32 and 0.0434 in fp16. Hand (21 x 3, input 256): 7.63e-05 in fp32 (x, y: 6.10e-05) and 6.87e-05 in fp16 (x, y: 3.81e-05). Its pass test covers x and y only (`difference[..., :2]`) with a limit of 1.0 px. z is not in the test. (Qualcomm-Exporter `exports/detectors/keypoint_detectors/mediapipe/face/mediapipe-face-default_b1_fp32.report.json`, `..._fp16.report.json` and the same files under `.../hand/`, field `artifact.parity`, untracked, HEAD 4ca45868431b67350c3c7ed900d5b3ff9f409905; [`qai_export.py:122-163`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/8d8e05a1c210dda5c2a1c4110bd7e4db860844fd/qai_export.py#L122-L163))

## Authoring guidance

- An output with the order `x, y` or `x, y, z` and no score needs no `components` ([`outputs` (keypoint)](schema.md#outputs-keypoint)).
- The `score` of a keypoint is in `[0, 1]` in the file, and it is in the tensor of the coordinates. When the source graph gives a raw value, or the scores in a second tensor, the activation and the join are graph changes. The user decides each graph change ([Graph review](../../../exporter-guide/features/graph-review.md#rules); [ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)).
- A `score` of exactly `0` removes the position of a keypoint ([Decoded keypoints](schema.md#decoded-keypoints)). A sigmoid in float16 gives exactly `0` for raw values for which a sigmoid in float32 gives a value above `0`. Keep the activation of the score in float32, also in an fp16 file. (arithmetic of [ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md), not a measurement)
- The `score` column applies to each keypoint of the output, also to a point of a [crop-only group](landmark-schema.md#crop-only-groups). A crop-only point with the score `0` is missing, and a pipeline then has no position for the box of the later model ([ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)).
- A sigmoid in float32 can also give exactly `0`. The `Sigmoid` of onnxruntime gives `0` for raw values near `-17` on the `cpu` and `cuda` execution providers, where the exact value is about `1e-8`. When the source never removes a keypoint because of its score, put a floor above `0` on the score in the graph, in float32, for example `Max(score, 1e-6)`. The floor is a graph change, and the user decides it ([Graph review](../../../exporter-guide/features/graph-review.md)). (MediaPipe-Exporter ADR-DTT1 item 7, branch `v2`, commit 3973bea, `decisions/evidence/DTT1-score-of-the-body-model.md`; 15 inputs of the MediaPipe pose model, fp32: the two crop-only points have raw values from -17.2 to -18.3, and of their 30 scores 14 are exactly `0` on `cpu`, 30 on `cuda`, and none on `trt-rtx` and `directml` (secondary))
- YOLO26-pose: `keypoint.decode` is `{method: coordinate}`. `coordinate_space` is not present, because the packed keypoints use `object.decode.box_space` (pixel) (skellytracker ADR-90CE). The Pose26 export decode gives the keypoints as `(xy + anchor) * stride` in model-input pixels. The graph applies the sigmoid to the third value. (Ultralytics-Exporter [`yolo_sidecar.py:527`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L527); ultralytics 8.4.184 `nn/modules/head.py:765-777`, installed copy in the Ultralytics-Exporter `.venv`)
- MediaPipe landmark models (historical code of Qualcomm-Exporter): the wrapper multiplies the landmark output by `[W, H, W]` of the crop (face 192, hand 256). Thus the ONNX gives crop pixels, with z scaled by the width. The historical sidecar says `{method: coordinate, coordinate_space: pixel, is_3d: true, depth_unit: pixel}`. In this spec, that is `keypoint.geometry: 3d` and `keypoint.decode: {method: coordinate, coordinate_space: pixel, depth_unit: pixel}`: the `z` of that file is in pixels of the crop, which is the model input, and the host scales it to the source image ([Depth](schema.md#depth); skellytracker ADR-90CE). The README calls z relative, not metric. (Qualcomm-Exporter [`qai_catalog.py:336-361`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_catalog.py#L336-L361); [`qai_sidecar.py:251-259`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L251-L259); [`README.md:147-149`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/README.md#L147-L149); `qai_catalog.py:89, 122`, commit a095041a5e9450df18637596fbaf6409f79e9fc6 on no branch (secondary))
- The `TensorsToLandmarksCalculator` of MediaPipe divides z by the crop size and by `normalize_z` 0.4. The spec has no field for the second divisor. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))
