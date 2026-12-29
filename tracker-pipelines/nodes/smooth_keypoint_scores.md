---
id: node.smooth_keypoint_scores
title: Smooth keypoint scores
kind: node
vectors: vectors/node.smooth_keypoint_scores.yaml
status: {spec: draft}
---

# Smooth keypoint scores

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The node `smooth_keypoint_scores` blends the score of each point of a `keypoints` value with the
scores of that point on the frames before. The score of a point then changes slowly from frame to
frame. The node changes only the score: each position and each other value passes unchanged. It is
a glue node. The node counts frames and reads no time: the blend is per frame, not per second
([ADR-PZ7S](../decisions/entries/PZ7S-smooth-keypoint-scores-node.md)). A `smooth_keypoint_scores`
node with no `onnx_model` node downstream does not make a pipeline stateful
([Running](../running.md#behaviour) item 5).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `period_frames` | `int` | >= 1 | required | yes | The blending period, in frames on which the point has a measurement. The weight of the new score is `1 / (1 + period_frames)`. | ADR-PZ7S |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `keypoints` | input | `keypoints` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

- `keypoints` is required.
- `period_frames` is a whole number. It gives the weight of the new score: `w = 1 / (1 + period_frames)`
  (Behaviour step 4). A larger value gives a score that changes more slowly. A file writes the
  period and not the weight. Thus no file holds a rounded weight: `period_frames: 9` gives the
  weight `1 / 10`.
- `period_frames: 1` gives the weight `1 / 2`. It is the lightest blend of the node: the weight of
  the new score is never more than `1 / 2`.
- `period_frames` has no default: each file writes its value.
- `period_frames` can change during the run (Behaviour step 9).
- The output `keypoints` has the `I`, the instance source, the point names, the groups and the
  shapes of the input. The output schema copies the field `tracked` of the input
  ([Outputs](../outputs.md#fields)).

## Behaviour

1. **Running mode.** In the running mode `image`, the output is the input, and the node keeps no
   state. The steps that follow apply to `video` and `live`.
2. **Empty input.** The node has no rule of its own for an empty input:
   [Graph](../graph.md#behaviour) item 6 applies. When `keypoints` is empty, the node does not run,
   its output is empty, and its state does not change.
3. **State.** The state of one camera has one value `s` for each point `j` of each row `i`
   ([Running](../running.md#behaviour) item 5). Each `s` is empty at the start of the run. No param
   and no frame clears an `s`. The state is for the row index, not for an instance: a new
   `track_ids` value of a row clears no `s`. The state ends with the run.
4. **Weight.** The weight of the new score is:

   ```text
   w = 1 / (1 + period_frames)
   ```

5. **A point with a measurement.** A point has a measurement when its input row is present and its
   x and its y are not NaN. `score` is the score of the input point. For such a point:

   ```text
   s = score                      when s is empty
   s = w · score + (1 - w) · s    else
   ```

   The output score of the point is the new `s`. The score 0 of a point with a measurement is a
   score: the node blends it.
6. **A point with no measurement.** A point of a present row whose x or y is NaN passes unchanged,
   and its `s` does not change. Its output score is thus the score of the input, which is 0 for a
   missing point ([Graph](../graph.md#behaviour) item 8).
7. **A row that is not present.** A row that is not present in the input stays a padding row, at
   its index. No `s` of the row changes.
8. **No time.** The node reads no `timestamp_ms` and no `frame_index`. A frame counts one time for
   a point, and only when the point has a measurement on that frame. The time between two frames
   does not change the result.
9. **A new `period_frames`.** A value of `period_frames` that `set_params` gives applies from the
   next `process` or `process_batch` call, also on a frame on which the node does not run: step 4
   gives the new `w`. The new value changes no `s`
   ([Running](../running.md#behaviour) item 11).
10. **Only the score.** The node changes only the `score` of a point. The x, the y, the z and the
    `raw_score` of each point are those of the input. The `present`, the `instance_score`, the
    `track_ids` and the `side` of each row are those of the input. The node moves no row and no
    point.
11. **Out of scope.** A score that is NaN or infinite is out of scope: no node gives one
    ([Graph](../graph.md#behaviour) item 8).
12. The timing span is `run`.

## Validation rules

This node has no rule of its own. [`V-pipeline.graph-7`](../graph.md#validation-rules) checks
`period_frames`. [`V-pipeline.graph-11`](../graph.md#validation-rules) applies: the input must have
`I` = 1, because the state is for each row and a row has no identity.

## Implementer guidance

- The vector file `tracker-pipelines/vectors/node.smooth_keypoint_scores.yaml` holds the cases of this node. `tools/make_vectors.py` runs the reference implementation `tracker-pipelines/reference/node_smooth_keypoint_scores.py` on them.
- Compute in float64, and keep each `s` in float64, also when the port holds the score in 32 bits. The vectors use a tolerance of `1e-9`.
- Step 5 is the rule of `LowPassFilter::Apply` of MediaPipe 1.2.2: the first value passes, and each next result is `alpha · value + (1 - alpha) · stored`. That filter keeps its stored value as a 32-bit float. (google-ai-edge/mediapipe [`util/filtering/low_pass_filter.cc:25-36`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/util/filtering/low_pass_filter.cc#L25-L36))
- The `VisibilitySmoothingCalculator` of MediaPipe 1.2.2 has one such filter for each landmark. It gives each filter the visibility of its landmark, copies each other value of the landmark, and reads no time. Each of its landmarks has a position, so it has no rule for a missing point: steps 6 and 7 are rules of this spec. (google-ai-edge/mediapipe [`calculators/util/visibility_smoothing_calculator.cc:97-120`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/visibility_smoothing_calculator.cc#L97-L120))
- The Holistic graph of MediaPipe 1.2.2 gives that calculator the factor `0.1f` for the body landmarks, and it smooths the positions after it. (google-ai-edge/mediapipe [`tasks/cc/vision/holistic_landmarker/holistic_pose_tracking.cc:221-223`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/holistic_landmarker/holistic_pose_tracking.cc#L221-L223))
- That calculator has a branch that clears its filters when its landmark packet is empty. This node has no such step: step 2 keeps the state. The Holistic graph of MediaPipe 1.2.2 also keeps the state of its score filter over frames with no body, as step 2 does. In 6 runs of one frame, two black frames and another frame, the next score of that graph is `0.1 · new + 0.9 · old`, with an error of 0.00000. With a cleared filter, the error is 0.68 to 0.83. The gap of the runs is two frames. (MediaPipe-Exporter ADR-80ST, branch `v2`, commit `303528f`, [`decisions/entries/80ST-holistic-models-against-mediapipe.md`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/303528fab444db9518ea566750f34f7f15806081/decisions/entries/80ST-holistic-models-against-mediapipe.md), paragraph "The score filter over a gap"; a one-off command of the exporter session gave the numbers (secondary); google-ai-edge/mediapipe [`calculators/util/visibility_smoothing_calculator.cc:208-217`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/visibility_smoothing_calculator.cc#L208-L217))
- The reference model checks the type and the range of `period_frames`. It does not check `V-pipeline.graph-11`: a host tests it at load.

## Authoring guidance

- Put the node directly after the node that gives the scores, and before a
  [`smooth_keypoints`](smooth_keypoints.md) node. A point that `smooth_keypoints` holds has a
  position and the score 0 ([Smooth keypoints](smooth_keypoints.md#behaviour) step 11). After a
  hold, this node reads that 0 as the score of a measurement.
- A node that tests a score reads the blended score only from a port after this node. Examples are
  `gate` and `flag_when` with the mode `score_above`, `score_threshold` of `boxes_from_points` and
  `keypoint_min_score` of `associate`.
- The blend is per frame, not per second. `period_frames: 9` is about 0.3 s at 30 fps and about
  0.15 s at 60 fps. In `live` with dropped frames, each processed frame counts one time, also after
  a long gap. A caller that needs the same time at another frame rate sets another value for that
  run ([Running](../running.md#behaviour) item 11).
- The node never clears its state. After a long gap, the first score blends with the old `s`. When
  another instance takes the row, its first scores blend with the scores of the instance before.
  The old part of `s` becomes smaller by the factor `1 - w` on each frame with a measurement. With
  `period_frames: 9`, it is below 10 % after 22 such frames and below 1 % after 44.
- An old `s` moves no point: the node changes no position. This is the difference from a box
  filter per frame, which [ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)
  item 4 removed from `smooth_boxes`.
- The node does not change the `raw_score`. The canonical form takes a point as missing from its
  `raw_score` ([Outputs](../outputs.md#behaviour) item 9), so the blend makes no point missing and
  no missing point present.
- `period_frames: 9` gives the factor of the Holistic graph of MediaPipe 1.2.2 (Implementer
  guidance). The spec gives no value for another model.

## Examples

The vector file [`node.smooth_keypoint_scores.yaml`](../vectors/node.smooth_keypoint_scores.yaml)
holds the worked cases. With `period_frames: 9`, the scores 1, 0 and 0 of one point on three frames
give the output scores 1, 0.9 and 0.81.

```yaml
  - id: body_scores
    type: smooth_keypoint_scores
    inputs: {keypoints: body.keypoints}
    params:
      period_frames: 9
```
