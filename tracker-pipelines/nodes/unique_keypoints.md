---
id: node.unique_keypoints
title: Unique-keypoints node
kind: node
vectors: vectors/node.unique_keypoints.yaml
status: {spec: draft}
---

# Unique-keypoints node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A `unique_keypoints` node makes the rows of a `keypoints` value unique. A row whose points are near the points of an earlier row is a duplicate: the node makes it a padding row. It is a glue node. A pipeline uses it after a top-down keypoint model that can find one instance in two boxes, for example one person or one hand ([ADR-RQ86](../decisions/entries/RQ86-unique-keypoints-node.md)).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `base_points` | `list[str]` | length >= 2 | required | no | Two or more point names of the input. The base length of a row is the largest distance between two of them that are not missing. | ADR-RQ86 |
| `distance_ratio` | `float` | > 0.0 | required | yes | A point is near when its two positions are nearer than this ratio times the larger base length of the two rows. | ADR-RQ86 |
| `min_points` | `int` | >= 1 | required | no | A row is a duplicate only when this number of points or more are near. | ADR-RQ86 |
| `iou_threshold` | `float` | >= 0.0, <= 1.0 | required | yes | A row is a duplicate only when the IoU of the two point boxes is greater than this value. | ADR-RQ86 |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `keypoints` | input | `keypoints` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

- `keypoints` is required. An input can have the suffix `@prev`.
- `base_points` names two or more points of the input, each as `<group>/<point>`. The base length of a row is the scale of its instance (Behaviour step 3). Name points that are far from each other in each pose of the instance, for example the two shoulders of a body.
- No param has a default: each file writes the four values. They are facts of the pipeline that the file copies, and a default hides them.
- `distance_ratio` and `iou_threshold` can change during the run. `base_points` and `min_points` cannot: a load rule checks them.

## Behaviour

1. The node runs when `keypoints` is not empty ([Graph](../graph.md#behaviour) item 6). In each running mode it does the same steps: it compares only the rows of one frame.
2. **Candidates.** A candidate is a present row of the input, in row order. A padding row is not a candidate, and it stays a padding row.
3. **Base length.** The base length of a row is the largest distance between two of its `base_points` that are not missing, in source-image pixels: the node takes each pair of them. With two such points, it is the distance between them. A missing base point does not stop the test. A row has no base length only when fewer than two of its base points are not missing ([Graph](../graph.md#behaviour) item 8).
4. **Point box.** The point box of a row is the box along the image axes around its points that are not missing: from the smallest `x` and `y` to the largest `x` and `y`.
5. **Near points.** For two rows `a` and `b`, the limit is `distance_ratio` times the larger of their two base lengths. A point index is near when the point is not missing in `a` and in `b`, and the distance between the two positions is less than the limit. The test is strict: a distance equal to the limit is not near. The node does not read a point score.
6. **Duplicate.** Row `b` is a duplicate of row `a` when the two rows have a base length, the number of near point indices is `min_points` or more, and the IoU of the two point boxes is greater than `iou_threshold`. The IoU is the [IoU](../../model-sidecars/post/object/selection-nms.md#iou) of the sidecar spec, in float64. The IoU test is strict. A row with no base length is not a duplicate, and no row is a duplicate of it.
7. **Scan.** The node reads the candidates in row order. A candidate stays when it is a duplicate of no earlier candidate that stays. Thus the first candidate always stays, and of two equal rows, the row with the lower index stays. A candidate that does not stay removes no candidate.
8. **Output.** The output has the `I`, the instance source, the point names and the groups of the input. A row that stays is a copy of its input row: the points with their scores and their `z`, the `instance_score`, the `side` and the `track_ids` value. A row that does not stay is a padding row at its index. The node moves no row. The output schema copies the field `tracked` of the input ([Outputs](../outputs.md#fields)).
9. The node keeps no state. An `@prev` input makes the pipeline stateful, as each `@prev` input does ([Running](../running.md#behaviour) item 5).
10. The timing span is `run`.

## Validation rules

- [ ] `V-node.unique_keypoints-1` `base_points` must hold two or more names, and each name one time only. Each name must be a point name of the input. The host checks this at load, against the output schema of the input port.
- [ ] `V-node.unique_keypoints-2` `min_points` must not be greater than the number of points `P` of the input. The host checks this at load.

## Implementer guidance

- The vector file `tracker-pipelines/vectors/node.unique_keypoints.yaml` holds the cases of this node. `tools/make_vectors.py` runs the reference implementation `tracker-pipelines/reference/node_unique_keypoints.py` on them.
- Steps 3 to 7 are the rule of the `HandLandmarksDeduplicationCalculator` of the hand landmarker of MediaPipe 1.2.2. Its base length is the largest distance between the wrist, the index finger MCP and the pinky MCP: three base points. Its ratio is 0.2, its count is 10 of 21 points, and its IoU limit is 0.2. Its tests are `<` for a distance, `>=` for the count and `>` for the IoU. It starts at the first hand ([`:264-265`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc#L264-L265)). (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc:114-129`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc#L114-L129), [`:163-224`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc#L163-L224))
- That graph removes the hand from the landmarks, from the classifications and from the rects of the next frame. In a pipeline, each node after this node reads the padding row: a `boxes_from_points` node gives no box for it. That graph does this step in its two modes. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc:355-374`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L355-L374))
- That calculator computes in float32, with the distances in image pixels and the point boxes divided by the image size. A scale for each axis does not change an IoU. Each of its hands has all its points, so it has no rule for a missing point: the rules of steps 3 to 6 for a missing point are rules of this spec.
- The reference model checks the form of the params. It does not check `V-node.unique_keypoints-1` and `-2`, which need the point names of the sidecar: a host tests them.

## Authoring guidance

- Put the node after the keypoint model, and take the box of the next frame from the output of this node. A duplicate row then gives no box, and the next frame has a free row for a new detection.
- Put an [`associate`](associate.md) node after this node, not before it. A duplicate row then gets no track id.
- For the hand landmark model of MediaPipe, the values of the hand landmarker are `base_points` with the wrist, the index finger MCP and the pinky MCP, `distance_ratio: 0.2`, `min_points: 10` and `iou_threshold: 0.2`.
- For another model, measure the three numbers on your data. The spec gives no value for a body or a face: the numbers of the hand landmarker are facts of that graph only.

## Examples

The hand landmark model of MediaPipe, with the values of the hand landmarker of MediaPipe 1.2.2 (Implementer guidance):

```yaml
  - id: unique_hands
    type: unique_keypoints
    inputs: {keypoints: hands.keypoints}
    params:
      base_points: [hands/wrist, hands/index_finger_mcp, hands/pinky_mcp]
      distance_ratio: 0.2
      min_points: 10
      iou_threshold: 0.2
```

A body model, with the two shoulders as the base points. The three numbers are examples: no upstream program gives them.

```yaml
  - id: unique_persons
    type: unique_keypoints
    inputs: {keypoints: body.keypoints}
    params:
      base_points: [body/left_shoulder, body/right_shoulder]
      distance_ratio: 0.5
      min_points: 9
      iou_threshold: 0.5
```
