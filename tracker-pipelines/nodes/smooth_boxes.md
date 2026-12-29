---
id: node.smooth_boxes
title: Smooth boxes
kind: node
vectors: vectors/node.smooth_boxes.yaml
status: {spec: draft}
---

# Smooth boxes

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The node `smooth_boxes` smooths the box of each instance row over time with a One Euro filter. A stable crop gives more stable keypoints
(skellytracker ADR-7NY2 item 6;
skellytracker ADR-RA0E item 5). The smoothed
box is usually the crop of the next frame, so a `smooth_boxes` node upstream of an `onnx_model` node makes a
pipeline stateful (skellytracker ADR-ZYS9
item 5).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `filter` | `OneEuroBoxFilter` |  | `{"method": "one_euro", "min_cutoff": 3.0, "beta": 0.02, "d_cutoff": 1.0}` | yes | The filter: its `method` and the params of that method. | ADR-HB6X |
| `filter.method` | `Literal['one_euro']` |  | required | no | The filter method. | ADR-RA0E item 5; ADR-HB6X |
| `filter.min_cutoff` | `float` | > 0.0 | `3.0` | yes | one_euro: the minimum cutoff frequency, in Hz. | BBoxSmoothingConfig.min_cutoff of the branch sfn26; ADR-RA0E item 5 |
| `filter.beta` | `float` | >= 0.0 | `0.02` | yes | one_euro: the speed coefficient, in Hz per px/s. | BBoxSmoothingConfig.beta of the branch sfn26; ADR-RA0E item 5 |
| `filter.d_cutoff` | `float` | > 0.0 | `1.0` | yes | one_euro: the cutoff frequency of the derivative, in Hz. | BBoxSmoothingConfig.d_cutoff of the branch sfn26; ADR-RA0E item 5 |
| `reset_after_ms` | `float` | > 0.0 | `500.0` | no | Start the filter again when the time since the last box of the row is more than this many milliseconds. | BBoxSmoothingConfig.reset_after_seconds of the branch sfn26; ADR-RA0E item 5 |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `boxes` | input | `boxes` |
| `boxes` | output | `boxes` |
<!-- /node-table:ports -->

