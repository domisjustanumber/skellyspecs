---
id: node.redetect_trigger
title: Redetect trigger
kind: node
vectors: vectors/node.redetect_trigger.yaml
status: {spec: draft}
---

# Redetect trigger

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The node `redetect_trigger` decides on each frame if a detector must run again
(skellytracker ADR-9PDQ item 2). Its output
is the flag `redetect`: true when a new detection is necessary, else false. An `onnx_model` node
with `run_if: <trigger>.redetect` runs only when the flag is true
(skellytracker ADR-7NY2 item 6; skellytracker ADR-9HTX items 6
and 7). The node
asks for a detection when a fitness check on the previous frame fails, and at the latest after a
maximum number of frames. A
`redetect_trigger` node upstream of an `onnx_model` node makes a pipeline stateful
(skellytracker ADR-ZYS9 item 5).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `max_frames_without_redetect` | `int` | >= 1 | required | yes | The maximum number of frames from one detection request to the next. A fitness check can ask earlier. 1: ask on each frame. | BBoxPolicyConfig.redetect_interval; ADR-HB6X |
| `fitness_checks` | `list[MinKeypointScoreCheck \| KeypointsWithinBboxRatioCheck \| BboxAreaCollapseCheck \| BoxMissingCheck]` |  | `[]` | no | Checks on the previous frame that ask for a new detection. | BBoxPolicyConfig.fitness_checks |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `previous_keypoints` | input | `keypoints` |
| `previous_boxes` | input | `boxes` |
| `redetect` | output | `flag` |
<!-- /node-table:ports -->

- `max_frames_without_redetect` is required, so each file states its maximum. It is a maximum and not
  a fixed interval: a fitness check can ask earlier, and the count then starts again
  ([ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)).
- `previous_keypoints` and `previous_boxes` are usually `@prev` values: the keypoints and the crop
  boxes of the previous frame. Each `@prev` value is empty on the first frame
  (skellytracker ADR-7NY2 item 4).
