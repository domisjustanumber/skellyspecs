---
id: pre.resize.letterbox
title: Letterbox resize
kind: preprocessor
selectors: [input.resize.method=letterbox]
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  forward: skellytracker/core/detectors/processing/pre/resize_letterbox.py::letterbox
  inverse: skellytracker/core/detectors/processing/pre/resize_letterbox.py::inverse_points
external_impl:
  - OpenMMLab-Exporter: onnx_runtime/preprocess.py::letterbox
  - OpenMMLab-Exporter: onnx_runtime/unprojection.py::inverse_points
tests:
  - skellytracker/tests/test_image_preprocessing.py
  - skellytracker/tests/test_object_detection_decode.py
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_preprocess.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/pre.resize.letterbox.yaml
status: {spec: stable, validate: implemented, forward: implemented, inverse: implemented}
---

# Letterbox resize

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `pad_position` | enum | `letterbox`: yes | The value is `top_left` or `center`. It sets where the resized image sits on the padded canvas. This field applies to `letterbox` only. |
| `rounding` | enum | `letterbox`: yes | The value sets how to round the resized width and height. `half_even` is Python `round`. `half_up` is `floor(x + 0.5)`. This field applies to `letterbox` only. |

[`input.resize`](../common/input.md#inputresize) and [Interpolation](interpolation.md) define `target_size`, `pad_value` and `interpolation`.

## Behaviour

The host resizes the whole source image with a single scale factor and pads it to `target_size` `[T_h, T_w]`:

```text
s    = min(T_w / src_w, T_h / src_h)
n_w  = max(1, R(src_w * s))         # R = resize.rounding
n_h  = max(1, R(src_h * s))
dst  = full((T_h, T_w, 3), pad_value)
left, top = (0, 0)                                          # pad_position: top_left
left, top = (floor((T_w - n_w) / 2), floor((T_h - n_h) / 2))  # pad_position: center
dst[top:top+n_h, left:left+n_w] = resize(src, (n_w, n_h), <interpolation>)
```

`resize` is `cv2.resize` ([Pixel centres](interpolation.md#pixel-centres); [Resize limit](interpolation.md#resize-limit)). If the position is `center`, any odd remainder goes to the right and the bottom. The pair `half_even` and `center` matches Ultralytics `LetterBox`. The pair `half_up` and `top_left` matches mmdet `Resize(keep_ratio=True)` + `Pad(size=…)` for a square target. For a target that is not square, mmdet compares the long edge of the image with the long edge of the target, so the scale can be different.

### Inverse

The host applies the inverse as part of [Unprojection](../post/unprojection.md).

| Method | Unprojection (model-input pixels → source pixels) |
|--------|---------------------------------------------------|
| `letterbox` | `x_src = (x - left) * src_w / n_w`, `y_src = (y - top) * src_h / n_h` — the exact inverse of the resize, using the rounded `n_w`/`n_h` and the pad offsets from the letterbox algorithm. |

The positions are on the image plane of `cv2.resize`. The inverse adds no `0.5` offset ([Pixel centres](interpolation.md#pixel-centres)).

## Validation rules

- [ ] `V-pre.resize.letterbox-1` A `letterbox` resize must declare `pad_position` (`top_left` or `center`) and `rounding` (`half_even` or `half_up`) (skellytracker ADR-0QKK). Each size must declare `input.resize.target_size`. The resize must not declare `crop_policy` (skellytracker ADR-90CE).

See also [Input](../common/input.md#validation-rules) and [Sizes and artifacts](../common/sizes-and-artifacts.md#validation-rules).

## Implementer guidance

- The OpenMMLab-Exporter host rounds the scaled size as `max(1, R(x))`. `R` is `floor(x + 0.5)` for `half_up` and Python `round` for `half_even`. (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:77-83`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L77-L83), [`onnx_runtime/preprocess.py:99-102`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L99-L102))
- The same host fills the canvas with `pad_value`. It pastes the image at `(0, 0)` for `top_left` and at `((T_w - n_w) // 2, (T_h - n_h) // 2)` for `center`. It resizes with `cv2.resize`. (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:103-116`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L103-L116))
- Test with `top_left` and `half_up`: an image 501 wide and 333 high, with target 640x640, gives a resized image 640 wide and 425 high (333 x 640 / 501 = 425.38). The rows from 425 down hold 114. (OpenMMLab-Exporter [`tests/test_onnx_runtime.py:397-404`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/adb332ce066323cc3d912b1a8250ee9b88eb3548/tests/test_onnx_runtime.py#L397-L404))
- Test with `center`: an image 200 wide and 100 high, with target 64x64, gives `left` 0 and `top` 16. (OpenMMLab-Exporter [`tests/test_onnx_runtime.py:429-432`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/adb332ce066323cc3d912b1a8250ee9b88eb3548/tests/test_onnx_runtime.py#L429-L432))
- Test of two copies of the preprocessing: the adapter copy and the runtime copy give bit-identical float32 tensors and equal `(left, top, new_w, new_h)` for six image sizes at targets 320 and 640. (OpenMMLab-Exporter [`tests/test_rtmdet_person.py:271-285`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/ba0c0876b58650ed472559f1a77780e5da13d370/tests/test_rtmdet_person.py#L271-L285))
- Ultralytics `LetterBox` is `half_even` with `center`. It computes `n = max(round(src * r), 1)` with Python `round`. A source 1280 wide and 853 high, with target 640, gives `n_h` 426. `half_up` gives 427. (ultralytics 8.4.184 `data/augment.py:1792-1798`, installed in the Ultralytics-Exporter `.venv`)
- The same code pads with `top = round(dh - 0.1)` and `bottom = round(dh + 0.1)`, where `dh = (T - n) / 2`. This gives `floor((T - n) / 2)` at the top and the left. The odd remainder goes to the bottom and the right. A loop over the remainders 0 to 640 found no difference from the `center` rule of this section. (ultralytics 8.4.184 `data/augment.py:1807-1812`, installed in the Ultralytics-Exporter `.venv`)
- Apply the declared `rounding`. For `half_even` and `half_up`, do not cut the scaled size with `int()` or `floor`. Float error can drop one pixel on the limiting side. Qualcomm-Exporter uses `n = max(1, int(src * s))`. With target 128, 84,828 of the 811,801 source sizes from 100 to 1000 give a limiting side of 127. For example, a source 100 wide and 103 high gives 124x127. `half_up` and `half_even` give 128 for the limiting side in all of these cases. The repo does not record the calculation. An upstream that cuts the size is neither `half_even` nor `half_up`. Do not map it to one of them. Its intake row is a `near-miss`. (Qualcomm-Exporter [`qai_datasets.py:157-162`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_datasets.py#L157-L162))
- The old `letterbox_preprocess` function of skellytracker also cuts the size with `int()`. See the item "Letterbox rounding" of M8 in the implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker). The spec processing function `round_size` applies the declared `rounding`. It does not cut the size. (skellytracker `skellytracker/core/detectors/processing/pre/resize_letterbox.py` (`round_size`, `letterbox_geometry`); the old `skellytracker/core/detectors/processing/image_preprocessing.py` (`letterbox_preprocess`))

## Authoring guidance

- The mmdet `test_pipeline` has `Resize(scale=(S, S), keep_ratio=True)` and `Pad(size=(S, S), pad_val=dict(img=(114, 114, 114)))`. This maps to `method: letterbox`, `pad_position: top_left`, `rounding: half_up`, `pad_value: 114` and `target_size: [S, S]`. The exporter also writes `interpolation: linear`. (OpenMMLab-Exporter [`mmdeploy-convert/model_cfgs/rtmdet_nano_320-8xb32_coco-person.py:81-85`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/f29d9bba71d3669bfdab98597069151d42d1f5ff/mmdeploy-convert/model_cfgs/rtmdet_nano_320-8xb32_coco-person.py#L81-L85); OpenMMLab-Exporter [`onnx_runtime/preprocess.py:28-35`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L28-L35))
- mmdet rounds the resized size with `int(x + 0.5)`. This is `half_up`. (OpenMMLab-Exporter [`notes/decisions/0009-detector-output-layout-and-decode.md:52-57`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/0009-detector-output-layout-and-decode.md#L52-L57))
- The RTMDet-person nano config is an adapted copy. It is not a byte copy of the mmpose v1.3.2 config. The medium config inherits `mmdet::rtmdet/rtmdet_m_8xb32-300e_coco.py`, which is not in the repo. The medium values rest on OpenMMLab-Exporter ADR-0009 and on AP parity. (OpenMMLab-Exporter [`mmdeploy-convert/CONFIG_SOURCES.md:22`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/491c17b43c0f2011dfd386ab5c6345ef0f850ada/mmdeploy-convert/CONFIG_SOURCES.md#L22), [`mmdeploy-convert/CONFIG_SOURCES.md:33-34`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/491c17b43c0f2011dfd386ab5c6345ef0f850ada/mmdeploy-convert/CONFIG_SOURCES.md#L33-L34); OpenMMLab-Exporter [`mmdeploy-convert/model_cfgs/rtmdet_m_640-8xb32_coco-person.py:1`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/491c17b43c0f2011dfd386ab5c6345ef0f850ada/mmdeploy-convert/model_cfgs/rtmdet_m_640-8xb32_coco-person.py#L1); OpenMMLab-Exporter [`notes/decisions/0035-published-artifact-reuse-and-p8-reexport.md:41-48`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/c85abf7da34d1e4da7c129f3382173f7153f60fa/notes/decisions/0035-published-artifact-reuse-and-p8-reexport.md#L41-L48))
- Do not copy the resize from the mmdeploy `pipeline.json`. It describes the mmdeploy SDK runtime, which stretches. It does not describe the mmdet test pipeline. On `rtmdet-tiny` with 500 val images, the letterbox gives AP 0.449 and the stretch gives AP 0.437. (OpenMMLab-Exporter [`notes/decisions/0009-detector-output-layout-and-decode.md:52-62`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/0009-detector-output-layout-and-decode.md#L52-L62))
- The Ultralytics `LetterBox` arguments map as follows. `new_shape=(640, 640)` is `target_size`. `padding_value=114` is `pad_value: 114`. `interpolation=cv2.INTER_LINEAR` is `linear`. `center=True` is `pad_position: center`. Python `round` is `rounding: half_even`. (ultralytics 8.4.184 `data/augment.py:1702-1736, 1798`, installed in the Ultralytics-Exporter `.venv`)
- Ultralytics parity numbers compare different canvases. `Model.val` sets `rect=True` for the PyTorch baseline. The validator sets `rect=False` for a static ONNX model. `predict` uses `LetterBox` with `auto=False` for a non-dynamic ONNX model. No ablation separates this difference from the detector AP gap of 0.0045 to 0.0087 (box AP at batch 2, PyTorch against fp32 ONNX). (ultralytics 8.4.184 `engine/model.py:639`, `engine/validator.py:232-233`, `engine/predictor.py:233-243`, installed in the Ultralytics-Exporter `.venv`; Ultralytics-Exporter [`yolo_validation.py:170`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_validation.py#L170), [`yolo_validation.py:271`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_validation.py#L271); Ultralytics-Exporter `exports/detectors/object_detectors/yolo26/yolo26-*_b2_fp32.report.json`, fields `performance.pytorch.ap` and `performance.converted.ap`, untracked output)
- The Ultralytics validation loader resizes the long side to 640 before `LetterBox` runs. It uses `cv2.INTER_LINEAR` and `math.ceil` sizes. A validator AP number thus includes a resize step that the sidecar does not describe. State which upstream path a parity proof compares with. (ultralytics 8.4.184 `data/base.py:296-309, 454-458`, installed in the Ultralytics-Exporter `.venv`)
- The `resize_pad` function of `qai_hub_models`, used by the MediaPipe person detector, centres the image and pads with 0. It resizes with torch `interpolate(mode="bilinear")` and cuts the scaled size with `math.floor`. The `rounding` field has no value for `floor`. The [model intake](../templates/model-intake.md#verdicts) gives an upstream `floor` as its example of a `near-miss`. (qai_hub_models 0.64.0 `utils/image_processing.py:262-360`, installed in the Qualcomm-Exporter `.venv`; Qualcomm-Exporter [`qai_datasets.py:152-167`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_datasets.py#L152-L167))
- The upstream inverse of `resize_pad` subtracts the pad and divides by the unrounded scale. The inverse of this section uses the rounded `n_w` and `n_h`. See [Unprojection](../post/unprojection.md). (qai_hub_models 0.64.0 `utils/image_processing.py:499-538`, installed in the Qualcomm-Exporter `.venv`)
