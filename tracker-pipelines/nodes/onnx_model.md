---
id: node.onnx_model
title: ONNX model node
kind: node
vectors: vectors/node.onnx_model.yaml
status: {spec: draft}
---

# ONNX model node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

An `onnx_model` node runs one ONNX model of the sidecar spec: an object detector, a keypoint model or a model with both roles (skellytracker ADR-9PDQ item 1). It does the preprocessing, the inference and the postprocessing that the sidecar of the model declares, for example the crop, the decode and NMS. A pipeline has no step nodes for these steps (skellytracker ADR-7NY2 item 5). The [sidecar spec](../../model-sidecars/README.md) defines all model processing. This section defines only how the node refers to a model and how the node connects to the graph.

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `key` | `str` |  | required | no | The catalog key of the model, `<model_id>@<source.name>`, with an optional pin `==<version>`. | ADR-7NY2 item 10; ADR-88WQ item 7 |
| `sidecar_sha256` | `str \| None` |  | `null` | no | The SHA-256 of the sidecar file bytes. Required in a shipped or an exported file. | ADR-7NY2 item 10 |
| `size` | `str` |  | required | no | A size key of the `sizes` of the sidecar. | ADR-7NY2 item 10 |
| `precision` | `Optional[Literal['fp32', 'fp16']]` |  | `null` | no | The precision of the artifact. Empty: the host chooses. It takes fp32 on the CPU EP, and when the size has no fp16 artifact. On a GPU EP it takes fp16, but fp32 on an EP or a GPU where it knows a fault of fp16. | ADR-7NY2 item 10; ADR-ZDT1 |
| `execution_provider` | `str \| None` |  | `null` | no | A key of the EP catalog for this node, for example `cuda`, `trt-rtx` or `cpu`. Empty: the EP of the run. | ADR-7NY2 item 12; ADR-9NW0 item 1 |
| `ep_options` | `dict[str, str]` |  | `{}` | no | EP options for this node: option names and values that the EP catalog allows for its EP. Empty: the EP options of the run when the node uses the EP of the run, else none. | ADR-9NW0 item 2 |
| `max_instances` | `int` | >= 1 | `1` | no | The number of instance rows `I` that this node makes (object detector, one-stage model or one-subject model). | ADR-ZYS9 item 1 |
| `object_decode` | `dict[str, Any]` |  | `{}` | no | Changes of the fields of the `object.decode` block of the sidecar. The load checks each name against the sidecar. | ADR-7NY2 item 11; ADR-88WQ item 7 |
| `keypoint_decode` | `dict[Literal['clamp_keypoints', 'min_crop_score'], Union[Annotated[bool, Strict(strict=True)], Annotated[int, Strict(strict=True)], Annotated[float, Strict(strict=True)]]]` |  | `{}` | no | Changes of the fields of the `keypoint.decode` block of the sidecar. It can hold `clamp_keypoints` and `min_crop_score`. | ADR-S1BF; ADR-7HRC |
| `side_from_class` | `dict[Literal['left', 'right'], str] \| None` |  | `null` | no | The class name of the sidecar `keypoint.binary_class` that is the left side, and the one that is the right side. Present: the node sets the `side` of each row. | ADR-7HRC |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `image` | input | `image` |
| `boxes` | input | `boxes` |
| `run_if` | input | `flag` |
| `boxes` | output | `boxes` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