- A box is `(cx, cy, w, h, rotation)` in source-image pixels, with `rotation` in radians
  ([Graph](../graph.md#behaviour) item 3).
- `filter` is a param group: it holds the `method` and the params of that method, as in
  [Smooth keypoints](smooth_keypoints.md#fields). The only method is `one_euro`. A file that writes
  `filter` must write its `method`. Without `filter`, the method is `one_euro` with its defaults
  ([ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)).
- `reset_after_ms` is a param of the node. It applies to each method.
- The units: `min_cutoff` and `d_cutoff` are in Hz. `beta` is in Hz per px/s. `reset_after_ms` is in
  milliseconds.
- The output `boxes` has the rows of the input. A row that is not present in the input is not present
  in the output. The `instance_score` and the `class_index` of each row pass through unchanged
  (skellytracker ADR-2RWC).

## Behaviour

1. **Running mode.** In the running mode `image`, the output is the input, and the node keeps no
   state (skellytracker ADR-ZYS9 item 2). The
   steps that follow apply to `video` and `live`.
2. **Empty input.** When `boxes` is empty, the output is empty, and the node clears the state of each
   row. This is a rule of the node, as [Graph](../graph.md#behaviour) item 6 allows.
3. **State.** The state of one camera has a state for each row `i`
   ([Running](../running.md#behaviour) item 5). It is empty at the start. Step 5 gives its values.
4. **Row not present.** When row `i` of the input is not present, row `i` of the output is not
   present, and the node clears the state of the row.
5. **State of a row** (skellytracker ADR-RA0E item 5). The filter acts on the two corners of the box: `x1 = cx - w / 2`,
   `y1 = cy - h / 2`, `x2 = cx + w / 2` and `y2 = cy + h / 2`. Each of the four values has its own
   estimate `est` and its own derivative `d`, in pixels per second. The state of row `i` also has
   `t_prev`, the `timestamp_ms` of the last frame on which the row was present. `t` is the
   `timestamp_ms` of this frame ([Running](../running.md#behaviour) item 2). `timestamp_ms` must
   increase from frame to frame
   ([`V-node.smooth_keypoints-3`](smooth_keypoints.md#validation-rules)). When row `i` is present,
   and its state is empty or `t - t_prev > reset_after_ms`, the filter starts again: for each of the
   four values, `est` is the input value and `d = 0`. The test is strict.
6. **Method `one_euro`.** For a present row `i`:
   1. When the filter did not start again in step 5, with `dt = (t - t_prev) / 1000`, each of the
      four values does the case "`detected` and `has_est`" of the method `one_euro` of
      [Smooth keypoints](smooth_keypoints.md#behaviour) step 7, with the input value as `z`, with
      `previous = est` and `size = 1`, and with the params `min_cutoff`, `beta` and `d_cutoff` of this node.
   2. If `est` of `x1` is greater than `est` of `x2`, exchange these two estimates. Do the same
      for `y1` and `y2`. The derivatives do not move.
   3. `t_prev = t`. The output is `cx = (x1 + x2) / 2`, `cy = (y1 + y2) / 2`, `w = x2 - x1` and
      `h = y2 - y1`, from the four estimates. The rotation of the output is the rotation of the
      input. The filter does not change the rotation.

## Validation rules

This node has no rule of its own. [`V-pipeline.graph-7`](../graph.md#validation-rules) and
[`V-node.smooth_keypoints-3`](smooth_keypoints.md#validation-rules) apply. The rule
`V-node.smooth_boxes-1` is removed, and its ID is not used again.

## Implementer guidance

- The method `one_euro` follows `apply_bbox_one_euro` of the skellytracker branch `sfn26`
  (freemocap/skellytracker at 2d356a6c41f831484251677050fafb2576193060,
  `skellytracker/core/temporal_processing/bbox_smoothing.py:38-64`): the filter on the two corners,
  the start from the input after a gap, the cleared state for a missing box and the sort of the
  corners. The step is `one_euro_step` of
  `skellytracker/core/temporal_processing/one_euro_array.py:35-49` at that commit, which has the
  formula of [Smooth keypoints](smooth_keypoints.md#behaviour) step 7. That code has no rotation.
- A filter on the centre and the size does not give the result of step 6 when `beta` is more than
  0: each corner has its own cutoff from its own derivative.

## Authoring guidance

- The defaults of the method `one_euro` are the values of the branch `sfn26`: `min_cutoff` 3.0,
  `beta` 0.02, `d_cutoff` 1.0 and `reset_after_ms` 500. The example
  [`yolox-rtmw-wholebody`](../examples/yolox-rtmw-wholebody.pipeline.yaml) uses them
  (skellytracker ADR-RA0E items 1 and 5).
- The method `one_euro` uses the time between two frames. In `video`, a camera with no
  `timestamp_ms` gets its time from the run parameter `fps`
  ([Running](../running.md#behaviour) item 2). Give the real frame rate of the video.
- The output box is not clipped to the image. A caller that draws it clips it
  (skellytracker ADR-RA0E item 6).
- A smaller `min_cutoff` gives a steadier crop and more lag. When a person moves fast, a crop with lag
  can cut off a limb.
- Without an `associate` node, the rows have no track identity, so row `i` of two frames can be two
  persons (skellytracker ADR-ZYS9 item 1). With
  `max_instances: 1`, this does not apply.

## Examples

The vector file [`node.smooth_boxes.yaml`](../vectors/node.smooth_boxes.yaml) holds the worked cases.

```yaml
- id: crop_smooth
  type: smooth_boxes
  inputs: {boxes: person.boxes}
  params:
    filter: {method: one_euro, min_cutoff: 3.0, beta: 0.02}
    reset_after_ms: 500
```
