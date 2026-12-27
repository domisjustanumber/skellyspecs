---
id: node.union_boxes
title: Union-boxes node
kind: node
vectors: vectors/node.union_boxes.yaml
status: {spec: draft}
---

# Union-boxes node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A `union_boxes` node makes one list of boxes from the present rows of one or more `boxes` inputs. When two boxes overlap, the param `keep` says which of them stays: the earlier box of the list (`first`) or the later box (`last`). It is a glue node. A pipeline uses it to put the boxes of two or more sources in one list: for example the boxes of the previous frame and the boxes of a new detection, or the boxes of two detectors ([ADR-2JKJ](../decisions/entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md)).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `keep` | `Literal['first', 'last']` |  | required | no | The candidates that stay. `first`: each candidate of the first input, and each later candidate that overlaps no candidate that stays. `last`: each candidate that no later candidate overlaps. | ADR-2JKJ; MediaPipe HandAssociationCalculator (`first`) and AssociationCalculator (`last`) |
| `iou_threshold` | `float` | >= 0.0, <= 1.0 | `0.5` | yes | Two candidates overlap when the IoU of their upright boxes is greater than this value. | ADR-2JKJ; MediaPipe hand landmarker, min_tracking_confidence |
| `max_instances` | `int` | >= 1 | required | no | The number of instance rows `I` of the output. | ADR-2JKJ |
| `image_overlap_test` | `bool` |  | required | no | `true`: the overlap test in each running mode. `false`: no overlap test in the running mode `image`, where each candidate stays. | ADR-2JKJ; MediaPipe hand, face and pose landmarkers, stream mode |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `*` | input | `boxes` |
| `boxes` | output | `boxes` |
<!-- /node-table:ports -->

