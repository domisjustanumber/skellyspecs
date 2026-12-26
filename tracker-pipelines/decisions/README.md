# Decision log of the pipeline spec

This log records the decisions that apply only to the pipeline spec (`tracker-pipelines/`). It is the
log of the pipeline spec module
(skellytracker ADR-3SF2). The
[Rules](../../decisions/README.md#rules) of the root log apply to this log. To write an entry, use
the root [template.md](../../decisions/template.md). Read this file and
[open-work.md](open-work.md) before you change the pipeline spec. Read an entry of
[historical.md](historical.md) only to find the reason for a decision.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [ZDT1](entries/ZDT1-the-host-chooses-the-precision-of-a-node-with-no-precision.md) | Spec change: the host chooses the precision of an `onnx_model` node with no `precision`; `fp32` where it knows a fault of `fp16` | accepted |
| [W7YW](entries/W7YW-the-tracked-hand-pipeline-is-form-a.md) | The tracked hand pipeline is form A of the 2020 graph: 2 hands, the new palm box wins, 3 rows; the untracked one joins its palm boxes | accepted |
### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [S1BF](entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md) | Spec change: the param `keypoint_decode` of `onnx_model` changes `clamp_keypoints` of a sidecar for one node | `node.onnx_model` | proposed |
| [NG47](entries/NG47-boxes-from-points-takes-the-box-of-the-instance-source.md) | Spec change: `boxes_from_points` gets the input `boxes` and the size rule `box` | `node.boxes_from_points` | proposed |
| [7HRC](entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md) | Spec change: an `onnx_model` node gives a padding row for an instance that is not present, and a `side` with the param `side_from_class` | `node.onnx_model` | proposed |
| [D62T](entries/D62T-object-decode-cannot-change-the-nms-method.md) | Spec change: `object_decode` of `onnx_model` cannot hold `nms.method`; only the sidecar gives the method of the NMS selection | `node.onnx_model` | proposed |
| [1T1X](entries/1T1X-flag-when-count-below.md) | Spec change: `flag_when` gets the mode `count_below` and the param `count`: true when the value has fewer present rows | `node.flag_when` | proposed |
| [2MYG](entries/2MYG-boxes-from-points-axis-aligned-bounds.md) | Spec change: `boxes_from_points` gets the size rule `axis_aligned_bounds`: the box around the points along the image axes, then the rotation | `node.boxes_from_points` | proposed |
| [2JKJ](entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md) | Spec change: new node `union_boxes` with `keep: last`; an `@prev` value at `I` > 1 has its own instance source | none | proposed |
| [A3HW](entries/A3HW-the-depth-unit-of-an-output-names-its-scale.md) | Spec change: the `depth_unit` of an output has the values of the sidecar; `pixel` is a source pixel, `input_pixel` a pixel of the model input | `pipeline.outputs` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the pipeline spec is in [open-work.md](open-work.md).
