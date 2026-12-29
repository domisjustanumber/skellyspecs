---
id: post.keypoint.schema
title: Keypoint schema
kind: schema
selectors:
  - role=keypoint_detector
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar  # load_sidecar gives it the landmark schema registry for V-post.keypoint.schema-10.
  load: skellytracker/core/model_spec/model.py::KeypointSpec  # skellytracker/core/detectors/processing/post/keypoint_schema.py applies the run-time rules: mark_missing and derived_points.
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/sidecar/test_rtmpose_body_sidecar.py
  - skellytracker/tests/sidecar/test_rtmpose_hand_sidecar.py
  - skellytracker/tests/sidecar/test_rtmpose_face_sidecar.py
  - skellytracker/tests/sidecar/test_rtmw_sidecar.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/model_spec/test_loader.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/post.keypoint.schema.yaml
status: {spec: stable, validate: implemented, load: implemented}
---

# Keypoint schema

## Fields

The `keypoint` block is required when `role` includes `keypoint_detector`. It declares these items:

- the keypoints that a model produces
- the skeleton or skeletons that join the keypoints
- the landmark schema of the keypoints, which gives their groups and their canonical mapping ([Landmark schema](landmark-schema.md#fields))
- how the host decodes raw outputs into keypoints

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint.estimator_type` | enum | yes | The value is `top_down` or `bottom_up`. A top-down model sees one instance in each crop (skellytracker ADR-KY2J). The host makes each crop with `affine_crop` from a box or an ROI of an upstream node. A bottom-up model emits all instances in one pass (for example RTMO or YOLO26-pose). |
| `keypoint.geometry` | enum | yes | The output kind of the family: `2d` or `3d`. A catalog can filter models by it. With `3d`, the model emits a third coordinate, the root-relative depth in `keypoint.decode.depth_unit`. Its form is one of these: `(B, P, 3)` keypoints, or `(B, P, 4)` keypoints with a `score` (`coordinate`), an `instance_keypoints` tensor `(B, I, P, 4)` or a `z` packed component (bottom-up `coordinate`). |
| `keypoint.landmark_schema` | string | yes | The `name` of a registered landmark schema, for example `COCO_WholeBody` (`V-post.keypoint.schema-10`; [Landmark schema](landmark-schema.md#behaviour); skellytracker ADR-23F5). |
| `keypoint.point_names` | array[string] or `$ref` | yes | The ordered list of keypoint names that the model outputs. The i-th name is the i-th model output index. |
| `keypoint.skeletons` | array[Skeleton] or `$ref` | yes | The named skeletons. Each skeleton joins `point_names` into a different skeleton. |
| `keypoint.derived_points` | object | no | An optional map of derived point name → derivation. The skeleton edges can reference these points. |
| `keypoint.decode` | object | yes | It sets how the host decodes raw model outputs into keypoints (see below). Required for all `keypoint_detector` models. |
| `keypoint.binary_class` | object | conditional | The two class names of the output with the semantic `binary_class`: `{high: <class name>, low: <class name>}`. It is required when the sidecar has such an output, and it is invalid without one ([Crop score and binary class](#crop-score-and-binary-class)). |
| `keypoint.overlay` | object | no | How a host draws the keypoints and a skeleton ([Overlay](overlay.md#fields)). |

### `outputs` (keypoint)

The fields common to every output are in [Outputs](../../common/outputs.md#fields).

Additional fields on keypoint output tensors:

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint_axis` | int | conditional | The axis that holds the keypoints in a keypoint output. The default is `1` for `(B, P, …)` tensors (`simcc_x`/`simcc_y`/`keypoint_coordinates`). For `instance_keypoints` `(B, I, P, …)`, the field is required and its value is `2`. |
| `keypoint_count` | int | no | The number of keypoints in a keypoint output. If the author sets this field, it must equal `len(point_names)`. If the author omits it, its value is `len(point_names)`. |
| `components` | array[enum] | no | For an output with `semantic: keypoint_coordinates` only. The order of the values of each keypoint on the last axis, drawn from `x`, `y`, `z` and `score`. It must contain `x` and `y`. It must contain `z` if and only if `keypoint.geometry: 3d`. When absent, the host reads `x, y`, or `x, y, z` for `3d`, at the first indices of the last axis. An absent key is not the list `[x, y]`: `V-post.keypoint.decode.coordinate-2` checks the last dimension only for a key that the file has ([Coordinate decode](decode-coordinate.md#behaviour); [ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)). |

An output with the semantic `crop_score` or `binary_class` holds one value for each crop. Its shape is `(B)` or `(B, 1)`. It has no `keypoint_axis` and no `keypoint_count` ([Crop score and binary class](#crop-score-and-binary-class)).

`instance_keypoints` tensor layout: [Bottom-up keypoints](bottom-up.md#fields).

### `keypoint.point_names`

This is the complete ordered list of the keypoint names that the model produces. The list is **always in the model's output order**. The i-th name corresponds to the i-th row of the keypoint output of the model. Each name must be unique within a sidecar. Write side-specific points literally (for example `right_hand_root`, `left_hand_root`). The keypoint count comes from this list. It is `len(point_names)`. The list follows `V-post.keypoint.schema-10` and `V-post.keypoint.schema-11`. The pipeline spec writes a point name as `<group>/<point>` (skellytracker ADR-4MP6 item 1).

### `keypoint.skeletons`

Named skeletons join `point_names` entries. A sidecar can list more than one skeleton for the same keypoints. For example, an RTMW wholebody output can use an RTMPose skeleton or an OpenPose skeleton. The selected `skeletons` entry sets the skeleton. The first entry is the default when no skeleton is named. The list can be empty. A sidecar with an empty list has no skeleton: a host draws no edge for it. For example, a sidecar whose landmark schema has only crop-only groups has no edge to draw ([Crop-only groups](landmark-schema.md#crop-only-groups)).

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint.skeletons[].name` | string | yes | The skeleton name. It must be unique within the sidecar (for example `rtmpose_skeleton`, `openpose_skeleton`). |
| `keypoint.skeletons[].edges` | array[[name, name]] | yes | Edge pairs that join `point_names`/`derived_points` names. |

Both names in every edge must appear in `point_names` or `derived_points`.

### `keypoint.derived_points`

The host computes derived points from `point_names`. The skeleton edges can reference derived points (for example `neck` of OpenPose). Each entry has one of these forms:

| Form | YAML | Meaning |
|------|------|---------|
| passthrough | `nose_dup: "nose"` | The derived point is the keypoint with that name. |
| mean | `neck: ["left_shoulder", "right_shoulder"]` | The derived point is the unweighted mean of the listed keypoints. |
| weighted | `mid_hip: {left_hip: 0.5, right_hip: 0.5}` | The derived point is the weighted sum of the listed keypoints. The host uses the weights as given. The weights must sum to 1, within an absolute tolerance of `1e-6`. A weight can be negative. |

Each of the three forms gives `x` and `y` only. A derived point has no `z`, also for a model with `keypoint.geometry: 3d` ([ADR-VW9V](../../decisions/entries/VW9V-depth-of-a-keypoint-in-pixels.md)). A derived point is missing when one or more of its source keypoints are missing ([Decoded keypoints](#decoded-keypoints)). The mean and the weighted forms do not drop a missing source. The score of a derived point is the minimum of the scores of its sources.

A `prefixes` list expands one entry to both sides. `prefixes` is a key of the `derived_points` map, beside the entries. Thus a derived point cannot have the name `prefixes` ([ADR-KV0Q](../../decisions/entries/KV0Q-four-corrections-of-the-sidecar-spec.md)). The prefix applies to the derived name and to each source. With `prefixes: [right_hand_, left_hand_]`, `[prefix]palm_center: ["root", "thumb1", "forefinger1"]` produces `right_hand_palm_center = mean(right_hand_root, right_hand_thumb1, right_hand_forefinger1)` and `left_hand_palm_center = mean(left_hand_root, left_hand_thumb1, left_hand_forefinger1)`. An entry without `[prefix]` is literal. `[prefix]` keys must be YAML-quoted. An unquoted leading `[` opens a flow sequence. A flow sequence is a parse error as a block-mapping key.

### `keypoint.decode`

This field declares how the raw output tensors of the model become keypoints.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint.decode.method` | enum | yes | The value is `simcc` or `coordinate`. |
| `keypoint.decode.depth_unit` | enum | required when `keypoint.geometry: 3d` (skellytracker ADR-90CE) | The unit of the root-relative depth coordinate `z` of a decoded keypoint: `m`, `mm` or `pixel`. With `pixel`, the model gives `z` in the scale of `x` of its input, and the host scales `z` to the source image as it scales `x` ([Depth](#depth)). |
| `keypoint.decode.clamp_keypoints` | bool | no | The default is `false`. When `true`, the host clamps each unprojected keypoint to the source image: `x` to `[0, W]` and `y` to `[0, H]`, with `W` and `H` the width and the height of the source image. The clamp applies with each decode method. The value `true` is valid only with the resize method `letterbox`, `stretch` or `none` (`V-post.keypoint.schema-13`; see [Decoded keypoints](#decoded-keypoints); [ADR-T862](../../decisions/entries/T862-keypoint-clamp-to-the-source-image.md)). |
| `keypoint.decode.min_crop_score` | float | conditional | The threshold of the crop score. An instance is present only when its crop score is `>` this value. It is required when the sidecar has an output with the semantic `crop_score`, and it is invalid without one. This spec gives no default ([Crop score and binary class](#crop-score-and-binary-class)). |

Method-specific field: [`keypoint.decode.coordinate_space`](decode-coordinate.md#fields).

Decode methods:

- [SimCC decode](decode-simcc.md#behaviour)
- [Coordinate decode](decode-coordinate.md#behaviour)

#### Shape key

- `B` — the batch axis (the person crops for a top-down model).
- `I` — the instance axis of a bottom-up `instance_keypoints` tensor. `I` equals the detection row count `Q`.
- `P` — the number of points (`len(point_names)`).
- `H`, `W` — the spatial height and width of the output tensor.
- `X_bins`, `Y_bins` — the SIMCC x and y bin counts. The host reads them from the output tensors. The bin→pixel scale is `input_width / X_bins` and `input_height / Y_bins`.
- For `keypoint.geometry: 3d`, the third coordinate is root-relative depth, in `depth_unit`. Note: for 3D single-person keypoints, `(B, P, 3)` is `x, y, z`, and `(B, P, 4)` with `components: [x, y, z, score]` is `x, y, z, score` ([Coordinate decode](decode-coordinate.md#behaviour)). For bottom-up `instance_keypoints`, `(B, I, P, 3)` is `x, y, score`. For 3D bottom-up `instance_keypoints`, `(B, I, P, 4)` is `x, y, z, score`.

## Behaviour

### Decoded keypoints

Each decode method gives a score for each keypoint. Each decode method states the range of its score. A keypoint has a score source when its decode takes the score from the model output: the score of the `simcc` decode, the `score` value of an `instance_keypoints` tensor, the `score` component of `packed_keypoints`, or the `score` component of a `keypoint_coordinates` output ([ADR-4DET](../../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)). A keypoint of a `keypoint_coordinates` output with no `score` in its `components` has no score source. A keypoint of a `packed_keypoints` object with no `score` in its `components` has no score source. A keypoint with no score source has the score `1.0`.

**Keypoint clamp.** When `keypoint.decode.clamp_keypoints` is `true`, the host clamps each keypoint after the unprojection and before the missing rule. It sets `x` to `[0, W]` and `y` to `[0, H]`. `W` and `H` are the width and the height of the source image. The bounds `0`, `W` and `H` are in the ranges. The clamp applies to each keypoint, with any score, for each decode method and each output form. It does not change the score, and it does not change `z`. The clamp changes positive infinity to the upper bound and negative infinity to `0`. NaN stays NaN. When `clamp_keypoints` is `false` or absent, the host does not change the coordinates. `object.decode.clamp_boxes` does not clamp a keypoint. The bounds `0`, `W` and `H` are the edges of the source image only when a coordinate is a position on the image plane. For the resize methods `fit` and `affine_crop`, a coordinate is a pixel index, and the edges of the image are `-0.5`, `W - 0.5` and `H - 0.5` ([Pixel centres](../../pre/interpolation.md#pixel-centres)). Thus a sidecar can have `clamp_keypoints: true` only with the resize method `letterbox`, `stretch` or `none`. A clamp for the pixel-index convention needs a model whose upstream clamp is measured ([ADR-T862](../../decisions/entries/T862-keypoint-clamp-to-the-source-image.md)).

After the decode, the unprojection and the keypoint clamp, a keypoint is missing when its score is `<= 0`, when its score is NaN, or when one or more of its coordinates are not finite. A coordinate is not finite when it is NaN, positive infinity or negative infinity. The coordinates are `x` and `y` after the unprojection and the keypoint clamp and, for `keypoint.geometry: 3d`, `z`. This rule applies to each keypoint, with or without a score source ([ADR-3H63](../../decisions/entries/3H63-score-of-a-keypoint-with-no-score-source.md)). The host sets `x`, `y` and, for 3D, `z` of a missing keypoint to NaN and its score to `0`. A host compares the keypoint scores with its thresholds after this rule (skellytracker ADR-88WQ). When the size has a `score_map`, the host maps the score of each keypoint that is not missing after this rule ([Keypoint score map](score-map.md#behaviour); [ADR-F067](../../decisions/entries/F067-simcc-score-map.md)). A missing keypoint keeps the score `0`. The host compares the mapped score with its thresholds. The raw score stays available. The score of a derived point is the minimum of the mapped scores of its sources.

### Depth

`z` of a keypoint is its depth relative to a root, as the model gives it. The root is the origin of `z`: a keypoint of the same instance, or a position that is not a keypoint. The model sets the root and the sign of `z`, and this spec does not change them. `z` is relative to one instance. It is not a distance from the camera, and it is not an observation of the camera: a host must not use it as an input of a triangulation.

`keypoint.decode.depth_unit` is the unit of `z` of a decoded keypoint. `pixel` is a pixel of the source image: `z` is in the scale of `x` of the decoded keypoint. `m` is a metre, and `mm` is a millimetre.

With `depth_unit: pixel`, the model gives `z` in the scale of `x` of its input. The host changes `z` with the scale factor of `x` of each step of the [unprojection](../unprojection.md#behaviour). It adds no shift, no pad, no translation and no rotation:

1. The conversion to model-input pixels. For the space `pixel`, `z` does not change. For `normalized_01`, the host multiplies `z` by the model input width. For `normalized_11`, the host multiplies `z` by half of the model input width. The space is `keypoint.decode.coordinate_space`, or `object.decode.box_space` for a packed `z`.
2. The inverse of the resize method. The host multiplies `z` by the depth factor of the method:

| Method | Depth factor |
|--------|--------------|
| `letterbox` | `src_w / n_w` |
| `stretch` | `src_w / T_w` |
| `fit` | `1 / s` |
| `none` | `1` |
| `affine_crop` | `w / T_w`, with `w` the crop width after the aspect step of the [affine crop](../../pre/resize-affine-crop.md#behaviour) |

The symbols are those of the Inverse of each resize section. The depth factor of `affine_crop` is not an entry of the matrix `M`: an entry of `M` is near `0` for an ROI with a rotation of 90 degrees. After the two steps, `z` is in source-image pixels along the x axis, as `x` of the decoded keypoint is ([ADR-VW9V](../../decisions/entries/VW9V-depth-of-a-keypoint-in-pixels.md)).

The rule applies to each `z`: of a `keypoint_coordinates` output, of an `instance_keypoints` tensor and of a packed `z` component. With `depth_unit: m` or `mm`, the model gives `z` in that unit, and the host does not change `z`. The host divides `z` by no constant: a graph gives `z` in the scale of `x` of its input ([Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added)). The keypoint clamp does not change `z`.

### Crop score and binary class

A top-down model can have two more outputs, each with one value for each crop. This spec has the two outputs for each model with `keypoint.estimator_type: top_down`, with each decode method. A bottom-up model has no crop, and it cannot have them ([ADR-RRP1](../../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).

**Crop score.** The crop score is the score of the model that its crop holds an instance. The output with the semantic `crop_score` holds it. The value is in `[0, 1]`: the graph applies the activation, and the host applies none. The host compares the crop score with `keypoint.decode.min_crop_score`. The comparison is strict and in float32, as each score comparison of the [object decode](../object/decode.md#selection-behaviour). An instance is present when its crop score is `>` the threshold. An instance is not present when its crop score is equal to the threshold, when it is less than the threshold, and when it is NaN. Each keypoint of an instance that is not present is a missing keypoint: the host sets `x`, `y` and, for 3D, `z` to NaN and the score to `0`, as the missing rule does ([Decoded keypoints](#decoded-keypoints)). The crop score does not change a keypoint of a present instance: the keypoint keeps the score of its decode, and a keypoint with no score source keeps the score `1.0`. The missing rule and the score map apply to it as to each keypoint. The score map does not run on a keypoint of an instance that is not present, because that keypoint is missing: the keypoint keeps the score `0`, with each score map. The crop score is not the score of a keypoint, and it is not the score of the box or the ROI that gave the crop. A sidecar with no `crop_score` output has no instance that is not present.

**Binary class.** The output with the semantic `binary_class` holds one value in `[0, 1]` for each crop: the graph applies the activation, and the host applies none. `keypoint.binary_class` gives the two class names. The class of an instance is `high` when the value is `> 0.5`. It is `low` when the value is `0.5` or less. The comparison is in float32. An instance has no class when the value is NaN, and when the instance is not present. The author writes the two names, and no rule takes a class from the position of a name in a list. When the two classes are the left and the right of a body part, each name is the side of the anatomy as the model input shows it: on an image that is not mirrored, it is the side of the subject. The author must find which name is `high` by a measurement on labelled images that are not mirrored.

## Validation rules

### Keypoint (`keypoint_detector`)

- [ ] `V-post.keypoint.schema-1` The sidecar must declare `keypoint` (with `estimator_type`, `geometry` and `landmark_schema`), `keypoint.decode`, `keypoint.point_names` and `keypoint.skeletons` (skellytracker ADR-90CE; skellytracker ADR-23F5).
- [ ] `V-post.keypoint.schema-3` `keypoint.estimator_type` must be `top_down` or `bottom_up` (skellytracker ADR-KY2J). `keypoint.decode.method` must be `simcc` or `coordinate`.
- [ ] `V-post.keypoint.schema-4` The names in `keypoint.point_names` must be unique.
- [ ] `V-post.keypoint.schema-5` Every `keypoint.skeletons[].edges` endpoint must appear in `keypoint.point_names` or `keypoint.derived_points`. The `keypoint.skeletons[].name` values must be unique. `keypoint.skeletons` must be a list. The list can be empty ([ADR-3DQA](../../decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)).
- [ ] `V-post.keypoint.schema-6` The names in `keypoint.derived_points` must be unique. Each derivation must be a string (passthrough), a list of names (mean) or a name→number map (weighted). The weights of a weighted derivation must sum to 1, within an absolute tolerance of `1e-6`. Every referenced source name must appear in `keypoint.point_names`.
- [ ] `V-post.keypoint.schema-7` A `simcc` decoder must declare exactly one `simcc_x` output and exactly one `simcc_y` output. It must have `keypoint.geometry: 2d`: the spec has no 3D SimCC decode (skellytracker ADR-9HBB). A `coordinate` decoder must declare exactly one `keypoint_coordinates` output (single-person). For a `bottom_up` model, this decoder must instead declare one primary detection output. It must also declare either one `instance_keypoints` output, or `packed_keypoints` on the `packed_detections` output. It must not declare both (skellytracker ADR-90CE).
- [ ] `V-post.keypoint.schema-8` If the author sets `keypoint_count` on a keypoint output, it must equal `len(keypoint.point_names)`.
- [ ] `V-post.keypoint.schema-9` `keypoint.geometry` must be `2d` or `3d`. When it is `3d`, `keypoint.decode.depth_unit` must be present and must be one of `m`, `mm` or `pixel`. `depth_unit` must not be present unless `keypoint.geometry: 3d` (skellytracker ADR-90CE).
- [ ] `V-post.keypoint.schema-10` `keypoint.landmark_schema` must be the `name` of a schema of the registry ([Landmark schema](landmark-schema.md#behaviour)). `keypoint.point_names` must equal the point names of that schema: the same names, in the same order (skellytracker ADR-23F5).
- [ ] `V-post.keypoint.schema-11` A name in `keypoint.point_names` must not contain `/` or a whitespace character (skellytracker ADR-23F5).
- [ ] `V-post.keypoint.schema-12` If `keypoint.decode.clamp_keypoints` is present, it must be a boolean ([ADR-T862](../../decisions/entries/T862-keypoint-clamp-to-the-source-image.md)).
- [ ] `V-post.keypoint.schema-13` `keypoint.decode.clamp_keypoints` must not be `true` unless `input.resize.method` is `letterbox`, `stretch` or `none` ([ADR-T862](../../decisions/entries/T862-keypoint-clamp-to-the-source-image.md)).
- [ ] `V-post.keypoint.schema-14` A sidecar must not have more than one output with the semantic `crop_score`, and it must not have more than one output with the semantic `binary_class`. A sidecar with such an output must have `keypoint.estimator_type: top_down`. If such an output has a `shape`, the shape must have one axis, or two axes with the second axis `1`. Such an output must not have `keypoint_axis` or `keypoint_count` ([ADR-RRP1](../../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).
- [ ] `V-post.keypoint.schema-15` `keypoint.decode.min_crop_score` must be present when an output has the semantic `crop_score`. It must not be present when no output has that semantic. It must be a finite number that is `>= 0` and `< 1`. A boolean is not a number ([ADR-RRP1](../../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).
- [ ] `V-post.keypoint.schema-16` `keypoint.binary_class` must be present when an output has the semantic `binary_class`. It must not be present when no output has that semantic. It must have exactly the keys `high` and `low`. Each value must be a non-empty string, and the two values must be different ([ADR-RRP1](../../decisions/entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).

See also [Affine crop](../../pre/resize-affine-crop.md#validation-rules), [Landmark schema](landmark-schema.md#validation-rules), [Canonical mapping](canonical-mapping.md#validation-rules) and [Bottom-up keypoints](bottom-up.md#validation-rules).

## Implementer guidance

- Take the keypoint count from `len(point_names)` or `keypoint_count`, not from the ONNX shape. The keypoint axis of the real RTMW-M graph is symbolic (`[1, symbolic, 384]`). (OpenMMLab-Exporter [`rtmw/contract.py:12-13`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/68a6c6d103a63d9df10668990d937abb23de73fb/rtmw/contract.py#L12-L13); [`notes/decisions/0019-rtmw-real-export-sidecar-contract.md:27-28`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/c85abf7da34d1e4da7c129f3382173f7153f60fa/notes/decisions/0019-rtmw-real-export-sidecar-contract.md#L27-L28))
- No exporter checks the third channel of the RTMO `[B, Q, 17, 3]` `instance_keypoints` tensor. The probe of OpenMMLab-Exporter compares x and y only (`kpts[:, :, :2]`). The reading `(x, y, score)` and the activated score come from the spec, not from a measurement ([Bottom-up keypoints](bottom-up.md#fields)). (OpenMMLab-Exporter [`notes/decisions/scripts/rtmo_sidecar_probe.py:97-102`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/scripts/rtmo_sidecar_probe.py#L97-L102))
- The YOLO26-pose graph applies the sigmoid to the keypoint score inside the graph (the third value of each keypoint). (ultralytics 8.4.184 `nn/modules/head.py:765-777`, installed copy in the Ultralytics-Exporter `.venv`)
- Do the keypoint clamp as one step for each decode, after the unprojection and before the missing rule. The upstream of YOLO26-pose subtracts the pad, divides by the gain and then clamps `x` to `[0, w]` and `y` to `[0, h]` of the source image. It does not read the score. (ultralytics [`ultralytics/models/yolo/pose/predict.py:62-64`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/models/yolo/pose/predict.py#L62-L64), [`ultralytics/utils/ops.py:839-845`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L839-L845), [`ultralytics/utils/ops.py:322-326`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L322-L326))
- Do the crop score check for each crop of the batch. Do not apply an activation: the graph gives the value in `[0, 1]`. The hand landmark graph of MediaPipe 1.2.2 compares the hand flag with its threshold strictly, with no activation after the tensor. That graph compares in float64. The float32 comparison of this spec gives a different result only for a score that is equal to the float32 value of the threshold. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc:306-319`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L306-L319), [`calculators/util/thresholding_calculator.cc:123-124`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/thresholding_calculator.cc#L123-L124))
- An upstream that drops an instance from a list is not a pattern for the host: the host makes each keypoint of the instance missing and keeps the instance. The hand landmark graph of MediaPipe 1.2.2 gives no landmarks for a hand below the threshold, so its list has no item for that hand. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc:350-352`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L350-L352))
- Scale `z` only with `depth_unit: pixel`, with the two steps of [Depth](#depth), and keep the sign of `z`. With `m` or `mm`, do not change `z`. Do not take the depth factor of `affine_crop` from the matrix `M`. The projection step of the hand landmarker of MediaPipe 1.2.2 multiplies `z` by the width of the crop rectangle, as it does for `x`: the depth factor `w / T_w` gives the same value for a `z` in model-input pixels. (google-ai-edge/mediapipe [`calculators/util/landmark_projection_calculator.cc:93-96`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/landmark_projection_calculator.cc#L93-L96))
- Use the decoded keypoint arrays in `point_names` order. Do not reorder them in the detector. Compare the keypoints of a parity test by name, not by array position. (skellytracker ADR-0003)

## Authoring guidance

- RTMW: `estimator_type` is `top_down` and `landmark_schema` is `COCO_WholeBody`. `point_names` holds 133 names in the model output order: 0-16 body, 17-22 feet, 23-90 face (`face-0` to `face-67`), 91-111 left hand (from `left_hand_root`) and 112-132 right hand. `skeletons` is one skeleton `wholebody` with 130 edges: the 65 links of the COCO-WholeBody metainfo, then 65 face edges that the exporter defines, because the metainfo has no face link. The edges are converted from index pairs to names. (OpenMMLab-Exporter [`rtmw/keypoints.py:1-8`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/keypoints.py#L1-L8), [`rtmw/keypoints.py:12-146`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/keypoints.py#L12-L146), [`rtmw/keypoints.py:148-217`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/keypoints.py#L148-L217) and [`rtmw/sidecar.py:154-163`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/sidecar.py#L154-L163); [`rtmw/keypoints.py:219-243`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/efbe0273a6095eac0393824ea0267089c6513a08/rtmw/keypoints.py#L219-L243))
- RTMO: `estimator_type` is `bottom_up` and `landmark_schema` is `COCO17`. `point_names` holds the 17 COCO keypoints in COCO order. `skeletons` is one skeleton `coco` with 19 edges. `num_keypoints=17` in the head config (line 467 of the m config) gives `keypoint_count` 17. (OpenMMLab-Exporter [`rtmo/sidecar.py:155-163`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/sidecar.py#L155-L163) and [`rtmo/keypoints.py:10-52`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/keypoints.py#L10-L52); [`mmdeploy-convert/model_cfgs/rtmo-m_16xb16-600e_body7-640x640.py:467`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/6c494a0bcb48acc218b1edd3617b8621b35cc3f4/mmdeploy-convert/model_cfgs/rtmo-m_16xb16-600e_body7-640x640.py#L467))
- YOLO26-pose: `point_names` is the constant `COCO_17_LABELS`, in the same order as the ONNX metadata `kpt_names`. `landmark_schema` is `COCO17` and `estimator_type` is `bottom_up`. The exporter does not read `kpt_names` or `kpt_shape` `[17, 3]` from the graph. Compare the list with the graph metadata when you write a new file. (Ultralytics-Exporter [`yolo_sidecar.py:32-33`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L32-L33), [`yolo_sidecar.py:38-56`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L38-L56), [`yolo_sidecar.py:515-528`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L515-L528); `exports/detectors/keypoint_detectors/yolo26/body/yolo26-body-nano_b2_fp32.onnx`, metadata `kpt_names` and `kpt_shape`, untracked, HEAD 2e0280e050fb2bb16bf7f9a1ba89af5f18db67d4)
- YOLO26-pose: write `clamp_keypoints: true`. The upstream predictor clamps each keypoint to the source image after the letterbox inverse. A model whose upstream does not clamp the keypoints omits the field: the default is `false`. (ultralytics [`ultralytics/models/yolo/pose/predict.py:62-64`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/models/yolo/pose/predict.py#L62-L64), [`ultralytics/utils/ops.py:839-845`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L839-L845), [`ultralytics/utils/ops.py:322-326`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L322-L326))
- YOLO26-pose: `skeletons` is one hard-coded skeleton `coco_17` with 16 edges and no upstream key. The Ultralytics `Annotator` skeleton has 19 edges. It adds the eye-eye edge and the two ear-shoulder edges. (Ultralytics-Exporter [`yolo_sidecar.py:58-76`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L58-L76); ultralytics 8.4.184 `utils/plotting.py:351-371`, installed copy in the Ultralytics-Exporter `.venv`)
- MediaPipe landmark models (historical code of Qualcomm-Exporter): `role` is `[keypoint_detector]` and `estimator_type` is `top_down`. `landmark_schema` is `MediaPipe_FaceMesh` or `MediaPipe_Hand`. The one output is `{name: landmarks, semantic: keypoint_coordinates, keypoint_axis: 1, keypoint_count: 468 or 21, shape [B, P, 3]}`. (Qualcomm-Exporter [`qai_sidecar.py:230-262`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L230-L262) (face); `qai_sidecar.py:270-310`, commit a095041a5e9450df18637596fbaf6409f79e9fc6 on no branch (secondary) (hand and face))
- The `point_names` of the MediaPipe models came from constants of the exporter: 21 hand names from `wrist` to `pinky_tip` in landmark index order, and `face_0000` to `face_0467`. The `skeletons` came from the upstream index pairs (`HAND_LANDMARK_CONNECTIONS`, `FACE_LANDMARK_CONNECTIONS`), converted to name pairs, as one skeleton `<family>_skeleton`. (Qualcomm-Exporter `qai_sidecar.py:15-39, 130-180`, commit a095041a5e9450df18637596fbaf6409f79e9fc6 on no branch (secondary) (hand and face); [`qai_sidecar.py:15`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L15), [`qai_sidecar.py:97-137`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L97-L137) (face))
- The hand landmark file of MediaPipe-Exporter lists three outputs: the landmarks (`keypoint_coordinates`), the hand flag (`crop_score`) and the handedness (`binary_class`) ([Crop score and binary class](#crop-score-and-binary-class)). A file that keeps only the landmarks tensor gives a host no presence to gate on. (MediaPipe-Exporter `exports/detectors/keypoint_detectors/mediapipe/hand21/mediapipe-hand21.yaml`, commit 66765a137dc6245b7b53851cb75d040b78f30086 of its branch `v2`, which is local (secondary))
- Hand landmark model of MediaPipe 1.2.2: the hand flag is a `crop_score` output with `min_crop_score: 0.5`, the default of the presence threshold of that graph. Do not take the threshold of another application without a measurement. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/proto/hand_landmarks_detector_graph_options.proto:37`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/proto/hand_landmarks_detector_graph_options.proto#L37), [`tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc:314-319`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L314-L319))
- The hand landmark graph of MediaPipe 1.2.2 divides `z` by the model input width and by the constant 0.4, and its projection step then multiplies `z` by the width of the crop rectangle, as it does for `x`. Write `geometry: 3d` and `depth_unit: pixel`, and do the division by 0.4 in the graph of the file: the host has no rule for a divisor. (google-ai-edge/mediapipe [`calculators/tensor/tensors_to_landmarks_calculator.cc:190-194`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/tensor/tensors_to_landmarks_calculator.cc#L190-L194), [`tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc:73`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L73), [`calculators/util/landmark_projection_calculator.cc:93-96`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/landmark_projection_calculator.cc#L93-L96))
- The handedness of that model is a `binary_class` output. Measure which class is `high` on labelled images that are not mirrored, and do not take it from a label file. The graph of MediaPipe 1.2.2 gives the raw value to its label `Right` and `1` minus that value to its label `Left`, and it keeps the label with the higher score. The sidecar of MediaPipe-Exporter has `high: right` and `low: left`, from a measurement on labelled hands. (google-ai-edge/mediapipe [`calculators/tensor/tensors_to_classification_calculator.cc:188-194`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/tensor/tensors_to_classification_calculator.cc#L188-L194), [`tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc:129-141`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarks_detector_graph.cc#L129-L141); MediaPipe-Exporter ADR-P9D7, at the same commit (secondary))
- The MediaPipe hand landmark model is top-down, but its crop does not come from a detector box. The pipeline builds a rotated ROI from the wrist, index and pinky keypoints of a body pose. `affine_crop` crops that ROI. `crop_policy.border_mode` gives the border of its crop ([Affine crop](../../pre/resize-affine-crop.md#border)). (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))

## Examples

```yaml
keypoint:
  estimator_type: top_down
  geometry: 2d
  landmark_schema: COCO_WholeBody
  point_names:
    - nose
    - left_eye
    - right_eye
    # ...
  derived_points:
    neck: [left_shoulder, right_shoulder]
  skeletons:
    - name: rtmpose_skeleton
      edges:
        - [nose, left_eye]
        - [left_eye, right_eye]
        # ...
    - name: openpose_skeleton
      edges:
        - [nose, neck]
        - [neck, left_shoulder]
        # ...
  decode:
    method: simcc
```
