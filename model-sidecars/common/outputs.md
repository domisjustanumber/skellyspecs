---
id: common.outputs
title: Outputs
kind: common
selectors: []
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar  # V-common.outputs-4 holds by the form: a size entry has no output (V-common.sizes_and_artifacts-3).
  load: skellytracker/core/detectors/generic/inference.py::run_batches  # It reads each output by its name. The detectors of skellytracker/core/detectors/generic/ select the tensors by semantic.
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/detectors/test_generic_detectors.py
vectors: null
status: {spec: stable, validate: implemented, load: implemented}
---

# Outputs

## Fields

Each entry describes one ONNX output tensor. `outputs` is required for every sidecar. The fields below are common to every role. The [object](../post/object/outputs.md#outputs-detection) and [keypoint](../post/keypoint/schema.md#outputs-keypoint) sections describe the role-specific fields.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | The name of the ONNX output tensor. It is unique within `outputs`. A sidecar declares one ONNX tensor exactly once. |
| `dtype` | object | yes | A map of precision → output element type, like `input.dtype` (for example `{fp32: float32, fp16: float32}`). The output type can differ from the input precision. Each value is `float32`, `float16`, `uint8` or `int8`. |
| `shape` | array | no | The output tensor shape. `-1` marks a dynamic dimension. A sidecar omits this field for keypoint outputs whose shape varies with the input size, for example SIMCC bins or heatmap cells. If the row dimension of a detection output depends on the size, it is `-1` at the family level. |
| `semantic` | enum | yes | The value is from a closed set: `packed_detections`, `boxes`, `scores`, `class_logits`, `simcc_x`, `simcc_y`, `keypoint_coordinates`, `instance_keypoints`, `heatmap`, `keypoint_offsets`, `crop_score`, `binary_class`. It links the tensor to `object.decode` / `keypoint.decode`. |

## Behaviour

All sizes in a sidecar share one output contract. Each output tensor has the same name, the same semantics and the same keypoint or class count across sizes. Fixed-shape outputs differ only in the batch dimension. Two kinds of output can also vary with the input size: spatial-dependent keypoint outputs (SIMCC bins and heatmap cells) and dense per-anchor detection outputs. For size-dependent detection outputs, the family-level `shape` uses `-1` for the row dimension. `sizes.<size>.onnx.output_shapes` gives the shape of each output for the artifacts of one size. It has `-1` for an axis that the graph leaves symbolic ([Sizes and artifacts](sizes-and-artifacts.md#sizessizeonnx); skellytracker ADR-JAA4).

A sidecar with both roles lists every tensor in one `outputs` array. The `semantic` of each tensor routes the tensor to its decoder. These semantics go to `object.decode`: `packed_detections`, `boxes`, `scores` and `class_logits`. These semantics go to `keypoint.decode`: `simcc_x`/`simcc_y`/`keypoint_coordinates`/`instance_keypoints`/`heatmap`/`keypoint_offsets`. The semantics `crop_score` and `binary_class` are also keypoint semantics. They do not hold keypoints: each holds one value for each crop of a top-down model ([Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class); [ADR-RRP1](../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)). The detection semantics require `role` to include `object_detector`. The keypoint semantics require `role` to include `keypoint_detector`.

The ONNX graph can have an output tensor that `outputs` does not list. The host does not read that tensor, and the host does not refuse the file because of it. No rule of this section applies to it. A rule of another section that names each graph output applies to it, for example a step of the [batch conversion](batch-conversion.md#static-batch-v1) ([ADR-6CTF](../decisions/entries/6CTF-a-graph-output-that-outputs-does-not-list.md)).

## Validation rules

- [ ] `V-common.outputs-1` The values of `outputs[].name` must be unique.
- [ ] `V-common.outputs-2` Each output must have a `dtype`. Its keys must be precision keys ([V-common.sizes_and_artifacts-6](sizes-and-artifacts.md#validation-rules)). The keys must cover the precisions that `precision_artifacts` declares (skellytracker ADR-JAA4). Its values must be `float32`, `float16`, `uint8` or `int8`.
- [ ] `V-common.outputs-3` The `semantic` of each output must be one of `packed_detections`, `boxes`, `scores`, `class_logits`, `simcc_x`, `simcc_y`, `keypoint_coordinates`, `instance_keypoints`, `heatmap`, `keypoint_offsets`, `crop_score`, `binary_class` (skellytracker ADR-0QKK; [ADR-RT9B](../decisions/entries/RT9B-heatmap-decode.md); [ADR-RRP1](../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)). The detection semantics are the first four. They require `role` to include `object_detector`. The keypoint semantics are the other eight. They require `role` to include `keypoint_detector`.
- [ ] `V-common.outputs-4` All sizes must share the same output names, semantics, and keypoint or class counts. Spatial-dependent dimensions can scale with the input size.

See also [Identity](identity.md#validation-rules), [Sizes and artifacts](sizes-and-artifacts.md#validation-rules) and [Object outputs](../post/object/outputs.md#validation-rules).

## Implementer guidance

- Bind each tensor by its sidecar `name`, and route it by its `semantic`. Do not guess from the tensor name.
  - The RTMO tensor named `keypoints` has the semantic `instance_keypoints`. (OpenMMLab-Exporter [`rtmo/sidecar.py:110-139`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/sidecar.py#L110-L139))
  - The RF-DETR tensor named `labels` holds class logits, not class ids. (Roboflow-Exporter [`README.md:519-534`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b46b98fa826ffdef46fdfba66c1f8b189a68f8c6/README.md#L519-L534))
  - The ONNX decoder of Roboflow-Exporter binds the outputs by a name substring (`dets` or `box`, `labels` or `logit`). If that fails, it binds by shape, and then by position. (Roboflow-Exporter [`onnx_runtime/convert_rf_detr_coco.py:74-113`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/convert_rf_detr_coco.py#L74-L113))
  - Its PyTorch adapter renames `pred_boxes` and `pred_logits` to `dets` and `labels`. (Roboflow-Exporter [`rf_detr/python_inference.py:86-96`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b46b98fa826ffdef46fdfba66c1f8b189a68f8c6/rf_detr/python_inference.py#L86-L96))
- The YOLO26 pose sidecar of Ultralytics-Exporter declares the single tensor `output0` twice, once as `packed_detections` and once as `instance_keypoints` (both `[1, 300, 57]`). The spec requires unique output names (`V-common.outputs-1`), so that file is invalid. (Ultralytics-Exporter [`yolo_sidecar.py:574-582`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L574-L582), [`yolo_sidecar.py:596`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L596); local export `exports/detectors/keypoint_detectors/yolo26/body/yolo26-body.yaml:13-26`, not in git)

## Authoring guidance

- Write `-1` for an axis that depends on the input size, and put the shape of each size in `output_shapes`, with `-1` for an axis that the graph leaves symbolic.
  - RTMDet-person has 2100 rows at 320 and 8400 at 640. The family shapes are `[-1, -1, 4]` (`boxes`) and `[-1, -1]` (`scores`). (OpenMMLab-Exporter [`rtmdet_person/sidecar.py:110-126`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/sidecar.py#L110-L126) and [`rtmdet_person/contract.py:10-11`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/f946e5dd10174202330c63a7ddf1e9f5d4b543d7/rtmdet_person/contract.py#L10-L11))
  - RF-DETR writes `[-1, 300, 4]` and `[-1, 300, 91]` with `rank: 3`. The spec has no `rank`. Do not write it (skellytracker ADR-90CE). (Roboflow-Exporter [`rf_detr/sidecar.py:254-270`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L254-L270))
  - The RTMW SimCC outputs have no `shape`, because the bin counts scale with the input size. They have only the `semantic` (`simcc_y` when the name ends in `y`, else `simcc_x`), `keypoint_axis: 1` and `keypoint_count: 133`. (OpenMMLab-Exporter [`rtmw/sidecar.py:108-120`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/sidecar.py#L108-L120))
- Read the output name, the dtype for each precision and the shape from the graph. Hard-code only the `semantic` and the fields.
  - Ultralytics-Exporter reads them from the smallest-batch artifact of the first size (name `output0`, dtype `float32` for every precision). (Ultralytics-Exporter [`yolo_sidecar.py:342-349`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L342-L349), [`yolo_sidecar.py:363-371`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L363-L371), [`yolo_sidecar.py:436-464`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L436-L464))
  - Roboflow-Exporter checks the names and the shapes against its identity constants (`num_queries` 300, `num_class_logits` 91). It allows only `float32` and `float16`. (Roboflow-Exporter [`rf_detr/sidecar.py:125-151`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L125-L151), [`rf_detr/sidecar.py:225-233`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L225-L233))
  - Qualcomm-Exporter writes `packed_detections` with the shape `[1, 896, 5]` and the fields `x1, y1, x2, y2, score`. The 896 anchors are a constant of its catalog, and a check runs the wrapped module once and compares the shape. (Qualcomm-Exporter [`qai_sidecar.py:113-123`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L113-L123) and [`qai_catalog.py:44-46`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L44-L46), [`qai_catalog.py:58`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L58), [`qai_catalog.py:155-173`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L155-L173))
- Ultralytics-Exporter and Qualcomm-Exporter write the smallest native batch present into `outputs[].shape[0]`. The generated files have `1`, for example `[1, 300, 6]`. (Ultralytics-Exporter local export `exports/detectors/object_detectors/yolo26/yolo26.yaml:14-19`, not in git, and [`yolo_sidecar.py:342-349`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L342-L349), [`yolo_sidecar.py:444-455`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L444-L455); Qualcomm-Exporter [`qai_sidecar.py:79-95`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L79-L95), [`qai_sidecar.py:111-113`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L111-L113) and [`tests/test_qai_sidecar.py:20-52`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/tests/test_qai_sidecar.py#L20-L52))
- After tf2onnx, map the output names by the TFLite output order and shape. Do not use the `Identity_N` numbering. These are plan facts, with no other evidence.
  - Assert the TFLite order and the shapes against a catalog before you rename. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))
  - The hand flag and the handedness outputs are both `[1, 1]`, so only the TFLite order (flag, then handedness) tells them apart. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))
- The MediaPipe hand landmark model has outputs beyond the landmarks: a presence score, a handedness score and world landmarks. The presence score has the semantic `crop_score`, and the handedness score has the semantic `binary_class`. The closed `semantic` set has no value for the world landmarks: do not list that tensor in `outputs`. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))

## Examples

```yaml
# One-stage object and keypoint model with separate tensors (role: [object_detector, keypoint_detector]).
# Excerpt of an RTMO body7 sidecar of OpenMMLab-Exporter. NMS is inside the graph, so the row count is
# dynamic and the host uses `selection: none`. YOLO26-pose emits the packed single-tensor
# layout instead (see Bottom-up keypoints).
outputs:
  - name: dets
    dtype: {fp32: float32}
    shape: [-1, -1, 5]
    semantic: packed_detections
    fields: [x1, y1, x2, y2, score]
  - name: keypoints
    dtype: {fp32: float32}
    shape: [-1, -1, 17, 3]
    semantic: instance_keypoints
    keypoint_axis: 2
    keypoint_count: 17

object:
  classes: [person]
  decode:              # object decode — applies to the primary detection tensor
    selection: none    # graph-final rows; no `max_detections`, because the row count is dynamic
    box_format: xyxy
    box_space: pixel
    score_field: score
    min_score: 0.1

keypoint:              # keypoint decode — `instance_keypoints` rows follow the surviving detection rows
  estimator_type: bottom_up
  geometry: 2d
  # ... point_names / skeletons ...
  decode:
    method: coordinate
    coordinate_space: pixel
```