- `previous_keypoints` and `previous_boxes` are optional inputs. An empty optional input does not
  stop the node ([Graph](../graph.md#behaviour) item 6).
- A box is `(cx, cy, w, h, rotation)` in source-image pixels, with `rotation` in radians
  ([Graph](../graph.md#behaviour) item 3).
- Each item of `fitness_checks` has a `check` and only the fields of that check
  ([`V-pipeline.graph-7`](../graph.md#validation-rules)). A field that the item does not write takes
  its default. A field cannot be null:

  | `check` | Fields and defaults |
  |---|---|
  | `min_keypoint_score` | `threshold: 0.3` |
  | `keypoints_within_bbox_ratio` | `threshold: 0.5` |
  | `bbox_area_collapse` | `min_area_ratio: 0.25`, `expand_ratio: 1.10`, `min_score: 0.0` |
  | `box_missing` | no field |

- `expand_ratio` multiplies the width and the height of the box around the points. The default
  1.10 is a margin of 0.05 on each side, as today's code: 1 + 2 · 0.05
  (skellytracker ADR-88WQ item 4). A score threshold has
  no upper bound.

## Behaviour

1. **Inputs.** The node has no required input, so it runs on each frame
   ([Graph](../graph.md#behaviour) item 6). Empty `previous_keypoints` and `previous_boxes` do not
   stop the node, because they are optional inputs. The node always gives true or false (skellytracker ADR-9HTX
   item 2).
2. **Running mode.** In the running mode `image`, the output is always true, and the node keeps
   no state (skellytracker ADR-ZYS9 item 2).
   The steps that follow apply to `video` and `live`.
3. **State.** The state of one camera is `last`, the `frame_index` of the last frame on which the
   node gave true ([Running](../running.md#behaviour) item 5). It is empty at the start. Let
   `n` be the `frame_index` of this frame. In `live`, `frame_index` can skip, and a skip counts.
   `max_frames_without_redetect` is in frames.
4. **Decision.** The node gives true when one of these is true:
   1. `last` is empty;
   2. `n - last >= max_frames_without_redetect`;
   3. a check of `fitness_checks` fails for an instance row (step 5).

   Then `last = n`. Else the output is false.
5. **Rows.** The checks run for each row `i`, with row `i` of `previous_keypoints` and row `i` of
   `previous_boxes`. When an input is empty, each of its rows is missing. A row of
   `previous_keypoints` or `previous_boxes` that is not present is missing
   (skellytracker ADR-97X9 item 4).
   When both inputs are empty, the checks run once, with no row. A point is valid when its x and its
   y are not NaN.
6. **Checks.** Each check fails only in the case that it gives:
   - `min_keypoint_score`: the keypoint row is there and has a valid point, and the mean score of
     its valid points is less than `threshold`.
   - `keypoints_within_bbox_ratio`: the keypoint row and the box are there, the keypoint row has a
     valid point, and the part of its valid points inside the box is less than `threshold`. A point
     `(x, y)` is inside when:

     ```text
     u = cos(rotation) · (x - cx) + sin(rotation) · (y - cy)
     v = -sin(rotation) · (x - cx) + cos(rotation) · (y - cy)
     inside = |u| <= w / 2  and  |v| <= h / 2
     ```

   - `bbox_area_collapse`: `previous_keypoints` is connected and the box is there. The check fails
     when the keypoint row is missing
     (skellytracker ADR-97X9 item 4).
     Else the counted points are the valid points, and only those with `score >= min_score` when
     `min_score > 0`. The check fails when no point is counted, or when the counted points span no
     width or no height. Else:

     ```text
     width  = max(x) - min(x)          height = max(y) - min(y)
     fails  = w · h > 0  and  width · expand_ratio · height · expand_ratio < min_area_ratio · w · h
     ```

   - `box_missing`: row `i` of `previous_boxes` is missing. The check thus also fails when
     `previous_boxes` is empty
     (skellytracker ADR-RA0E item 4).

## Validation rules

- [ ] `V-node.redetect_trigger-2` The check `box_missing` needs a connected `previous_boxes` input (skellytracker ADR-RA0E item 4).

[`V-pipeline.graph-7`](../graph.md#validation-rules) refuses a field of another check. The rule
`V-node.redetect_trigger-1` is removed, and its ID is not used again ([ADR-1YZ5](../decisions/entries/1YZ5-the-resolved-export-of-a-pipeline-loads-again.md)).

## Implementer guidance

- The Behaviour follows skellytracker/core/temporal_processing/bbox_policy.py
  (`BBoxPolicy.should_redetect`, `MinKeypointVisibilityCheck.fails`,
  `KeypointsWithinBBoxRatioCheck.fails`, `BBoxAreaCollapseCheck.fails` and `predict_bbox_from_keypoints`). With `rotation = 0` and one
  present keypoint row, the reference gives the same results as that code. The notes of the vector
  file give the comparison. `max_frames_without_redetect` is `redetect_interval` of that code. The
  node has no second frame count, as `MaxFramesWithoutRedetectCheck` of that code is.
- Today skellytracker/core/tracker/detection_stage.py (`DetectionStage.run`) calls
  `should_redetect` with the smoothed box and the keypoints of the previous frame, and sets
  `last_detection_frame` when the detector runs. In this section, `last` is the last frame on
  which the node gave true. The node cannot see if the detector ran.
- Today's boxes have no rotation. The test for a point inside a rotated box is new in this section.
  With `rotation = 0` it is the box test of today, with the edges inside.
- `bbox_area_collapse` makes an axis-aligned box around the points also when the box has a rotation.
- A keypoint row with no valid point passes `min_keypoint_score` and `keypoints_within_bbox_ratio`,
  but fails `bbox_area_collapse` when its box is there. Today's code does the same: the track is
  lost. A missing row of a connected `previous_keypoints` also fails `bbox_area_collapse` when its
  box is there, so the detector runs on the next frame and not only after `max_frames_without_redetect` frames
  (skellytracker ADR-97X9 item 4).
  Today's code has no present flag. When `previous_keypoints` is not connected,
  `bbox_area_collapse` does not fail.
- Today the ONNX-batched path redetects all cameras together when one camera needs it
  (skellytracker/core/tracker/detection_stage.py (`DetectionStage.run_batch`)). This section
  decides for each camera.

## Authoring guidance

- Connect `previous_keypoints` to the keypoints of the previous frame (`<node>.keypoints@prev`) and
  `previous_boxes` to the crop boxes of the previous frame, for example `<smooth_boxes node>.boxes@prev`.
- Connect `redetect` to the `run_if` input of the detector ([Node: ONNX model](onnx_model.md#fields)).
- `max_frames_without_redetect: 1` asks for a detection on each frame. With a larger value and no
  fitness check, the node gives true each `max_frames_without_redetect` frames.
- `bbox_area_collapse` finds a person who leaves the image or a track that moves to a smaller
  object. Use it when `max_frames_without_redetect` is large.
- To ask for a detection on the frame after a detector found no instance, gate the carried box
  with `mode: is_false` on the flag `redetect`, and add the check `box_missing`. The crop box of that
  frame is then empty, so the check fails on the next frame. The example
  [`yolox-rtmw-wholebody`](../examples/yolox-rtmw-wholebody.pipeline.yaml) does this
  (skellytracker ADR-RA0E items 1 and 4).
- `bbox_area_collapse` with `min_area_ratio: 0.0` never fails on the area. It then fails only for a
  missing keypoint row, for a row with no counted point and for counted points on one line. With
  `min_score`, this is a check for a lost person.

## Examples

The vector file [`node.redetect_trigger.yaml`](../vectors/node.redetect_trigger.yaml) holds the worked cases.

```yaml
- id: need_person
  type: redetect_trigger
  inputs: {previous_keypoints: smooth.keypoints@prev, previous_boxes: crop.boxes@prev}
  params:
    max_frames_without_redetect: 30
    fitness_checks:
      - {check: min_keypoint_score, threshold: 0.3}
      - {check: bbox_area_collapse}
```
