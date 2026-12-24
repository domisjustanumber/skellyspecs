---
id: node.associate
title: Associate node
kind: node
vectors: vectors/node.associate.yaml
status: {spec: draft}
---

# Associate node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The node `associate` gives each row of a `keypoints` value an identity across frames. It keeps the
rows, their order and their values. It fills `track_ids`. On a sided port it also votes the `side`
([Graph](../graph.md#behaviour) item 8). The ids are local to one camera
([ADR-A562](../decisions/entries/A562-hand-side-associate-hands-output.md)).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `iou_weight` | `float` | >= 0.0 | `0.5` | no | The weight of the box cost in the match cost. | upstream `MultiPersonTrackingConfig.iou_weight` |
| `keypoint_weight` | `float` | >= 0.0 | `0.5` | no | The weight of the point cost in the match cost. | upstream `MultiPersonTrackingConfig.keypoint_weight` |
| `max_match_cost` | `float` | >= 0.0, <= 1.0 | `0.8` | no | A pair with a higher cost does not match. | upstream `MultiPersonTrackingConfig.max_match_cost` |
| `max_age` | `int` | >= 0 | `10` | no | A track with no match on more than this many frames in a row ends. | upstream `MultiPersonTrackingConfig.max_age` |
| `keypoint_min_score` | `float` | >= 0.0, <= 1.0 | `0.3` | no | The point cost uses a point only when its score is at least this value in the track and in the row. | upstream `keypoint_distance_cost_matrix(confidence_threshold=0.3)` |
| `keypoint_distance_px` | `float` | > 0.0 | `200.0` | no | The mean point distance, in pixels, that gives the point cost 1. | upstream `keypoint_distance_cost_matrix(normalization_px=200.0)` |
| `predict_max_gap_ms` | `float` | >= 0.0 | `500.0` | no | The node predicts the position of a track only when its last match is at most this many milliseconds old. | upstream `HandTrack.predicted` |
| `side_vote_frames` | `int` | >= 1 | `5` | no | The side of a track is the most common side of its last this-many matches. 1: the side of the frame. | upstream `HandTrack.sides` (`deque(maxlen=5)`) |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `keypoints` | input | `keypoints` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

- `keypoint_distance_px` is in pixels of the camera frame. `predict_max_gap_ms` is in milliseconds.
- The input can have `I` > 1. The node is not in the list of `V-pipeline.graph-11`.
- The output `keypoints` has the names, the rows and the shapes of the input. The node changes only
  `track_ids` and, on a sided port, `side`.

## Behaviour

1. **Running mode.** In the running mode `image`, the output is the input, and the node keeps no
   state: each `track_ids` value stays -1. In `video` and `live`, the node is stateful, with one
   state for each camera.
2. **Empty input.** An empty input does not stop the node. It is a frame with no present row: each
   track gets no match (step 6), and the output is empty. An empty input has the `timestamp_ms` of
   its frame.
3. **Time.** `t` is the `timestamp_ms` of the frame ([Running](../running.md#behaviour)).
   `timestamp_ms` must increase from frame to frame, also on a frame with an empty input
   (`V-node.associate-3`). The time of a frame with an empty input counts in `dt` (step 6.1).
4. **State.** The state of one camera is a list of tracks, in the order of their ids, and the next
   id, which starts at 0. A new track goes at the end of the list, after each track that stays. A
   track has: its id, the `xy` and the `score` of its last matched row, the box of that row, the
   time `t_matched` of that match, a velocity `(vx, vy)` in pixels per millisecond, the count
   `misses`, and the sides of its last `side_vote_frames` matches.
5. **Box.** The box of a row is the smallest upright box `(x1, y1, x2, y2)` that holds each point
   of the row that is not missing. The box uses a point at any score. A present row with no such
   point is a candidate for no match: its `track_ids` value is -1, and its `side` is the `side` of
   the input.
6. **Match.** For each frame:
   1. *Predict.* For each track, `dt = t - t_matched`. When `0 < dt <= predict_max_gap_ms`, the
      predicted points and the predicted box are the last ones, moved by `(vx * dt, vy * dt)`. Else
      they are the last ones.
   2. *Box cost.* For each pair of a track and a candidate row: `1 - IoU` of the predicted box and
      the box of the row. The IoU is 0 when the union has no area.
   3. *Point cost.* The shared points of a pair are the points with the same name that are not
      missing in the track and in the row, and whose score is `>= keypoint_min_score` in the track
      and in the row. The cost is the mean distance of the shared points, between the predicted
      points and the row, divided by `keypoint_distance_px`, and at most 1. A pair with no shared
      point has no point cost.
   4. *Match cost.* `(iou_weight * box cost + keypoint_weight * point cost) / (iou_weight +
      keypoint_weight)`. A pair with no point cost has the box cost as its match cost.
   5. *Assignment.* The node finds the assignment of tracks to candidate rows with the minimum
      total match cost. Each track has at most one row, and each row has at most one track. The
      assignment uses each pair, also a pair with a match cost `> max_match_cost`. Then a pair of
      the assignment with a match cost `> max_match_cost` is not a match.
   6. *Tracks with no match.* `misses` of the track increases by 1. When `misses > max_age`, the
      track ends. Its id is not used again in the run.
   7. *Rows with no match.* Each such row starts a new track with the next id, in row order. A new
      track is in the output of its first frame.
7. **Update.** For each matched or new track, with its row: when the track has a `t_matched` and
   `0 < dt <= predict_max_gap_ms`, the velocity is the median, for x and for y, of the motion of
   the points that are not missing in the row and in the last matched row, divided by `dt`. The
   motion of a point is its place in the row minus its place in the last matched row, not minus
   its predicted place. Else the velocity is `(0, 0)`. With no point that is not missing in the
   two rows, the velocity is also `(0, 0)`. Then the track takes the `xy`, the `score` and the box
   of the row, `t_matched = t` and `misses = 0`.
8. **Side-free match.** The match does not read `side`. A changed side label does not break a
   track.
9. **Side vote.** On a sided port, the track adds the `side` of its row to its sides and keeps the
   last `side_vote_frames` of them. The output `side` of the row is the most common side of the
   track. With a tie, it is the tied side whose first item in the kept list is the earliest. The
   kept list holds the side of the frame, so the vote has a result from the first frame of a
   track: a present row with a side of 0 or 1 in the input has 0 or 1 in the output. A row side of
   -1 is not added. When the kept list of the track is empty, the output `side` is the `side` of
   the input. On a port that is not sided, the node copies `side`.
10. **Output.** Row `i` of the output is row `i` of the input, with the `track_ids` value of its
    track and the `side` of step 9. A padding row keeps -1. The output has the instance source and
    the `I` of the input. The output schema has `tracked: true` for a port after the node.
11. **Timing.** The timing span is `run`. Its time counts as glue time.
12. **Values.** A point with a NaN x or a NaN y is a missing point. The box, the point cost and the
    velocity do not use it. An infinite coordinate, and a score that is NaN or infinite, are out of
    scope: no node gives one, because a point is finite or missing and a score is in `[0, 1]`
    ([Graph](../graph.md#behaviour) item 8).
13. **Equal total costs.** When two or more assignments have the minimum total cost of step 6.5,
    the node can take any one of them. A tie order is out of scope: two totals are equal only when
    sums of float costs are exactly equal, and a tie order would fix the search order of a host.
    No vector has such a case.

## Validation rules

- [ ] `V-node.associate-1` `iou_weight + keypoint_weight` must be greater than 0. It is a rule of the params.
- [ ] `V-node.associate-2` When the input is not a sided port, `side_vote_frames` must be 1. The host checks this rule at load.
- [ ] `V-node.associate-3` In the running modes `video` and `live`, the `timestamp_ms` of each frame must be greater than the `timestamp_ms` of the frame before. The rule compares the frames of one camera, as `V-node.smooth_keypoints-3`. It is a rule of a call.

## Implementer guidance

- The Behaviour follows freemocap/skellytracker at commit
  `d683dda49d0ff009b5b60352cba8f0dacaf4767d`:
  [`hand_tracking_stage.py`](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/tracker/hand_tracking_stage.py#L18-L74)
  (the prediction, the tracks, the velocity and the vote) and
  [`track_association.py`](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/temporal_processing/track_association.py)
  (the costs, the assignment and the gate).
- The assignment of step 6.5 is the Hungarian method, for example
  `scipy.optimize.linear_sum_assignment` on the cost matrix. The reference module searches each
  assignment, which gives the same total cost. With equal totals (step 13), the reference module
  takes the first assignment of its search order. That order is not a rule.
- Upstream keeps `min_hits` in its config and does not read it for hands. The node has no such
  param.
- No value links a track of one camera to a track of another camera, or a hand to a person.
- Differences from upstream, on purpose: the side is an integer field, where upstream gives the
  text `left` or `right`. The point cost and the velocity ignore a missing point, where upstream
  has no missing hand point ([`proposal.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/tracker-pipelines/proposals/hand-side-associate-hands-output/proposal.md), part 5).
- The package work that part 6 of the record lists: the field `side` of the `keypoints` value and
  the mark of a sided port, the node from the reference module, the copy of `side` in each node
  that builds a `keypoints` value, the delivered type `HandKeypoints`, and the built-in file
  `mediapipe-hands-tasks` ([`proposal.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/tracker-pipelines/proposals/hand-side-associate-hands-output/proposal.md), part 6).

## Authoring guidance

- `keypoint_distance_px` is in pixels, so its best value depends on the image size and the hand
  size. On the public freemocap sample recording (720x1280, a hand box of 58 to 80 pixels), the
  defaults give 28 to 39 tracks for each camera in 222 frames, for the two hands of one person.
  With `keypoint_distance_px: 800` the count is 7 to 11
  ([ADR-A562](../decisions/entries/A562-hand-side-associate-hands-output.md), Evidence).
- On a mirrored image, the side label of MediaPipe is the opposite of the side of the subject. An
  application that gives a mirrored image can swap the sides
  ([Node: MediaPipe Tasks](mediapipe_tasks.md#behaviour)).

## Examples

The vector file [`node.associate.yaml`](../vectors/node.associate.yaml) holds the worked cases.
The example [`mediapipe-hands-tasks`](../examples/mediapipe-hands-tasks.pipeline.yaml) uses the
node:

```yaml
- id: tracked
  type: associate
  inputs: {keypoints: hands.keypoints}
```