- `inputs` is a list of one or more port references, as for [`first_of`](first_of.md#fields). The input name `*` in the ports table stands for each item of the list. The items have no labels. Each item takes a `boxes` port. One item is sufficient.
- The inputs can have different instance sources and different `I`. An item can have the suffix `@prev`.
- `keep` gives the rule of Behaviour step 4: `first` or `last`. It has no default: each file writes the rule.
- `max_instances` is the `I` of the output. It has no default: a default of 1 removes rows with no error, so each file writes the value.
- `image_overlap_test` says if the node does the overlap test in the running mode `image` (Behaviour step 4). It has no default: the two values give different rows in that mode, so each file writes the value. A file with no `image_overlap_test` does not load. A run cannot change it.
- The order of the list has a meaning (Behaviour steps 2, 4 and 5). It is in the `pipeline_sha256` of the file, because the hash holds the `inputs` of each node ([Timing](../timing.md#behaviour) item 5).

## Behaviour

1. The node runs on each frame. An empty input does not stop it: the node reads it as a value with no present row. This is a rule of the node, as [Graph](../graph.md#behaviour) item 6 allows.
2. **Candidates.** A candidate is a present row of an input. The candidates are in the order of the list. The candidates of one input are in row order. A padding row is not a candidate.
3. **Overlap.** Two candidates overlap when the IoU of their upright boxes is greater than `iou_threshold`. The upright box of `(cx, cy, w, h, rotation)` has the corners `(cx - w/2, cy - h/2)` and `(cx + w/2, cy + h/2)`: the node does not use the rotation. The IoU is the [IoU](../../model-sidecars/post/object/selection-nms.md#iou) of the sidecar spec, in float64. The test is strict: an IoU equal to `iou_threshold` is not an overlap.
4. **Overlap rule.** The param `keep` gives the rule. **`keep: first`.** Each candidate of the first item of `inputs` stays: the node does no overlap test among them. Then, in candidate order, each candidate of a later item stays when it overlaps no candidate that stays. A candidate that stays can be an earlier candidate of the same item. A candidate that goes removes no candidate. With one item in `inputs`, each candidate stays. **`keep: last`.** The node removes each candidate that a later candidate overlaps. The later candidate can be a row of the same input, also of the first input. It can also be a candidate that the node removes. Thus the last candidate always stays. Neither rule is a non-maximum suppression: the node does not read a score. **The running mode `image`.** With `image_overlap_test: true`, the node does the overlap test in each running mode. With `image_overlap_test: false`, the node does no overlap test in the running mode `image`, and each candidate stays. In the running modes `video` and `live`, the param changes nothing.
5. **Output.** The output has `max_instances` rows: the candidates that stay, in candidate order, then padding rows. When more than `max_instances` candidates stay, the output has the first `max_instances` of them. The limit thus applies after step 4. Each row is a copy of its candidate: the box with its rotation, the `instance_score`, the `class_index` and the `track_ids` value. The node does not sort the rows. When no input has a present row, the output is empty.
6. **Instance source.** The node is the instance source of its output ([Graph](../graph.md#behaviour) item 8). A row index of the output is not an identity: a row can have another index on the next frame. The output schema has `tracked: false` for the output, also when each input has `tracked: true` ([Outputs](../outputs.md#fields)): the rows come from more than one source, and no `associate` node gave the ids of these rows. Two tracked inputs can hold the same id.
7. **Frames of the source.** For a rule that reads the last frame on which an instance source ran, a frame counts for this node when the node has one candidate or more on it. [Outputs](../outputs.md#behaviour) item 10 gives `detector_ran`.
8. The node keeps no state. An `@prev` input makes the pipeline stateful, as each `@prev` input does ([Running](../running.md#behaviour) item 5).
9. The timing span is `run`.

## Validation rules

- [ ] `V-node.union_boxes-1` The inputs whose `class_names` is not null must have equal `class_names` ([Outputs](../outputs.md#behaviour) item 5). The host checks this at load.

## Implementer guidance

- The vector file `tracker-pipelines/vectors/node.union_boxes.yaml` holds the cases of this node. `tools/make_vectors.py` runs the reference implementation `tracker-pipelines/reference/node_union_boxes.py` on them.
- The rule `keep: first` of step 4 is the rule of the `HandAssociationCalculator` of the hand landmarker of MediaPipe 1.2.2: it copies each rect of its base input, and then it adds each rect of its other input that overlaps no rect of its list. Its test is `>`. Its rectangle has the centre and the size of the rect, with no rotation. The graph gives it the hand rects of the previous frame as the base input, and its option `min_tracking_confidence` as the threshold, with the default 0.5. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc:82-113`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc#L82-L113); [`util/rectangle_util.cc:27-42`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/util/rectangle_util.cc#L27-L42), [`:55-56`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/util/rectangle_util.cc#L55-L56); [`tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc:312-319`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L312-L319))
- The rule `keep: last` of step 4 is the rule of the `AssociationCalculator` of MediaPipe 1.2.2: for each new element, it removes each element of its list that the new element overlaps, and then it adds the new element at the end. It does this also for the elements of its first list. Its test is `>`. Its rectangle has the centre and the size of the rect, with no rotation. The face landmarker and the pose landmarker of MediaPipe 1.2.2 use it, with the rects of the previous frame as the first input, the rects of the detector as the second input, and the option `min_tracking_confidence` as the threshold. The two graphs have the association only in their stream mode, as the hand graph: a pipeline that copies one of them writes `image_overlap_test: false`. (google-ai-edge/mediapipe [`calculators/util/association_calculator.h:130-202`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/association_calculator.h#L130-L202); [`calculators/util/association_norm_rect_calculator.cc:56-66`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/association_norm_rect_calculator.cc#L56-L66); [`tasks/cc/vision/face_landmarker/face_landmarker_graph.cc:491-512`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/face_landmarker/face_landmarker_graph.cc#L491-L512); [`tasks/cc/vision/pose_landmarker/pose_landmarker_graph.cc:359-379`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/pose_landmarker/pose_landmarker_graph.cc#L359-L379))
- The hand graph has the association only in its stream mode. In its other mode, each hand rect of the detector goes to the hand model, also when two of them overlap. A pipeline that copies that graph writes `image_overlap_test: false`. The first frame of a video has no tracked box either, and there that graph and this node do the test. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc:297-332`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L297-L332))
- The hand graph cuts the list two times to its number of hands: the hand rects of the detector before the association, and the list after it. Step 5 is the second cut. The first cut is the `max_instances` of the detector node. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_detector/hand_detector_graph.cc:342-346`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_detector/hand_detector_graph.cc#L342-L346); [`tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc:292-295`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L292-L295))
- Each of the two calculators computes the IoU in float32, on rects that are divided by the image size. A scale for each axis does not change an IoU. (google-ai-edge/mediapipe [`util/rectangle_util.cc:66-73`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/util/rectangle_util.cc#L66-L73))
- A host can do the rule `keep: first` in one loop over the candidates, with the list of the candidates that stay. For `keep: last`, a host can compute one IoU matrix of the candidates: a candidate stays when no later candidate has an IoU with it that is greater than the threshold.
- When the session of a detector runs for another camera of the batch, the detector outputs of a camera whose `run_if` flag is false are empty ([Graph](../graph.md#behaviour) item 6). Thus the detector gives this node no candidate for that camera.
- The reference model refuses the load case of [Graph](../graph.md#behaviour) item 8: a `hold_boxes` node with `previous: <union>.boxes@prev` and `current: <union>.boxes` at `I` > 1 fails with `V-node.hold_boxes-3`. The vector files of `hold_boxes` and `gate` hold load cases for it. It does not check `V-node.union_boxes-1`, which needs the class names of the sidecars: a host tests that rule. No vector case holds `detector_ran` of this node ([Outputs](../outputs.md#behaviour) item 10), because it needs a run: a host tests it.

## Authoring guidance

- Put the boxes of the previous frame first and the boxes of the new detection last. With `keep: first`, a box of the previous frame stays, and a new detection that overlaps it goes. With `keep: last`, the new detection replaces the box that it overlaps. When more candidates stay than `max_instances`, the rows of an earlier item come first.
- Give the detector node the `max_instances` of this node. The hand landmarker of MediaPipe cuts the boxes of its detector to its number of hands before the association. A detector node with more rows can thus give a hand that MediaPipe does not give.
- Write `image_overlap_test: true`, unless the upstream program of the pipeline does no overlap test on a single image. In the running mode `image`, each `@prev` value is empty, so a node of a loop then has only the candidates of the new detection. Write `false` only when a source line of the upstream program shows that rule. The hand, the face and the pose landmarker of MediaPipe 1.2.2 are such programs (Implementer guidance).
- To give the instances a track id, put an [`associate`](associate.md) node after the model that takes the boxes. The rows of this node change their index from frame to frame.
- For the boxes of the previous frame, take the `@prev` value of the keypoints of the model, not of a node after it that holds or smooths a row. Such a node can keep an instance that the model lost.
- With one input and `keep: first`, the node removes no box. It only makes the rows a new instance source with `max_instances` rows. With one input and `keep: last`, the node removes the overlapping boxes of one detection. The rows of a detector are in descending score, so of two rows that overlap, the row with the lower score stays. Thus the node is not an NMS. For an NMS, use the `nms` selection of the sidecar of the detector ([NMS selection](../../model-sidecars/post/object/selection-nms.md#behaviour)).

## Examples

The boxes of two detectors in one list. A box of the second detector stays only when it overlaps no box that stays. The node ids and the values are examples: no upstream program gives them.

```yaml
  - id: persons
    type: union_boxes
    inputs: [person_a.boxes, person_b.boxes]
    params: {keep: first, iou_threshold: 0.5, max_instances: 8, image_overlap_test: true}
```

The boxes of the previous frame, and then the boxes of a new detection, as the hand landmarker of MediaPipe 1.2.2 has them (Implementer guidance):

```yaml
  - id: roi
    type: union_boxes
    inputs: [next_roi.boxes, palm_roi.boxes]
    params: {keep: first, iou_threshold: 0.5, max_instances: 4, image_overlap_test: false}
```
