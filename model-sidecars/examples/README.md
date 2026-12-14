# Reference examples

Revision: [Changes in this revision](../changelog.md#changes-in-this-revision).

Each example is a byte copy of a sidecar that an exporter wrote for this revision
([Reference examples](../model-addition-workflow/reference-examples.md)). The provenance of each
example is in [`inventory.yaml`](../inventory.yaml). Each example is of spec 2.0.0
(skellytracker ADR-6GE2). An example with the `schema_version` value `"2.0.0"` waits for a re-export
with `"2.0.0-alpha.1"` ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md); [open work](../../decisions/open-work.md)). Each
example has the top-level
[`source`](../common/identity.md#fields), the real `sha256` of each artifact, the
[`license`](../common/license.md) block and the batch `3` with `batching.batch_conversion`
([Batching](../common/batching.md)). A user ruling removed the examples that get no rebuild. Their
headings stay, because other files link them
(skellytracker ADR-YS4C).

## YOLO26 detector (Ultralytics-Exporter; NMS-free, graph-final rows)

Removed by the content commit of [ADR-NBG2](../decisions/entries/NBG2-license-and-training-data-without-the-deferred-examples.md). A user ruling gives this example no rebuild (skellytracker ADR-YS4C). Git history keeps the file.

## YOLO26 pose (Ultralytics-Exporter; bottom-up, packed keypoints)

Removed by the content commit of [ADR-NBG2](../decisions/entries/NBG2-license-and-training-data-without-the-deferred-examples.md). A user ruling gives this example no rebuild (skellytracker ADR-YS4C). Git history keeps the file.

## RTMDet person (OpenMMLab-Exporter; NMS-free outputs, host NMS)

Removed by the content commit of [ADR-NBG2](../decisions/entries/NBG2-license-and-training-data-without-the-deferred-examples.md). A user ruling gives this example no rebuild (skellytracker ADR-YS4C). Git history keeps the file.

## YOLOX person (OpenMMLab-Exporter; NMS-free outputs, host NMS)

The mmdet test pipeline letterboxes into the top-left corner with half-up rounding and pad 114. YOLOX takes raw BGR pixels, so the input is `normalization: none` with `color_format: bgr`. The graph ends before NMS. It emits the decoded `xyxy` box in model-input pixels and the person score of each candidate. The host applies the NMS of the family (score > 0.01, IoU 0.65). The example has one size, `m`, with `640x640` input. The family-level outputs give no shape. The `onnx.output_shapes` of the size give the candidate count.

Sidecar: [`yolox-person.yaml`](detectors/object_detectors/yolox-person/yolox-person.yaml).

## RTMW WholeBody (OpenMMLab-Exporter; top-down pose)

mmpose `input_size` is `(width, height)`. The example has three sizes: `m` and `l-256` with `[N, 3, 256, 192]` input, and `l-384` with `[N, 3, 384, 288]` input. The model consumes RGB (`bgr_to_rgb=True`) normalized with ImageNet statistics, so the input is `normalization: imagenet` with `color_format: rgb` (skellytracker ADR-90CE). SimCC bin counts are twice the input width and height (`simcc_split_ratio=2.0`) and come from `onnx.output_shapes`. The sidecar writes the 133 point names and the `wholebody` skeleton inline, with no `$ref`. The id and the folder follow [Keypoint detector id](../common/identity.md#keypoint-detector-id).

Sidecar: [`rtmw-wholebody133.yaml`](detectors/keypoint_detectors/rtmw/wholebody133/rtmw-wholebody133.yaml).

For comparison, skellytracker's in-repo `rtmw/wholebody/rtmw-wholebody.yaml` describes the rtmlib `onnx_sdk` downloads (with `url`/`url_sha256`) at `schema_version: v2024.09.1019`. The spec does not describe that file. Its `imagenet_bgr` is not a mode of [Normalization](../pre/normalization.md). The package sidecars stay outside the spec until they migrate (skellytracker ADR-0QKK).

## RTMO body7 (OpenMMLab-Exporter; bottom-up pose, NMS in the graph)

Removed by the content commit of [ADR-52NQ](../decisions/entries/52NQ-model-id-suffix.md). A user ruling gives this example no rebuild (skellytracker ADR-YS4C). Git history keeps the file.

## Sample parity files

[`parity/`](parity/parity.yaml) is a made-up sample of the reference files of a `model` bundle
([Reference files](../model-addition-workflow/parity.md#reference-files)). It shows the manifest and
one array file of an `object_detector` model. No value comes from a model. The parity files of
real models stay in skellytracker
([ADR-YYP7](../../decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 8).
`tools/make_parity_sample.py` writes the sample.
