---
id: post.object.selection.top_k
title: "Selection: top-k"
kind: postprocessor
selectors:
  - object.decode.selection=top_k
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  decode: skellytracker/core/detectors/processing/post/object_selection_top_k.py::decode_top_k
external_impl: []
tests:
  - skellytracker/tests/detectors/test_generic_detectors.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/post.object.selection.top_k.yaml
status: {spec: stable, validate: implemented, decode: implemented}
---

# Selection: top-k

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `class_logits_output` | string | conditional | The name of the `class_logits` output. Required for `selection: top_k`. Invalid in all other cases. |
| `score_activation` | enum | no | The value is `none` (default) or `sigmoid`. The host applies it to `class_logits` before selection. |
| `top_k` | int | conditional | The number of (row, class) pairs to select. Required for `selection: top_k`. |

These are fields of [`object.decode`](decode.md#objectdecode). That section defines the other `object.decode` fields. [Detection output semantics](outputs.md#detection-output-semantics) defines `B`, `Q` and `C`.

## Behaviour

Score comparisons and tie-breaking: [Selection behaviour](decode.md#selection-behaviour).

**`selection: top_k`** — the model gives class logits for each row. The host takes a global top-k of the (row, class) pairs (for example RF-DETR).

1. Compute `p = score_activation(class_logits)` in float32. `sigmoid` is `1 / (1 + exp(-x))` on the float32 value of each logit (skellytracker ADR-XXZ8 item 3). Move `class_axis` to the last position. Then `p` is `[Q, C]`.
2. Flatten in row-major order with `flat = row * C + class`.
3. Sort the entries by score in descending order with a stable sort. Take the first `min(top_k, Q * C)` entries.
4. Compute `row = flat // C` and `class = flat % C`. Gather `boxes[row]`. The score is `p[row, class]`.
5. Do shared step 1 (class filter) of [Selection behaviour](decode.md#selection-behaviour) on `class`. The final count can then be below `top_k`.
6. Do the shared steps 2 to 5 (box conversion, unprojection, clamp and size filter).
7. Do shared step 6 (score threshold). Do not run NMS. Several selected pairs can share one row (one box, several classes). The spec allows this.

## Validation rules

### Object (`object_detector`)

- [ ] `V-post.object.selection.top_k-1` A sidecar with `selection: top_k` must have a `boxes` primary output, `class_logits_output` and a positive integer `top_k`. It must not have `nms`, `max_detections`, `scores_output` or `score_field`.

See also [Object decode](decode.md#validation-rules).

## Implementer guidance

- The decoder of Roboflow-Exporter matches the steps 1 to 4 and 7. It applies the sigmoid to the logits `[Q, C]`. The function `_select_topk_multiclass` flattens the scores in row-major order and sorts with `np.lexsort((flat_index, -score))`: descending score, ties by ascending flat index. It takes the first `min(num_select, Q * C)` entries and computes `row = idx // C` and `class = idx % C`. Then it applies `score > threshold` and runs no NMS. One query can give several records (the same box with different classes). (Roboflow-Exporter [`rf_detr/coco_format.py:40-64`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/coco_format.py#L40-L64), [`rf_detr/coco_format.py:122-127`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/coco_format.py#L122-L127) and [`onnx_runtime/convert_rf_detr_coco.py:40-66`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/onnx_runtime/convert_rf_detr_coco.py#L40-L66))
- The decoders of Roboflow-Exporter also convert cxcywh boxes to xyxy, scale them with the original image size and clip them (the box part of step 6). They do not apply the class filter of step 5. (Roboflow-Exporter [`rf_detr/coco_format.py:130-146`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/coco_format.py#L130-L146); [known open items](../../../exporter-guide/sidecars/known-open-items.md#known-open-items-for-the-exporter-overhaul))
- The 100 detections for each image in the RF-DETR accuracy runs come from the evaluator cap (`max_dets` 100) after the 300-pair top-k. The cap is not a sidecar field and it is not part of the selection. (Roboflow-Exporter [`rf_detr/ACCURACY_CONTRACT.md:57-64`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/rf_detr/ACCURACY_CONTRACT.md#L57-L64) and [`rf_detr/model_report.py:206-215`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/rf_detr/model_report.py#L206-L215))
- RF-DETR graph parity (nano, batch 1, COCO val2017, 5,000 images, ONNX Runtime CUDA provider, threshold 0.0, `num_select` 300, `max_dets` 100): PyTorch AP 0.480397 and AP50 0.671185. The fp32 ONNX gives AP 0.480287 and AP50 0.671145 (delta AP -0.00011). The fp16 ONNX gives AP 0.48023 (delta AP -0.000167). All passes use the same preprocessing, so the numbers show graph parity under that preprocessing. (Roboflow-Exporter `exports/detectors/object_detectors/rfdetr/rfdetr-nano_b1_fp32.onnx.model.report.json` and `rfdetr-nano_b1_fp16.onnx.model.report.json`, fields `scoring.accuracy.passes[*].metrics.values.ap` and `scoring.accuracy.comparisons[0].deltas`, untracked, HEAD c64fd2a32a51e29cdbf9b1b31473c8e441839d07; [`rf_detr/ACCURACY_CONTRACT.md:31-38`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/rf_detr/ACCURACY_CONTRACT.md#L31-L38))

- A float32 `exp` is not correctly rounded, and its last bits differ between libraries and devices. Against `1 / (1 + exp(-x))` computed in float64 and rounded to float32, the sigmoid differs by at most 2 float32 steps (ulps) on torch CPU, 3 on torch CUDA and 3 on a NumPy float32 formula. Near a threshold, this keeps or drops a different score: 2, 3 and 3 of 80,008 logits around 8 thresholds from 0.01 to 0.9. Upstream rfdetr 1.11.2 computes a torch float32 sigmoid. (`decisions/scripts/sigmoid_precision_probe.py`, torch 2.14.1+cu130, NumPy 2.5.4, ONNX Runtime 1.31.0; rfdetr 1.11.2 `models/postprocess.py:133`, installed in the Roboflow-Exporter `.venv`; skellytracker ADR-XXZ8)

## Authoring guidance

- RF-DETR: `selection: top_k` and `top_k: 300` come from `num_select` (300 queries x 91 logits = 27,300 candidate pairs). `boxes_output: dets` and `class_logits_output: labels` come from the identity outputs. The sidecar writes no `max_detections`, no `nms`, no `scores_output` and no `score_field`. (Roboflow-Exporter [`rf_detr/sidecar.py:271-278`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L271-L278), [`rf_detr/identity.py:13`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/identity.py#L13), [`rf_detr/identity.py:27-28`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/identity.py#L27-L28) and [`tests/test_sidecar.py:160-170`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/tests/test_sidecar.py#L160-L170))
- A TopK node inside the graph is not `selection: top_k`. The YOLO26 graph has 2 TopK nodes and 3 GatherElements nodes (nano b2 detector, from `Detect.get_topk_index`). It picks the 300 rows inside the graph, so its host selection is `none`. (Ultralytics-Exporter `exports/detectors/object_detectors/yolo26/yolo26-nano_b2_fp32.onnx`, untracked, HEAD 2e0280e050fb2bb16bf7f9a1ba89af5f18db67d4; ultralytics 8.4.184 `nn/modules/head.py:266-288`, installed copy in the Ultralytics-Exporter `.venv`; [`yolo_sidecar.py:467-478`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L467-L478))
