---
id: post.keypoint.decode.heatmap
title: Heatmap decode
kind: postprocessor
selectors:
  - keypoint.decode.method=heatmap
  - outputs[].semantic=heatmap
  - outputs[].semantic=keypoint_offsets
implemented_by:
  validate: missing
  decode: missing
external_impl: []
tests: []
vectors: vectors/post.keypoint.decode.heatmap.yaml
status: {spec: draft, validate: missing, decode: missing}
---

# Heatmap decode

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A heatmap model gives one map of scores for each keypoint. The cell with the highest score is the position of the keypoint. The section has three steps: find the cell, convert the cell to pixels, and refine the position ([ADR-RT9B](../../decisions/entries/RT9B-heatmap-decode.md)).

## Fields

These fields are fields of [`keypoint.decode`](schema.md#keypointdecode). They are for `heatmap` only.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `keypoint.decode.score_activation` | enum | yes | The activation that the host applies to each value of the heatmap: `none` or `sigmoid`. |
| `keypoint.decode.stride` | float | yes | The distance between two adjacent cells, in pixels of the model input. It is the same for `x` and `y`. |
| `keypoint.decode.cell_offset` | float | yes | The position in a cell that the cell index refers to, in cells. With `0.5`, it is the centre of the cell. With `0`, it is the start of the cell. |
| `keypoint.decode.refinement` | enum | yes | How the host refines the position: `none` or `offsets`. With `offsets`, the model gives a distance in `x` and in `y` for each cell. |
| `keypoint.decode.offset_scale` | float | only with `refinement: offsets` | The number of model-input pixels of one unit of the offsets output. |

The outputs of a heatmap model have these semantics:

| Semantic | Shape | Description |
|----------|-------|-------------|
| `heatmap` | `(B, P, H, W)` | The score of each cell, for each keypoint. |
| `keypoint_offsets` | `(B, 2 * P, H, W)` | The offsets of each cell. Channel `2 * k` is the `x` offset of keypoint `k`. Channel `2 * k + 1` is its `y` offset. `H` and `W` are those of the heatmap. |

[Shape key](schema.md#shape-key)

## Behaviour

For each batch row `n` and each keypoint `k`, the host does these steps on the raw values, as float32. It can compute `x` and `y` in float32 or in float64:

```text
value[row, col] = heatmap[n, k, row, col]                       (score_activation: none)
                  1 / (1 + exp(-heatmap[n, k, row, col]))       (score_activation: sigmoid)
(row, col) = argmax of value      (on a tie, the lowest row, then the lowest col; see NaN below)
score      = value[row, col], limited to [0, 1]
x = (col + cell_offset) * stride
y = (row + cell_offset) * stride
when refinement is offsets:
    x = x + offset_scale * keypoint_offsets[n, 2 * k,     row, col]
    y = y + offset_scale * keypoint_offsets[n, 2 * k + 1, row, col]
```

- The host reads `H` and `W` from the output tensor. The host must not compute the stride from the sizes of the input and the heatmap. A heatmap can have more cells than `input_width / stride`.
- Score range: `[0, 1]`. A value below `0` gives the score `0`, and a value above `1` gives the score `1`. The host applies no [score map](score-map.md#fields).
- NaN raw values. In a heatmap that holds a NaN, the cell is the first cell with a NaN, in the order of the rows. The score is NaN. Thus the keypoint is missing.
- A decoded position can be outside the model input. The host does not limit it. [`clamp_keypoints`](schema.md#keypointdecode) applies after the unprojection.
- The decoded keypoints are in the model-input pixels. The host unprojects them to the source image ([Unprojection](../unprojection.md)). Then the rule of [Decoded keypoints](schema.md#decoded-keypoints) gives the missing keypoints.
- The heatmap decode is 2D only.

### Instances

- `top_down` — each batch row is one crop, as for each other top-down model.
- `bottom_up` — each batch row is one full image, and the model finds one subject in it: `heatmap` gives one cell for each keypoint. A model that finds more subjects in one image has another decode method. The result has exactly one instance for each image. The model gives no box. The instance is always in the result. Each of its keypoints can be missing.

## Validation rules

### Keypoint (`keypoint_detector`)

- [ ] `V-post.keypoint.decode.heatmap-1` With `keypoint.decode.method: heatmap`, `score_activation`, `stride`, `cell_offset` and `refinement` must be present in `keypoint.decode`. With each other method, these four fields and `offset_scale` must not be present.
- [ ] `V-post.keypoint.decode.heatmap-2` `score_activation` must be `none` or `sigmoid`. `refinement` must be `none` or `offsets`. `stride` must be a finite number that is `> 0`. `cell_offset` must be a finite number that is `>= 0` and `< 1`. A boolean is not a number.
- [ ] `V-post.keypoint.decode.heatmap-3` `offset_scale` must be present with `refinement: offsets`, and it must be a finite number that is `> 0`. A boolean is not a number. It must not be present with `refinement: none`.
- [ ] `V-post.keypoint.decode.heatmap-4` A `heatmap` decoder must declare exactly one `heatmap` output. With `refinement: offsets`, it must declare exactly one `keypoint_offsets` output. With `refinement: none`, it must declare no `keypoint_offsets` output. A sidecar with another decode method must have neither output. A `heatmap` decoder must have `keypoint.geometry: 2d`.
- [ ] `V-post.keypoint.decode.heatmap-5` If the `heatmap` output has a `shape`, the shape must have four axes. If the `keypoint_offsets` output has a `shape`, the shape must have four axes, and axis 1 must be `2 * len(keypoint.point_names)` or `-1`. The `keypoint_offsets` output must not have `keypoint_axis` or `keypoint_count`.
- [ ] `V-post.keypoint.decode.heatmap-6` A `heatmap` decoder with `keypoint.estimator_type: bottom_up` must have no detection output, and `role` must not include `object_detector`.

See also [Keypoint schema](schema.md#validation-rules).

## Implementer guidance

- Find the maximum on the GPU when the host can do so. Then the host copies only one cell for each keypoint. A heatmap of 50 keypoints with 81 x 61 cells and its offsets is 3 MB for each image in fp32.
- In Python, `np.argmax` on the flat heatmap gives the rule for a tie and the rule for a NaN.

## Authoring guidance

- DeepLabCut 3.0.2, single-animal heatmap head: the predictor `HeatmapPredictor` does the steps of Behaviour with `cell_offset: 0.5`. `apply_sigmoid` gives `score_activation`. `location_refinement` gives `refinement`, and `locref_std` gives `offset_scale` (`7.2801` by default). `clip_scores` limits the score to `[0, 1]`. With `apply_sigmoid: false` and `clip_scores: false`, the score of DeepLabCut has no limit, and this section does not describe it. (DeepLabCut `deeplabcut/pose_estimation_pytorch/models/predictors/single_predictor.py` (`HeatmapPredictor`), release 3.0.2)
- DeepLabCut takes the stride from the network, not from the shapes. Its last layer has a kernel of 3 cells and no padding, thus the heatmap has one more cell on each axis. For an input of 640 x 480, the heatmap of `resnet_50` has 81 x 61 cells with the stride 8, and the heatmap of `hrnet_w32` has 321 x 241 cells with the stride 2. (a run of the two networks in DeepLabCut 3.0.2 on 2026-12-27; `deeplabcut/pose_estimation_pytorch/models/heads/simple_head.py`)

## Examples

```yaml
# A model that finds one mouse in the full image (role: [keypoint_detector]).
outputs:
  - name: heatmap
    dtype: {fp32: float32, fp16: float32}
    semantic: heatmap
  - name: locref
    dtype: {fp32: float32, fp16: float32}
    semantic: keypoint_offsets

keypoint:
  estimator_type: bottom_up
  geometry: 2d
  # ... landmark_schema / point_names / skeletons ...
  decode:
    method: heatmap
    score_activation: none
    stride: 8
    cell_offset: 0.5
    refinement: offsets
    offset_scale: 7.2801
```
