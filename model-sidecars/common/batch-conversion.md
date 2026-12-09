---
id: common.batch_conversion
title: Batch conversion
kind: common
selectors: [batching.batch_conversion]
implemented_by:
  validate: skellytracker/core/model_spec/rules.py::check_sidecar
  load: skellytracker/core/detectors/generic/batch_conversion.py::model_batch_convert  # open_session in skellytracker/core/detectors/generic/session.py does items 1, 2, 3 and 7 of Behaviour at the start of a session. The host keeps no cache of generated artifacts (item 6).
external_impl: []
tests:
  - skellytracker/tests/test_batch_conversion.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/detectors/test_generic_detectors.py
vectors: null
status: {spec: draft, validate: implemented, load: implemented}
---

# Batch conversion

> This section is a draft. Its fields, profiles and rules can change before the section becomes `stable`.

`batching.batch_conversion` names a conversion profile. The profile tells the host how to make a fixed-batch artifact from a native static-batch artifact, for a batch other than `batching.batch`. This section defines each profile. A sidecar does not contain graph node names, rewrite steps or shapes. One profile applies to every size of the family.

`batching`: [Batching](batching.md). `precision_artifacts` and `output_shapes`: [Sizes and artifacts](sizes-and-artifacts.md#sizessizeonnx).

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `profile_id` | string | yes | The name of a profile that this section defines. See [Profiles](#profiles). |

## Profiles

### `static-batch-v1`

The profile changes the batch of a graph that has the batch as a fixed value. `S` is `batching.batch` (skellytracker ADR-JAA4). `T` is the target batch.

Conditions on the source graph:
- Every graph input that is not an initializer has a static dim 0 that equals `S`.
- No tensor uses external data. This applies to the initializers, the sparse initializers, the tensors of the `TENSOR` and `TENSORS` attributes of nodes and the tensors of subgraphs.

Conditions on the request:
- `T` is `1` or larger.

Steps, in this order:
1. `metadata_batch`. If the ONNX metadata has the key `batch` with the value `S`, change the value to `T`. If the metadata key `args` holds a dict with `batch: S`, change it to `T`. If neither key is present, do nothing.
2. `leading_dim`. For each graph input that is not an initializer, each graph output and each `value_info` entry: if dim 0 equals `S`, change it to `T`. Do not change other dims.
3. `int64_shape_first_dim`. For each 1-D `int64` tensor with 2 or more values, in the initializers and in the tensor attributes of nodes: if the first value equals `S`, change it to `T`.

Check, after the steps:
1. The graph passes `onnx.checker.check_model` with `full_check=True`. This runs strict shape inference. The check fails when an inferred shape is different from a stored shape.

Limits:
- The steps do not change a subgraph (`If`, `Loop`, `Scan`) or its tensors. They also do not change the sparse initializers or the tensors of a `TENSORS` attribute.
- The steps do not change a dim or a value that holds the batch in another form.
- The steps also change a dim 0 or a first value that equals `S` but is not the batch. For example, step 3 changes a 1-D shape constant `[S, ...]` in which the first value is a count of channels. When `S` is 3, it also changes a constant in which the first value is the length of an (x, y, score) triple.
- The check finds some of these changes, but not all. The parity check in [Authoring guidance](#authoring-guidance) finds the others.

## Behaviour

1. The host gets a request for batch `T` at size `P` and precision `Q`. If `T` equals `batching.batch` and `sizes.P.onnx.precision_artifacts` has precision `Q`, the host must use that artifact. The host does not convert (skellytracker ADR-JAA4).
2. If the sidecar has no `batching.batch_conversion`, or the host does not support its `profile_id`, the host must use only the native batches.
3. If not, the host can make a generated artifact. The source is `sizes.P.onnx.precision_artifacts.Q` (skellytracker ADR-JAA4). If size `P` has no precision `Q`, the host must not convert. The host must verify the source file as [Sizes and artifacts](sizes-and-artifacts.md#sizessizeonnx) says, before the conversion. If a condition of the profile is not met, the host must not convert. It must report an error for batch `T`.
4. The host must apply the steps of the profile, in order, and then its check. If the check fails, the host must not use the generated artifact.
5. The generated artifact has the runtime contract of the source artifact at batch `T`. Its input shape is `[T] + input.shape[1:]`. Its output shapes are the `output_shapes` of size `P`, with dim 0 changed by step 2 of the profile (skellytracker ADR-JAA4). The generated artifact has no sidecar, no `precision_artifacts` entry and no `sha256`.
6. The host can keep a generated artifact in a cache. This spec does not define its file name. A host that reuses a cached artifact must key it by the source `sha256`, `profile_id` and `T`.
7. This spec has no largest batch. The host must report a failure in conversion, session creation, warmup or inference as an error for batch `T`.

## Validation rules

- [ ] `V-common.batch_conversion-1` If `batching.batch_conversion` is present, it must have `profile_id` and no other key (skellytracker ADR-JAA4).
- [ ] `V-common.batch_conversion-2` `profile_id` must be a profile that this section defines.
- [ ] `V-common.batch_conversion-3` If `batching.batch_conversion` is present, `batching.batch` must be the int `3` (skellytracker ADR-JAA4).

## Implementer guidance

- `model_batch_convert` in `skellytracker/core/detectors/generic/batch_conversion.py` implements `static-batch-v1`. It takes the source ONNX file, `source_batch`, `target_batch` and `profile_id`. It reads no sidecar. It returns the bytes of the generated artifact and writes no file. `open_session` in `skellytracker/core/detectors/generic/session.py` gives it `batching.batch` and `batching.batch_conversion.profile_id` of the loaded sidecar.
- The converter does not read external data. It raises `ValueError` when an initializer, the values or the indices of a sparse initializer, a tensor attribute of a node or a tensor of a subgraph uses external data.
- `static-batch-v1` was measured on the Ultralytics-Exporter yolo26 and yolo26-body nano fp32 exports. The conversions were batch 2 to batch 1 and batch 2 to batch 3. On onnxruntime CPU, the converted outputs equal the native outputs (max abs diff 0.0, seeded random input in [0, 1)). (Measurement 2026-10-28; skellytracker `skellytracker/core/sessions/batch_conversion.py`, onnx 1.22.0, onnxruntime 1.27.0; Ultralytics-Exporter local exports `exports/detectors/object_detectors/yolo26/` and `exports/detectors/keypoint_detectors/yolo26/body/`, made with Ultralytics 8.4.173 and PyTorch 2.12.0, opset 18, not in git)

## Authoring guidance

This guidance gives the method, the inputs and the tolerance of the check (skellytracker ADR-JAA4). The run rules of the tool, the steps V0 to V6, the verdicts and the file layout of input B are in [Batch-conversion check](../model-addition-workflow/batch-conversion-check.md#batch-conversion-check) of the model addition workflow. The rule that tells which batch artifacts to publish is in [Publishing](../model-addition-workflow/validation-and-publishing.md#publishing). This guidance does not state that rule (skellytracker ADR-JAA4).

- `S` is `batching.batch`, and a sidecar with `batching.batch_conversion` has the batch `3` (`V-common.batch_conversion-3`; skellytracker ADR-JAA4). Export each size at the verification batches 1, 2, 3 and 6. Each verification batch other than `S` checks one case. Batch 1 is the b1 fallback form and the smallest batch. Batch 2 is a smaller batch that is not a multiple of `S`. Batch 6 checks the conversion to a larger batch that is a multiple of `S`. It is never published.
- Write `batching.batch_conversion` only when the profile passes the parity check for each verification batch other than `S` (batches 1, 2 and 6), at each size and each precision of the source artifacts.
- The parity check: convert the source artifact to the batch `N` = 1, 2 and 6. Run the converted artifact and the native artifact of batch `N` on the same input A and on the first `N` items of input B. Input A is seeded random data (seed 42): uniform in [0, 1) for a float input, integers in [0, 256) for a uint8 input. Input B holds 6 different preprocessed images of each size, for example the reference image of phase 1 and five other images. Do not copy one image more than once. The outputs must agree within `rtol=atol=1e-3` for fp16 and `1e-5` for fp32.
- Export every precision of the source artifacts at each verification batch. A missing pair blocks the verdict `converts`.
- A family that has no verification export other than batch `S` cannot pass the parity check. Do not write the field for it.
- Check a `dynamic` export at the batches 1, 2 and 3 against the static exports of the same size and precision, and against its own batch 1 runs (the dynamic check).
- Run the check with the `batch` sub-command of `skellytracker/tests/repo_tools/intake_gate.py`:
  `uv run --project ../freemocap/skellytracker --no-sync python -B ../freemocap/skellytracker/skellytracker/tests/repo_tools/intake_gate.py batch --fields <fields file> --out <payload folder>/batch`.
- A host that does not support `static-batch-v1` can run only batch 3 of a b3 sidecar. The b1 form and the `dynamic` form are the fallbacks ([Batch forms](sizes-and-artifacts.md#batch-forms)). A model that cannot export a static graph uses the `dynamic` form. Its intake must state why. [Publishing](../model-addition-workflow/validation-and-publishing.md#publishing) tells when a family can use a fallback (skellytracker ADR-JAA4). The current exporters export static graphs with the batch in constants ([Batching](batching.md#implementer-guidance)), so b3 is the expected case.
- After an fp16 conversion, remove each `graph.value_info` entry. The fp16 converter of onnx runs shape inference and writes `value_info` entries. Some are 1-D shape vectors of length 3. `leading_dim` changes dim 0 of such an entry from 3 to `T`, and the strict shape check V3 of the `batch` sub-command then fails. A runtime infers the shapes again, so the outputs do not change ([OpenMMLab-Exporter ADR-36VX](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/291822d1c0f6e3d7051660632e783cc8374d969a/decisions/entries/36VX-fp16-no-value-info.md)).
- If no profile passes the parity check, do not write the field. To request a new profile, follow the [model addition workflow](../model-addition-workflow/README.md).

## Examples

```yaml
batching:
  batch: 3
  batch_conversion:
    profile_id: static-batch-v1
```
