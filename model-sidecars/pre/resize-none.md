---
id: pre.resize.none
title: No resize
kind: preprocessor
selectors: [input.resize.method=none]
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  forward: skellytracker/core/detectors/processing/pre/preprocess.py::resize_image
  inverse: skellytracker/core/detectors/processing/post/unprojection.py::resize_inverse
external_impl: []
tests:
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_preprocess.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/pre.resize.none.yaml
status: {spec: stable, validate: implemented, forward: implemented, inverse: implemented}
---

# No resize

## Fields

[`input.resize`](../common/input.md#inputresize) defines `target_size`.

## Behaviour

The model takes the source image directly. The host applies no letterbox and no affine crop. The sidecar omits `target_size`. The host passes the source image unchanged.

The spatial dimensions of the size's `input.shape` are concrete. They declare the exact resolution that the model expects. The caller supplies frames at that size.

### Inverse

The host applies the inverse as part of [Unprojection](../post/unprojection.md).

| Method | Unprojection (model-input pixels → source pixels) |
|--------|---------------------------------------------------|
| `none` | Identity. |

## Validation rules

- [ ] `V-pre.resize.none-1` Each size must omit `input.resize.target_size`. A `none` resize must not declare `pad_value`, `pad_position`, `rounding`, `crop_policy` or `compute_dtype` (skellytracker ADR-90CE; [ADR-PHJ3](../decisions/entries/PHJ3-resize-compute-dtype.md)).

See also [Input](../common/input.md#validation-rules) and [Sizes and artifacts](../common/sizes-and-artifacts.md#validation-rules).

## Implementer guidance

No exporter evidence yet.

## Authoring guidance

No exporter evidence yet.
