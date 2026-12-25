---
id: pre.resize.stretch
title: Stretch resize
kind: preprocessor
selectors: [input.resize.method=stretch]
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  forward: skellytracker/core/detectors/processing/pre/resize_stretch.py::stretch
  inverse: skellytracker/core/detectors/processing/pre/resize_stretch.py::inverse_points
external_impl: []
tests:
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_preprocess.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/pre.resize.stretch.yaml
status: {spec: stable, validate: implemented, forward: implemented, inverse: implemented}
---

# Stretch resize

## Fields

[`input.resize`](../common/input.md#inputresize) and [Interpolation](interpolation.md) define `target_size` and `interpolation`. [Letterbox resize](resize-letterbox.md#behaviour) names `[T_h, T_w]`.

## Behaviour

The host resizes the whole source image directly to `target_size`. The x and y scale factors are independent. The host does not preserve the aspect ratio, does not crop and does not pad. The resize is:

```text
dst = resize(src, (T_w, T_h), <interpolation>)
```

`resize` is `cv2.resize` ([Pixel centres](interpolation.md#pixel-centres); [Resize limit](interpolation.md#resize-limit)).

### Inverse

The host applies the inverse as part of [Unprojection](../post/unprojection.md).

| Method | Unprojection (model-input pixels → source pixels) |
|--------|---------------------------------------------------|
| `stretch` | `x_src = x * src_w / T_w`, `y_src = y * src_h / T_h`. |

The positions are on the image plane of `cv2.resize`. The inverse adds no `0.5` offset ([Pixel centres](interpolation.md#pixel-centres)).

## Validation rules

- [ ] `V-pre.resize.stretch-1` Each size must declare `input.resize.target_size`. A `stretch` resize must not declare `pad_value`, `pad_position`, `rounding` or `crop_policy` (skellytracker ADR-90CE).

See also [Input](../common/input.md#validation-rules) and [Sizes and artifacts](../common/sizes-and-artifacts.md#validation-rules).

## Implementer guidance

- The Roboflow-Exporter host implements `stretch`. It resizes a float image to the square target with independent scales `src_h / out_h` and `src_w / out_w`. It does not pad and does not crop. (Roboflow-Exporter [`onnx_runtime/preprocess.py:22-55`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/preprocess.py#L22-L55), [`onnx_runtime/preprocess.py:65-86`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/preprocess.py#L65-L86))
- The OpenMMLab-Exporter host raises an error for each resize method other than `letterbox`. (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:94-96`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L94-L96))
- Upstream rfdetr 1.11.2 resizes each image to `[resolution, resolution]` by default, with `F.resize(..., antialias=False)`. (rfdetr 1.11.2 `detr.py:3020-3023`, installed in the Roboflow-Exporter `.venv`)

## Authoring guidance

- The Roboflow-Exporter README describes the RF-DETR input contract as "load -> RGB -> stretch resize (bilinear, antialias=False) -> HWC to NCHW -> ImageNet normalize". This maps to `input.resize: {method: stretch, interpolation: linear}`. The host divides by 255 before the resize. Thus the sidecar also needs `compute_dtype: float32` ([Interpolation](interpolation.md#authoring-guidance)). (Roboflow-Exporter [`README.md:491-501`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b46b98fa826ffdef46fdfba66c1f8b189a68f8c6/README.md#L491-L501); Roboflow-Exporter [`rf_detr/sidecar.py:251`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L251))
- The `target_size` of each size is `[r, r]`. `r` is the fixed square resolution of the checkpoint: nano 384, small 512, medium 576 and large 704. (Roboflow-Exporter [`README.md:508-513`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b46b98fa826ffdef46fdfba66c1f8b189a68f8c6/README.md#L508-L513); Roboflow-Exporter [`rf_detr/identity.py:76-79`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/identity.py#L76-L79))
