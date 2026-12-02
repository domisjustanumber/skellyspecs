# Node proposal: hand side, the node `associate` and the output `hands`

This proposal uses ASD-STE100 Simplified Technical English.

The owner of skellytracker decided the design on 2026-12-02. Each choice that the owner did not
make is under the heading "Open points" at the end.

## Header

| Field | Value |
|---|---|
| Title | Hand side, the node `associate` and the output `hands` |
| Slug | `hand-side-associate-hands-output` |
| Date | 2026-12-02 |
| Exporter repo | `none` |
| Exporter commit | `none` |
| Sections | `node.associate` (new), `node.mediapipe_tasks` |

This proposal also changes two sections that are not node sections: `pipeline.graph` and
`pipeline.outputs`. The node changes give nothing without them: no output key delivers hand points
today. The session that lands the proposal decides if the two sections go in this proposal or in a
second one with `depends_on`.

## 1. Gap

The pipeline: hands only. One MediaPipe Hand Landmarker on the full frame of each camera, for hands
that are large in the image, with no body model and an unknown number of people. It replaces the
upstream preset `mediapipe_hands` of freemocap/skellytracker, branch `development`
([`tracker_presets.py` lines 105 to 116](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/tracker/tracker_presets.py#L105-L116)).

The file that must load and run:

```yaml
schema_version: "<the spec version of this change>"
pipeline_id: mediapipe-hands-tasks
source: {name: skellytracker, version: "<the same version>"}
description: |-
  Hands only. One MediaPipe Hand Landmarker on the full frame of each camera, for up to 4 hands.
  Each hand has a side and a track id for each camera. No body model.
nodes:
  - id: hands
    type: mediapipe_tasks
    inputs: {image: frame.image}
    params: {variant: hand, max_instances: 4}
  - id: tracked
    type: associate
    inputs: {keypoints: hands.keypoints}
outputs:
  hands: tracked.keypoints
```

The current spec cannot express it:

1. **No output key.** `V-pipeline.outputs-1` allows only `wholebody`, `holistic` and `boxes`.
   `V-pipeline.outputs-4` refuses the `hand` variant as `wholebody` (no group `body`).
2. **No side.** The `hand` variant gives 21 points for each row. The node does not read the
   handedness label of MediaPipe.
3. **No identity.** Each `track_ids` value is -1, and the spec has no `associate` node type
   (Graph, Behaviour item 8).
4. **No delivered identity.** The delivered keypoints have no `track_ids`.

Measured on the skellytracker working branch, commit `99d8fea7d32102c44ebafef4c9aca41caa209584` (Windows, CPU, MediaPipe 1.2.2, no inference): a file with the
`hand` variant and `max_instances: 8` loads only with a `boxes` output or a tap. `outputs: {hands:
...}` fails with `V-pipeline.outputs-1`.

## 2. Spec change

### 2.1 Sections

| File | Change |
|---|---|
| `tracker-pipelines/nodes/associate.md` | New section `node.associate` |
| `tracker-pipelines/nodes/mediapipe_tasks.md` | The `hand` variant sets `side` |
| `tracker-pipelines/graph.md` | The field `side` of a `keypoints` row; `track_ids` from `associate` |
| `tracker-pipelines/outputs.md` | The output key `hands`, its delivered value, the schema field `sided` |
| `tracker-pipelines/taps.md` | A `keypoints` line holds `side` and `track_id`, and a replay reads them |
| `tracker-pipelines/README.md` | The section map gets the row of `node.associate`, and the rule list gets its three rules |
| `tracker-pipelines/decisions/open-work.md` | The items "Multi-person identity" and "Side label in `assign_keypoints`" change |
| `tracker-pipelines/examples/mediapipe-hands-tasks.pipeline.yaml` | New example: the file of part 1 |

### 2.2 Params and ports

**`mediapipe_tasks`:** no new param and no new port.

**`associate`:**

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

| Port | Direction | Type |
|---|---|---|
| `keypoints` | input | `keypoints` |
| `keypoints` | output | `keypoints` |

Change of `tracker-pipelines/reference/pipeline_config.py`, as text:

- A params model `AssociateParams` with the eight params above.
- A node class for the type `associate` with the input `keypoints` (required, `keypoints`) and the
  output `keypoints` (`keypoints`).
- `OUTPUT_TYPES` gets `"hands": "keypoints"`.
- `associate` is not in the list of `V-pipeline.graph-11`: its input can have `I` > 1.

### 2.3 Behaviour

#### `graph.md`, Behaviour item 8

A new bullet after the bullet of `class_index`:

```text
Each `keypoints` row carries a `side`: 0 for a left hand, 1 for a right hand, and -1 for a row
that is not one hand or has no side label. The instance source sets it. A `mediapipe_tasks` node
with the variant `hand` gives the side of each present row
([Node: MediaPipe Tasks](nodes/mediapipe_tasks.md#behaviour)). Each other instance source gives
-1. Each other node copies the value of the row from its input, as it copies the
`instance_score`. An `associate` node can change it
([Node: associate](nodes/associate.md#behaviour) step 9). A padding row has -1. A port whose
instance source gives a side is a sided port.
```

The last bullet changes. The wording of today:

```text
Each `track_ids` value is -1. This version tracks one person. Each input of `smooth_boxes`,
`smooth_keypoints` and `redetect_trigger`, and each `@prev` input, must have `I` = 1
(`V-pipeline.graph-11`). When the instance source sees two persons, row 0 can still change from
one person to the other between frames. This version has no `associate` node type (skellytracker
ADR-TH8E).
```

becomes

```text
Each `track_ids` value is -1 without an `associate` node. An `associate` node gives each present
row of its output a track id ([Node: associate](nodes/associate.md#behaviour)). The ids are local
to one camera. Each node after it copies the `track_ids` value of the row, as it copies the
`instance_score`. Each input of `smooth_boxes`, `smooth_keypoints` and `redetect_trigger`, and
each `@prev` input, must have `I` = 1 (`V-pipeline.graph-11`). The input of an `associate` node
can have `I` > 1. Without an `associate` node, when the instance source sees two persons, row 0
can still change from one person to the other between frames.
```

`V-pipeline.graph-11` keeps its wording.

Item 6, the list of the nodes that read an empty required input, adds: "`associate` counts an empty
input as a frame with no match".

#### `nodes/mediapipe_tasks.md`, Behaviour

A new bullet:

```text
The variant `hand` sets the `side` of each present row from the first category of the handedness
result of that hand: `Left` gives 0 and `Right` gives 1. MediaPipe gives a label for each found hand, so each present
row of the variant `hand` has the side 0 or 1, never -1. The node does not change the label for a
mirrored image, and it drops the score of the label. MediaPipe gives the label for the hand of
the subject in a mirrored image. The side is not verified for an image that is not mirrored. The
variants `body`, `face` and `holistic` give -1. The output of the variant `hand` is a sided port
([Graph](../graph.md#behaviour) item 8).
```

The groups table does not change: the `hand` variant keeps one group `<node id>` with 21 points.

#### `nodes/associate.md`, Behaviour (new)

An `associate` node gives each row of a `keypoints` value an identity across frames. It keeps the
rows, their order and their values. It fills `track_ids`. On a sided port it also votes the `side`.

1. **Running mode.** In the running mode `image`, the output is the input, and the node keeps no
   state: each `track_ids` value stays -1. In `video` and `live`, the node is stateful, with one
   state for each camera.
2. **Empty input.** An empty input does not stop the node. It is a frame with no present row: each
   track gets no match (step 6), and the output is empty.
3. **Time.** `t` is the `timestamp_ms` of the frame. `timestamp_ms` must increase
   (`V-node.associate-3`).
4. **State.** The state of one camera is a list of tracks, in the order of their ids, and the next
   id, which starts at 0. A track has: its id, the `xy` and the `score` of its last matched row,
   the box of that row, the time `t_matched` of that match, a velocity `(vx, vy)` in pixels per
   millisecond, the count `misses`, and the sides of its last `side_vote_frames` matches.
5. **Box.** The box of a row is the smallest upright box `(x1, y1, x2, y2)` that holds each point
   of the row that is not missing. A present row with no such point is a candidate for no match:
   its `track_ids` value is -1.
6. **Match.** For each frame:
   1. *Predict.* For each track, `dt = t - t_matched`. When `0 < dt <= predict_max_gap_ms`, the
      predicted points and the predicted box are the last ones, moved by `(vx * dt, vy * dt)`. Else
      they are the last ones.
   2. *Box cost.* For each pair of a track and a candidate row: `1 - IoU` of the predicted box and
      the box of the row. The IoU is 0 when the union has no area.
   3. *Point cost.* The shared points of a pair are the points with the same name whose score is
      `>= keypoint_min_score` in the track and in the row. The cost is the mean distance of the
      shared points, between the predicted points and the row, divided by `keypoint_distance_px`,
      and at most 1. A pair with no shared point has no point cost.
   4. *Match cost.* `(iou_weight * box cost + keypoint_weight * point cost) / (iou_weight +
      keypoint_weight)`. A pair with no point cost has the box cost as its match cost.
   5. *Assignment.* The node finds the assignment of tracks to candidate rows with the minimum
      total match cost. Each track has at most one row, and each row has at most one track. A pair
      of the assignment with a match cost `> max_match_cost` is not a match.
   6. *Tracks with no match.* `misses` of the track increases by 1. When `misses > max_age`, the
      track ends. Its id is not used again in the run.
   7. *Rows with no match.* Each such row starts a new track with the next id, in row order. A new
      track is in the output of its first frame.
7. **Update.** For each matched or new track, with its row: when the track has a `t_matched` and
   `0 < dt <= predict_max_gap_ms`, the velocity is the median, for x and for y, of the motion of
   the points that are not missing in the row and in the last matched row, divided by `dt`. Else
   the velocity is `(0, 0)`. Then the track takes the `xy`, the `score` and the box of the row,
   `t_matched = t` and `misses = 0`.
8. **Side-free match.** The match does not read `side`. A changed side label does not break a
   track.
9. **Side vote.** On a sided port, the track adds the `side` of its row to its sides and keeps the
   last `side_vote_frames` of them. The output `side` of the row is the most common side of the
   track. With a tie, it is the tied side that is the oldest in the kept list. The kept list
   holds the side of the frame, so the vote has a result from the first frame of a track: a
   present row with a side of 0 or 1 in the input has 0 or 1 in the output. A row side of -1 is
   not added. On a port that is not sided, the node copies `side`.
10. **Output.** Row `i` of the output is row `i` of the input, with the `track_ids` value of its
    track and the `side` of step 9. A padding row keeps -1. The output has the instance source and
    the `I` of the input. The output schema has `tracked: true` for a port after the node.
11. **Timing.** The timing span is `run`. Its time counts as glue time.

Implementer guidance of the section:

- The assignment of step 6.5 is the Hungarian method, for example
  `scipy.optimize.linear_sum_assignment` on the cost matrix. The reference module searches each
  assignment, which gives the same total cost. With equal totals (step 13), the reference module
  takes the first assignment of its search order. That order is not a rule.
- Upstream keeps `min_hits` in its config and does not read it for hands. The node has no such
  param.
- No value links a track of one camera to a track of another camera, or a hand to a person.

12. **Values.** A point with a NaN x or a NaN y is a missing point. The box, the point cost and the
    velocity do not use it. An infinite coordinate, and a score that is NaN or infinite, are out of
    scope: no node gives one, because a point is finite or missing and a score is in `[0, 1]`
    (Graph, Behaviour item 8).
13. **Equal total costs.** When two or more assignments have the minimum total cost of step 6.5,
    the node can take any one of them. A tie order is out of scope: two totals are equal only when
    sums of float costs are exactly equal, and a tie order would fix the search order of a host.
    No vector has such a case.

#### `taps.md`

The row `keypoints` of the table of the file forms adds:

```text
`side` is the `side` of the row. `track_id` is the `track_ids` value of the row.
```

Behaviour item 3 (Replay) adds:

```text
A `keypoints` line gives the `side` of its row from its `side`, and the `track_ids` value of its
row from its `track_id`. A line with no `side` key gives -1. A line with no `track_id` key gives -1.
```

A `boxes` line does not change. A `boxes` value has no `associate` node, so each of its `track_ids`
values is -1 in a record and in a replay.

#### `README.md` and `decisions/open-work.md`

The section map gets this row, after the row of `node.assign_keypoints`:

```text
| `node.associate` | [nodes/associate.md](nodes/associate.md) | node |
```

The list of the rules gets this line:

```text
- [Associate node](nodes/associate.md#validation-rules): `V-node.associate-1` to `V-node.associate-3`.
```

In the open work, the item "Multi-person identity" becomes:

```text
- **Multi-person identity.** An `associate` node gives the rows of a `keypoints` value a track id
  for each camera ([Node: associate](../nodes/associate.md#behaviour)). The smoothers, `redetect_trigger`
  and each `@prev` input still need `I` = 1 (`V-pipeline.graph-11`). A later change removes that
  limit. No value links a track of one camera to a track of another camera.
```

The item "Side label in `assign_keypoints`" keeps its text and adds: "A `keypoints` row of the
variant `hand` of `mediapipe_tasks` now has the field `side`. `assign_keypoints` does not read it
yet." The landing session can change the wording of the two open-work items.

#### `outputs.md`

The delivered value of the new key `hands` (`HandKeypoints`): the fields of `CanonicalKeypoints`,
and:

| Field | Shape | Description |
|---|---|---|
| `side` | `(I,)` | The side of each row: 0 left, 1 right, -1 for a padding row or no label. |
| `track_ids` | `(I,)` | The track id of each row. -1 for a padding row, and for each row without an `associate` node. |

The sentence "The delivered keypoints have no `raw_score` and no `track_ids`" becomes "The
delivered keypoints of `wholebody` and `holistic` have no `raw_score`, no `side` and no
`track_ids`. The delivered keypoints of `hands` have `side` and `track_ids`, and no `raw_score`."

The table of the padding values gets `side` in the row of -1. The table of the port value gets the
row `side` `(I,)`. The table of the result of one camera names `hands` beside `wholebody`,
`holistic` and `boxes`.

The output schema gets one field:

| Field | Description |
|---|---|
| `sided` | True when the port is a sided port (Graph, Behaviour item 8). Only for `keypoints`. |

Behaviour item 6 gets a bullet: "`hands` gives the canonical form of the `keypoints` value, with
the `side` and the `track_ids` of each row. The group of a `mediapipe_tasks` node has a null
`landmark_schema`, so its points pass through with their names, for example `hands/wrist`. `hands`
gives no warning `output_group_without_landmark_schema`."

### 2.4 Validation rules

- `V-pipeline.outputs-1` changes: "Each key must be `wholebody`, `holistic` or `boxes`" becomes
  "Each key must be `wholebody`, `holistic`, `hands` or `boxes`".
- `V-pipeline.outputs-4` adds: "`hands` must name a `keypoints` port. The port must be a sided
  port, and it must have exactly one group. The host checks this at load."
- `V-node.associate-1` (new): `iou_weight + keypoint_weight` must be greater than 0.
- `V-node.associate-2` (new): when the input is not a sided port, `side_vote_frames` must be 1. The
  host checks this rule at load.
- `V-node.associate-3` (new): in the running modes `video` and `live`, the `timestamp_ms` of each
  frame must be greater than the `timestamp_ms` of the frame before, for each camera, as
  `V-node.smooth_keypoints-3`.

### 2.5 Changelog row

| Area | Change | Driven by | Section |
|---|---|---|---|
| Graph, outputs, nodes, example | A `keypoints` row has the new field `side` (0 left, 1 right, -1 none). The variant `hand` of `mediapipe_tasks` sets it from the MediaPipe handedness label. New node type `associate`: it gives each row a track id for each camera, from a match of boxes and points with the Hungarian method, and it votes the side over the last frames of a track. Its input can have `I` > 1. New output key `hands`, for a sided port with one group: its delivered value has `side` and `track_ids`. New output schema field `sided`. New example `mediapipe-hands-tasks`. | owner decision 2026-12-02; the new entry of this proposal | Node: associate (`nodes/associate.md`) |

## 3. Reference implementation

`reference/node_associate.py`: the steps 1 to 10 of the node, on lists. A bundle module cannot
import SciPy, so the module finds the minimum total cost by a search of each assignment. A host
uses the Hungarian method.

## 4. Vectors

`vectors/node.associate.yaml`: 12 cases. `fill` of `tools/make_vectors.py` of skellyspecs
(`bb3590b`) wrote each `expect` on 2026-12-02 with no problem. The file is `unverified`: no
independent implementation ran the cases, because the skellytracker node is not written yet. The
first two cases give the ids and the sides that the two upstream tests assert. The subjects of the
cases:

1. **Three hands, order and sides** ([upstream test, lines 14 to 23](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/tests/test_independent_hands.py#L14-L23)): hands at x = 10
   (right), 300 (left), 600 (right) get the ids 0, 1, 2. The frame `[c, a]` gives `[2, 0]`. The
   frame `[b, c, a]` gives the ids `[1, 2, 0]` and the sides `[left, right, right]`. Then the hand
   `a` with the label `left` keeps the id 0 and the side `right` (the vote).
2. **Two right hands that cross** ([upstream test, lines 39 to 46](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/tests/test_independent_hands.py#L39-L46)): five frames, 33 ms apart. The row order
   reverses at frame 3. The ids follow the hands: `[0, 1]`, `[0, 1]`, `[0, 1]`, `[1, 0]`, `[1, 0]`.
3. **A track ends:** a hand with no match on `max_age + 1` frames ends, and the same hand then gets
   a new id.
4. **The cost gate:** a row far from each track (match cost > `max_match_cost`) starts a new track.
5. **An empty input** is a frame with no match, and the output is empty.
6. **The running mode `image`:** the output is the input.
7. **A port that is not sided:** `side` stays -1, and `side_vote_frames: 5` fails with
   `V-node.associate-2`.

`mediapipe_tasks` has no vectors (`vectors: null`). skellytracker adds a test: the `hand` variant
on the test image gives a present row with `side` 0 or 1, and each padding row has -1.

## 5. Evidence

- **The upstream behaviour** (freemocap/skellytracker, commit `d683dda49d0ff009b5b60352cba8f0dacaf4767d`):
  - [`hand_tracking_stage.py` lines 18 to 74](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/tracker/hand_tracking_stage.py#L18-L74):
    the prediction, the tracks, the velocity and the vote;
  - [`track_association.py`](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/temporal_processing/track_association.py): the costs, the
    assignment and the gate;
  - [`multi_person_config.py` lines 29 to 33](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/temporal_processing/multi_person_config.py#L29-L33):
    the defaults;
  - [`mediapipe_hand_detector.py` lines 120 to 135](https://github.com/freemocap/skellytracker/blob/d683dda49d0ff009b5b60352cba8f0dacaf4767d/skellytracker/core/detectors/keypoint_detectors/mediapipe/hands/mediapipe_hand_detector.py#L120-L135):
    the label and the growing capacity.
- **Differences from upstream, on purpose:**
  - The capacity is fixed (`max_instances`). Upstream doubles it when a frame is full.
  - The side is an integer field. Upstream gives the text `left` or `right`.
  - The point cost and the velocity ignore a missing point. Upstream has no missing hand point.
- **Measured** (Windows, CPU, MediaPipe 1.2.2, the skellytracker working branch at commit
  `99d8fea7d32102c44ebafef4c9aca41caa209584`, the `hand` runner of the node, 2026-12-02):
  - `HandLandmarker` gives no visibility and no presence for a point (both None). The node gives
    the score 1.0, so each found point passes `keypoint_min_score`.
  - The public freemocap sample recording, one person, 3 cameras, 222 frames each, mode `VIDEO`:
    with `max_instances: 2`, 24 to 35 % of the frames have 2 hands, and a frame takes 18 to 19 ms
    (mean). With `max_instances: 8`, the mean is 24 to 29 ms, and some frames have 3 hands.
- **Not measured:** `max_instances: 4`, the track-id switches and the side flips on a recording.

## 6. skellytracker implementation proposal

- `core/pipelines/values.py`: `InstanceKeypoints.side` `(I,)` int64, -1 in `empty()`;
  `PortInfo.sided`.
- `core/pipelines/_runtime/mediapipe_tasks.py`: the `hand` variant fills `side` and sets `sided`.
- `core/pipelines/_runtime/node_associate.py`: the node, from the reference module.
- The nodes that build a `keypoints` value copy `side`: `assign_keypoints`, `gate`, `merge`,
  `smooth_keypoints`, and the `onnx_model` node (-1).
- `core/pipelines/config.py`: `AssociateParams`, the node type, `OUTPUT_TYPES["hands"]`.
- `core/pipelines/canonical.py`: `HandKeypoints`, and the run converts the output `hands`.
- `core/model_zoo/pipelines/mediapipe-hands-tasks.pipeline.yaml`, and the docs site page of the
  built-in pipelines.
- Tests: the vectors of `associate`, the node test of the `hand` variant, a load test and a run
  test of the built-in file on the test recording (CPU).

## 7. Pipeline impact

No pipeline file becomes invalid. No file in `tracker-pipelines/examples/`, in
`core/model_zoo/pipelines/` or in freemocap uses the variant `hand` (searched 2026-12-02). A file
with no `associate` node and no `hands` key gets the same delivered values as today. Each line of
a recorded `keypoints` value gets two more keys, `side` and `track_id`.

## 8. Alternatives considered

- **Two groups `right_hand` and `left_hand` for a hand row, 42 columns.** It needs no new field.
  The owner refused it: a hand model gives its points and a side label, as MediaPipe does.
- **A param `sides` of the `hand` variant.** Refused: the side is always wanted, and no file uses
  the form without it.
- **A side score.** Refused: upstream reads only the label, and after the vote the score of the
  frame can disagree with the voted side.
- **A text side (`"left"`, `"right"`).** Refused: each other array of the value is a number array.
- **The side vote as its own node type.** Refused: the vote needs the track, so the node works only
  behind `associate`.
- **A capacity that grows.** Refused: `I` is fixed for the run, and each frame has the same shapes.
- **A mirror param.** Refused for now: upstream has none, and an application can swap the sides.
- **`track_ids` and `side` in the delivered value of `wholebody` and `holistic`.** Not in this
  change: this version tracks one person there.

## Open points

The owner did not decide these. Each one is my choice in the text above.

1. **The running mode `image`:** `associate` passes its input and gives no id, as `smooth_keypoints`
   does.
2. **`hands` without `associate`:** the key `hands` accepts a sided port with no `associate` node.
   Each `track_ids` value is then -1.
3. **`V-node.associate-2`:** on a port that is not sided, the file must write `side_vote_frames: 1`.
   The other way is to ignore the param there.
4. **Names:** the delivered type `HandKeypoints` and the schema field `sided`.
5. **A row with no point:** it gets no track.
6. **`taps.md`:** a replay of a line with no `side` key or no `track_id` key gives -1. The other way
   is to refuse such a line.
7. **Sections outside `node.*`:** the manifest lists only `node.<type>` sections, because the tool
   refuses a mix. Part 2 gives the text of `pipeline.graph`, `pipeline.outputs` and `pipeline.taps`
   as places of this one contract unit. The owner decides if they land with this proposal.
8. **The spec version** of the change.
9. **Equal total costs:** step 13 puts a tie order out of scope. The node `assign_keypoints` has
   one.
10. **The static check:** `pack --dry-run` of `tools/intake_bundle.py` of skellyspecs (`bb3590b`)
    gave no finding on 2026-12-02.