- `run_if` is an optional `flag` input for each role. When it is connected and false, the node does not run, and each output is empty. When it is not connected, the node runs as the other rules give. `run_if` is the only way to stop a detector, because the frame is never empty. The node has no output that tells if it ran: the result of a camera gives `node_ran` ([Outputs](../outputs.md#behaviour) item 8; skellytracker ADR-9HTX item 7).
- `key`, `sidecar_sha256`, `size` and `precision` are the model reference. A config refers to a sidecar and does not copy its content (skellytracker ADR-7NY2 items 3 and 10).
- `key` is the catalog key `<model_id>@<source.name>` of the sidecar. It can pin a version: `<model_id>@<source.name>==<version>`. The catalog key rules of the sidecar spec apply: [Selection](../../model-sidecars/format/file-layout.md#selection) gives the sidecar that the node uses, with `sidecar_sha256` as the hash, and `skellytracker` is reserved for the package root ([Identity](../../model-sidecars/common/identity.md#implementer-guidance); skellytracker ADR-88WQ item 7; [ADR-5HS0](../../decisions/entries/5HS0-channels-and-sidecar-selection.md)).
- `size` is required in a pipeline file, also when the sidecar has one size. The first-size default of the sidecar is for the `detectors` API. A pipeline file names its size, so a run can be repeated.
- `precision` has no fixed default. When `precision` is empty, the host chooses the precision of the node ([ADR-ZDT1](../decisions/entries/ZDT1-the-host-chooses-the-precision-of-a-node-with-no-precision.md); skellytracker ADR-7NY2 item 10):
  - On the CPU EP, the node uses `fp32`.
  - When the size has no `fp16` artifact, the node uses `fp32`.
  - On a GPU EP, the node uses `fp16`. The exception is an EP or a GPU where the host knows a fault of `fp16`, for example a graph that does not start or that gives wrong values. There the node uses `fp32`. The host decides which EPs and which GPUs these are. This spec does not list them.

  Thus the same file can run with `fp16` on one computer and with `fp32` on another. A file that needs one precision gives `precision`. The host then uses that precision, also on an EP or a GPU where it knows a fault.
- `execution_provider` is a key of the EP catalog, for example `cuda`, `trt-rtx` or `cpu`. When it is empty, the node uses the EP of the run. There is no EP policy (skellytracker ADR-7NY2 item 12; skellytracker ADR-9NW0 item 1).
- `ep_options` holds the EP options of the node. The EP catalog lists the allowed names and values of its EP. When it is empty and the node uses the EP of the run, the node uses the EP options of the run (skellytracker ADR-9NW0 item 2).
- `object_decode` holds only the fields of the sidecar block [`object.decode`](../../model-sidecars/post/object/decode.md#objectdecode) that the file changes. The mapping nests as the sidecar block nests, for example `object_decode: {nms: {post_nms_top_k: 1}}`. Each other field keeps the value of the sidecar. The defaults come from the sidecar, because a threshold is tuned to one model and one size (skellytracker ADR-7NY2 item 11). `object_decode` cannot hold `nms.method` (`V-node.onnx_model-3`). In v1, no value changes during a run (item 1).
- `keypoint_decode` holds only the fields of the sidecar block [`keypoint.decode`](../../model-sidecars/post/keypoint/schema.md#keypointdecode) that the file changes. It can hold `clamp_keypoints` and `min_crop_score`. Each other field of that block gives the meaning of the model outputs, and a pipeline file cannot change it. A field that `keypoint_decode` does not hold keeps the value of the sidecar, or the default of the sidecar spec when the sidecar does not have the field. The resolved form of an export does not hold an empty `keypoint_decode`, and it holds `min_crop_score` as a float, as each number param: `0` and `0.0` give the same `pipeline_sha256` ([File](../file.md#behaviour) item 8). No value changes during a run ([ADR-S1BF](../decisions/entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md)).
- `side_from_class` gives the class name of the sidecar [`keypoint.binary_class`](../../model-sidecars/post/keypoint/schema.md#fields) that is the left side, and the class name that is the right side, for example `side_from_class: {left: left, right: right}`. Only a node with this param sets the `side` of its rows ([Behaviour](#behaviour)). The resolved form of an export does not hold the param when the config does not give it ([File](../file.md#behaviour) item 8; [ADR-7HRC](../decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md)).
- `max_instances` is the row count `I` of the outputs of a node that makes instances: an object detector, a model with both roles or a one-subject model. A top-down keypoint model takes its rows from its `boxes` input (skellytracker ADR-ZYS9 item 1).
- The limit of `max_instances` comes from the selection mode of the sidecar, after the changes of `object_decode` (skellytracker ADR-ZYS9 item 7):
  - `selection: nms` with `nms.post_nms_top_k`: `post_nms_top_k`. A change of `post_nms_top_k` in `object_decode` sets the limit.
  - `selection: top_k`: `top_k`.
  - `selection: none`: `max_detections`, or the row count `Q` of the primary output when `max_detections` is absent.
  - `selection: nms` with no `post_nms_top_k`: the row count `Q` of the primary output.
- The limit of `max_instances` of a one-subject model ([Graph](../graph.md#behaviour) item 8) is 1.

## Behaviour

- The `role` of the sidecar decides the ports that the node uses (skellytracker ADR-7NY2 item 5; skellytracker ADR-ZYS9 item 1):

  | Model | `role` | Inputs | Outputs |
  |---|---|---|---|
  | Object detector | `[object_detector]` | `image` | `boxes` |
  | Top-down keypoint model | `[keypoint_detector]`, `keypoint.estimator_type: top_down` | `image`, `boxes` | `keypoints` |
  | One-subject model | `[keypoint_detector]`, `keypoint.estimator_type: bottom_up` | `image` | `keypoints` |
  | One-stage model with both roles | `[object_detector, keypoint_detector]` | `image` | `boxes`, `keypoints` |

- An object detector or a one-stage model gives `max_instances` rows ([Graph](../graph.md#behaviour) item 8). The present rows come first, in descending score order. Padding rows come last. A missing point is NaN with the score 0 ([Decoded keypoints](../../model-sidecars/post/keypoint/schema.md#decoded-keypoints)).
- A one-subject model gives one row for each camera. When the node runs, the row is present, also when each of its points is missing: the model has no value that tells if the subject is in the image. When the node does not run, the row is a padding row. The `instance_score` of a present row is 1.0 ([Graph](../graph.md#behaviour) item 8; [ADR-Z80X](../decisions/entries/Z80X-keypoints-output-and-one-subject-models.md)).
- Each `boxes` row of an object detector or a one-stage model has a `class_index`: the class index that the sidecar decode keeps ([Selection behaviour](../../model-sidecars/post/object/decode.md#selection-behaviour) shared step 1). The output schema gives the `class_names` from [`object.classes`](../../model-sidecars/post/object/decode.md#objectclasses) of the sidecar ([Outputs](../outputs.md#fields)).
- The `boxes` output holds each decoded box with rotation 0 (skellytracker ADR-7NY2 item 8). A top-down keypoint model takes a `boxes` input. One port type thus carries a box from a detector to a keypoint model (skellytracker ADR-2RWC).
- An object detector or a one-stage model sets the `instance_score` of each `boxes` and `keypoints` row: the detection score of the row. A top-down keypoint model copies the `instance_score` of its `boxes` row ([Graph](../graph.md#behaviour) item 8).
- A top-down keypoint model runs once for each present row of its `boxes` input. Row `i` of `keypoints` belongs to row `i` of `boxes`. A row that is not present gives a keypoint row that is not present (skellytracker ADR-ZYS9 item 1).
- **Box with no valid crop.** A present row of `boxes` has no valid crop when [Affine crop](../../model-sidecars/pre/resize-affine-crop.md#behaviour) refuses its ROI: a value of the box is not finite, or the width or the height of the crop is not greater than 0 after the aspect step. The model does not run for that row. Row `i` of `keypoints` is a padding row. The run continues: this is no error and no warning ([ADR-2P5T](../decisions/entries/2P5T-a-box-with-no-valid-crop-gives-a-row-that-is-not-present.md)).
- **Instance that is not present.** The sidecar of a top-down keypoint model can have a crop score. The sidecar decode then tells for each crop if its instance is present ([Crop score and binary class](../../model-sidecars/post/keypoint/schema.md#crop-score-and-binary-class)), with the threshold of the sidecar or of `keypoint_decode`. For a crop whose instance is not present, row `i` of `keypoints` is a padding row: `present` is false, each point is missing and `side` is -1. The row stays at its index. The node does not drop a row and does not change the order of the rows, so row `i` of `keypoints` still belongs to row `i` of `boxes`. The model ran for that row: `node_ran` of the node is true ([Outputs](../outputs.md#behaviour) item 8). This is no error and no warning. The crop score is not the `instance_score` of the row: the `instance_score` stays the score of the instance source ([Graph](../graph.md#behaviour) item 8; [ADR-7HRC](../decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md)).
- **Side.** A top-down keypoint model with the param `side_from_class` sets the `side` of each present row from the class of the instance, which the sidecar decode gives ([Crop score and binary class](../../model-sidecars/post/keypoint/schema.md#crop-score-and-binary-class)): 0 when the class is the name of `left`, and 1 when it is the name of `right`. A present row whose instance has no class has the side -1. Its `keypoints` output is a sided port ([Graph](../graph.md#behaviour) item 8). A node with no `side_from_class` gives -1 for each row and does not read the class output. The side has the meaning of [Graph](../graph.md#behaviour) item 8 for each image, mirrored or not: the node does not change the meaning of a class.
- **Crop.** Only the `onnx_model` node cuts pixels, always from `frame.image` (skellytracker ADR-7NY2 item 8). The steps are in this order:
  1. The glue nodes make the box. The box rules of `boxes_from_points` apply the shift, then the square, then `expand_ratio` ([Boxes from points](boxes_from_points.md#behaviour) step 9).
  2. Right before the warp, the `onnx_model` node applies the padding and the aspect fix of the crop of its sidecar ([Affine crop](../../model-sidecars/pre/resize-affine-crop.md#behaviour): `crop_policy.expand_ratio` and `crop_policy.maintain_aspect_ratio`).

  Two growth factors multiply. For example, a box with `expand_ratio: 1.2` and a sidecar `crop_policy.expand_ratio` of 1.25 give a crop 1.5 times the size of the points box.
- **Rotated box.** The sidecar crop takes each box as its ROI, with its rotation ([Affine crop](../../model-sidecars/pre/resize-affine-crop.md#behaviour)). A detector box has rotation 0.
- **Batch.** A top-down keypoint model batches its crops: k × the camera count × the `I` of the instance source of its `boxes` input ([Running](../running.md#behaviour) item 4).
- NMS is a part of the postprocessing of the model. The sidecar section [`post.object.selection.nms`](../../model-sidecars/post/object/selection-nms.md#behaviour) defines it (skellytracker ADR-7NY2 item 9).
- The timing spans are `preprocess`, `inference` and `postprocess` (skellytracker ADR-Q59W item 1; skellytracker ADR-9PDQ item 3).

## Validation rules

- [ ] `V-node.onnx_model-1` When `sidecar_sha256` is present, a sidecar of `key` must have file bytes with that SHA-256, in a version of the pin of `key` when `key` has one ([Selection](../../model-sidecars/format/file-layout.md#selection) step 1). The error message must name the hash and each version of `key` that the host found (skellytracker ADR-T0C1 item 7; [ADR-5HS0](../../decisions/entries/5HS0-channels-and-sidecar-selection.md)).
- [ ] `V-node.onnx_model-2` The `role` of the model must match its use. A node with a `boxes` input must be a keypoint model with the [`keypoint.estimator_type`](../../model-sidecars/post/keypoint/schema.md#fields) `top_down` (skellytracker ADR-KY2J). A top-down keypoint model must have a `boxes` input. A `bottom_up` keypoint model and an object detector must not have a `boxes` input. Each output port of the node that the graph uses must be an output of the role ([Behaviour](#behaviour)).
- [ ] `V-node.onnx_model-3` Each name in `object_decode` must be a field that the sidecar spec allows in the `object.decode` block of that sidecar. Its value must have the type and the range of that field. `object_decode` must not hold `nms.method`: the method of the NMS selection is a fact of the model, and only the sidecar gives it ([ADR-D62T](../decisions/entries/D62T-object-decode-cannot-change-the-nms-method.md)).
- [ ] `V-node.onnx_model-4` `size` must be a size key of the `sizes` of the sidecar. When `precision` is present, `sizes.<size>.onnx.precision_artifacts` must have that precision.
- [ ] `V-node.onnx_model-5` `max_instances` must not be more than the limit of the model ([Fields](#fields)).
- [ ] `V-node.onnx_model-6` The input `run_if` must name a port of the type `flag` (skellytracker ADR-9HTX item 7).
- [ ] `V-node.onnx_model-7` Each name in `keypoint_decode` must be `clamp_keypoints` or `min_crop_score`. The value of `clamp_keypoints` must be `true` or `false`. A number or a text is not a boolean. The value of `min_crop_score` must be a number. A boolean or a text is not a number. `min_crop_score` is valid only when the sidecar has an output with the semantic `crop_score`. When `keypoint_decode` is not empty, the `role` of the sidecar must include `keypoint_detector`. With the value of `keypoint_decode`, the sidecar must obey [`V-post.keypoint.schema-13`](../../model-sidecars/post/keypoint/schema.md#validation-rules) and the range of [`V-post.keypoint.schema-15`](../../model-sidecars/post/keypoint/schema.md#validation-rules) of the sidecar spec ([ADR-S1BF](../decisions/entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md); [ADR-7HRC](../decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md)).
- [ ] `V-node.onnx_model-8` `side_from_class` must have exactly the keys `left` and `right`, with two different class names. The node must be a top-down keypoint model whose sidecar has an output with the semantic `binary_class`. The two class names must be the two names of `keypoint.binary_class` of that sidecar ([ADR-7HRC](../decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md)).

## Implementer guidance

- The host runs one NMS implementation (skellytracker ADR-7NY2 item 9). The sidecar section [`post.object.selection.nms`](../../model-sidecars/post/object/selection-nms.md#behaviour) gives its steps.
- A shipped or an exported pipeline file must have `sidecar_sha256` (skellytracker ADR-7NY2 item 10). For a hand-written file with no `sidecar_sha256`, the loader logs the hash that it resolves.
- The host does the checks of this section at load, because they need the sidecar. The reference model does not do them, except the `nms.method` of `V-node.onnx_model-3`, `V-node.onnx_model-6`, the name, the value type and the range of `V-node.onnx_model-7`, and the keys and the two different names of `V-node.onnx_model-8` (`tracker-pipelines/reference/pipeline_config.py`). The vector file `tracker-pipelines/vectors/node.onnx_model.yaml` holds load cases for these parts. No vector case holds a part that needs a sidecar or a run: the sidecar parts of the rules of this section, the padding row of a crop whose instance is not present, the row of a one-subject model, and the `side` of a row from its class ([ADR-7HRC](../decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md)). A host tests each of them.
- For a crop whose instance is not present, write the padding row at the index of the crop. Do not move a later row up. A host that drops the row pairs a hand with the box of another hand in each later node.
- The runtime builds each ONNX session with `eps.build_session()` (skellytracker ADR-V7GZ item 5). The session runs on the requested EP, or the start of the run fails before frame 0 (skellytracker ADR-9NW0 item 4). When a session has nodes on the CPU EP, the run gives the warning `ep_partial_placement` (skellytracker ADR-V7GZ item 6; skellytracker ADR-9NW0 item 5).
- In one run, nodes with the same artifact `sha256`, batch, EP key, EP options and device share one inference session. No session is shared between runs. The file says nothing about it (skellytracker ADR-ZYS9 item 6).
- The NMS of the node runs in NumPy on the CPU, on the model outputs in host memory. The node builds no ONNX `NonMaxSuppression` session (skellytracker ADR-8F6E).
- On `cuda` and `trt-rtx`, the node runs its preprocess as a graph in its own session, and binds the output of the graph to the model input in GPU memory. When the graph refuses the combination of the node, a graph session does not build or the node has sessions for 4 sets of frame sizes, the node uses the CPU preprocess. The run then gives the warning `preprocessed_on_cpu`. The run parameter preprocess place changes this. With `cpu`, the node uses the CPU preprocess on each EP, with no warning. With `gpu`, the node uses the graph on each EP that has the wiring for it: `cuda`, `trt-rtx` and `directml`. On an EP with no wiring, it uses the CPU preprocess, and the run gives the warning `preprocessed_on_cpu` with the reason `ep_not_wired` ([Running](../running.md#behaviour) items 8 and 14 and [Implementer guidance](../running.md#implementer-guidance); skellytracker ADR-W4NW).

## Authoring guidance

- Write only the params that the file changes (skellytracker ADR-7NY2 item 11).
- For a hand landmark model after a palm detector, write `side_from_class: {left: left, right: right}` when the sidecar has `binary_class: {high: right, low: left}` and the images are not mirrored. Without the param, an `associate` node with a side vote and the output `hands` refuse the port (`V-node.associate-2`; `V-pipeline.outputs-4`).
- To keep the position that a model gives outside the image, set `keypoint_decode: {clamp_keypoints: false}` on the node of a sidecar that has `clamp_keypoints: true` ([Decoded keypoints](../../model-sidecars/post/keypoint/schema.md#decoded-keypoints); [ADR-S1BF](../decisions/entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md)).
- To keep only the best detection of a single-person pipeline, set `object_decode.nms.post_nms_top_k` to 1. The built-in `yolox-rtmw-wholebody` does this (skellytracker ADR-V7GZ item 3).

- The built-in [`yolox-rtmw-wholebody`](../examples/yolox-rtmw-wholebody.pipeline.yaml) follows the box behaviour of the skellytracker branch `sfn26`, with the early redetect of the commit 03b9c1dc (skellytracker ADR-RA0E):
  - The detector runs on the first frame, then at the latest 150 frames after the last detection request ([Redetect trigger](redetect_trigger.md#behaviour)). It also runs on the frame after a frame with no box (the check `box_missing`), and after a frame with no point of score 0.4 or more or with such points on one line (the check `bbox_area_collapse` with `min_area_ratio: 0.0` and `min_score: 0.4`). The trigger is separate for each camera: one camera does not make the other cameras redetect.
  - On each other frame, the box is the box around the points of the previous frame with a score greater than 0.4, multiplied by 1.21, with three size floors: 0.995 of the previous crop, 0.5 of the last box of the detector and 80 pixels ([Boxes from points](boxes_from_points.md#behaviour) step 10).
  - A One Euro filter smooths the box on each frame, with `min_cutoff` 3.0, `beta` 0.02, `d_cutoff` 1.0 and `reset_after_ms` 500 ([Smooth boxes](smooth_boxes.md#behaviour) steps 5 and 6). On a frame with no box, the keypoint model does not run.
  - The output `boxes` is the smoothed crop box, as `xyxy`. The pipeline does not clip it. A caller that draws it clips it to whole pixels, with `image_width` and `image_height` of the result ([Outputs](../outputs.md#fields); skellytracker ADR-9HTX item 16).
  - The pipeline sets no low-score point to NaN: the output `wholebody` holds each decoded point with its score. A caller applies its own score threshold. The crop takes its margin from the full frame ([Behaviour](#behaviour), Crop).

## Examples

A person detector and a top-down keypoint model. The built-in `yolox-rtmw-wholebody` has these two models, and it adds the nodes that carry and smooth the person box (skellytracker ADR-RA0E item 1). The models are the sidecar examples [`yolox-person.yaml`](../../model-sidecars/examples/detectors/object_detectors/yolox-person/yolox-person.yaml) and [`rtmw-wholebody133.yaml`](../../model-sidecars/examples/detectors/keypoint_detectors/rtmw/wholebody133/rtmw-wholebody133.yaml).

```yaml
nodes:
  - id: person
    type: onnx_model
    inputs: {image: frame.image}
    params:
      key: yolox-person@openmmlab-exporter
      size: m
      object_decode: {nms: {post_nms_top_k: 1}}
  - id: wholebody
    type: onnx_model
    inputs: {image: frame.image, boxes: person.boxes}
    params:
      key: rtmw-wholebody133@openmmlab-exporter
      size: l-256
      precision: fp32
```
