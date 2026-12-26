---
id: node.union_boxes
title: Union-boxes node
kind: node
vectors: vectors/node.union_boxes.yaml
status: {spec: draft}
---

# Union-boxes node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A `union_boxes` node makes one list of boxes from the present rows of one or more `boxes` inputs. When two boxes overlap, the box that is later in the list stays. It is a glue node. A pipeline uses it to put the boxes of the previous frame and the boxes of a new detection in one list, or to remove the overlapping boxes of one detection ([ADR-2JKJ](../decisions/entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md)).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `keep` | `Literal['last']` |  | required | no | The candidate that stays when two candidates overlap. `last`: the later candidate. | ADR-2JKJ; MediaPipe AssociationCalculator |
| `iou_threshold` | `float` | >= 0.0, <= 1.0 | `0.5` | yes | Two candidates overlap when the IoU of their upright boxes is greater than this value. | ADR-2JKJ; MediaPipe hand graph of 2020, min_similarity_threshold |
| `max_instances` | `int` | >= 1 | required | no | The number of instance rows `I` of the output. | ADR-2JKJ |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `*` | input | `boxes` |
| `boxes` | output | `boxes` |
<!-- /node-table:ports -->

- `inputs` is a list of one or more port references, as for [`first_of`](first_of.md#fields). The input name `*` in the ports table stands for each item of the list. The items have no labels. Each item takes a `boxes` port. One item is sufficient.
- The inputs can have different instance sources and different `I`. An item can have the suffix `@prev`.
- `keep` gives the rule of Behaviour step 4. It has one value, `last`, and no default: each file writes the rule.
- `max_instances` is the `I` of the output. It has no default: a default of 1 removes rows with no error, so each file writes the value.
- The order of the list has a meaning (Behaviour steps 2, 4 and 5). It is in the `pipeline_sha256` of the file, because the hash holds the `inputs` of each node ([Timing](../timing.md#behaviour) item 5).

## Behaviour

1. The node runs on each frame. An empty input does not stop it: the node reads it as a value with no present row. This is a rule of the node, as [Graph](../graph.md#behaviour) item 6 allows.
2. **Candidates.** A candidate is a present row of an input. The candidates are in the order of the list. The candidates of one input are in row order. A padding row is not a candidate.
3. **Overlap.** Two candidates overlap when the IoU of their upright boxes is greater than `iou_threshold`. The upright box of `(cx, cy, w, h, rotation)` has the corners `(cx - w/2, cy - h/2)` and `(cx + w/2, cy + h/2)`: the node does not use the rotation. The IoU is the [IoU](../../model-sidecars/post/object/selection-nms.md#iou) of the sidecar spec, in float64. The test is strict: an IoU equal to `iou_threshold` is not an overlap.
4. **`keep: last`.** The node removes each candidate that a later candidate overlaps. The later candidate can be a row of the same input. It can also be a candidate that the node removes. Thus the last candidate always stays. This is not a non-maximum suppression: the node does not read a score.
5. **Output.** The output has `max_instances` rows: the candidates that stay, in candidate order, then padding rows. When more than `max_instances` candidates stay, the output has the first `max_instances` of them. The limit thus applies after step 4. Each row is a copy of its candidate: the box with its rotation, the `instance_score`, the `class_index` and the `track_ids` value. The node does not sort the rows. When no input has a present row, the output is empty.
6. **Instance source.** The node is the instance source of its output ([Graph](../graph.md#behaviour) item 8). A row index of the output is not an identity: a row can have another index on the next frame. The output schema has `tracked: false` for the output, also when each input has `tracked: true` ([Outputs](../outputs.md#fields)): the rows come from more than one source, and no `associate` node gave the ids of these rows. Two tracked inputs can hold the same id.
7. **Frames of the source.** For a rule that reads the last frame on which an instance source ran, a frame counts for this node when the node has one candidate or more on it. [Outputs](../outputs.md#behaviour) item 10 gives `detector_ran`.
8. The node keeps no state. An `@prev` input makes the pipeline stateful, as each `@prev` input does ([Running](../running.md#behaviour) item 5).
9. The timing span is `run`.

## Validation rules

- [ ] `V-node.union_boxes-1` The inputs whose `class_names` is not null must have equal `class_names` ([Outputs](../outputs.md#behaviour) item 5). The host checks this at load.

## Implementer guidance

- The vector file `tracker-pipelines/vectors/node.union_boxes.yaml` holds the cases of this node. `tools/make_vectors.py` runs the reference implementation `tracker-pipelines/reference/node_union_boxes.py` on them.
- Step 4 is the rule of the MediaPipe `AssociationCalculator`: for each new element, it removes each element of its list that the new element overlaps, and then adds the new element at the end. It does this also for the elements of the first list. Its test is `>`. Its rectangle has the centre and the size of the rect, with no rotation. The hand graph of 2020 uses the threshold 0.5. (google-ai-edge/mediapipe [`calculators/util/association_calculator.h:137-211`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_calculator.h#L137-L211); [`calculators/util/association_norm_rect_calculator.cc:56-67`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_norm_rect_calculator.cc#L56-L67); [`graphs/hand_tracking/multi_hand_tracking_desktop_live.pbtxt:81-91`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/multi_hand_tracking_desktop_live.pbtxt#L81-L91))
- That calculator computes the IoU in float32, on rects that are divided by the image size. A scale for each axis does not change an IoU. It has no limit on its output. (google-ai-edge/mediapipe [`calculators/util/association_calculator.h:32-41`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_calculator.h#L32-L41))
- A host can compute one IoU matrix of the candidates. A candidate stays when no later candidate has an IoU with it that is greater than the threshold.
- When the session of a detector runs for another camera of the batch, the detector outputs of a camera whose `run_if` flag is false are empty ([Graph](../graph.md#behaviour) item 6). Thus the detector gives this node no candidate for that camera.
- The reference model refuses the load case of [Graph](../graph.md#behaviour) item 8: a `hold_boxes` node with `previous: <union>.boxes@prev` and `current: <union>.boxes` at `I` > 1 fails with `V-node.hold_boxes-3`. The vector files of `hold_boxes` and `gate` hold load cases for it. It does not check `V-node.union_boxes-1`, which needs the class names of the sidecars: a host tests that rule. No vector case holds `detector_ran` of this node ([Outputs](../outputs.md#behaviour) item 10), because it needs a run: a host tests it.

## Authoring guidance

- Put the boxes of the previous frame first and the boxes of the new detection last. The new detection then replaces the box that it overlaps. When more candidates stay than `max_instances`, the rows of an earlier item come first.
- To give the instances a track id, put an [`associate`](associate.md) node after the model that takes the boxes. The rows of this node change their index from frame to frame.
- For the boxes of the previous frame, take the `@prev` value of the keypoints of the model, not of a node after it that holds or smooths a row. Such a node can keep an instance that the model lost.
- With one input, the node removes the overlapping boxes of one detection. The rows of a detector are in descending score, so of two rows that overlap, the row with the lower score stays. Thus the node is not an NMS. For an NMS, use the `nms` selection of the sidecar of the detector ([NMS selection](../../model-sidecars/post/object/selection-nms.md#behaviour)).

## Examples

The boxes of the previous frame, and then the boxes of a new detection:

```yaml
  - id: roi
    type: union_boxes
    inputs: [next_roi.boxes, palm_roi.boxes]
    params: {keep: last, iou_threshold: 0.5, max_instances: 3}
```
