---
id: node.flag_when
title: Flag-when node
kind: node
vectors: vectors/node.flag_when.yaml
status: {spec: draft}
---

# Flag-when node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A `flag_when` node makes a `flag` from a `boxes` or a `keypoints` value: true or false, for each camera on each frame (skellytracker ADR-9HTX item 8). Connect the flag to the input `run_if` of a model node, or to the `condition` of a [`gate`](gate.md) with the mode `is_true` or `is_false`. It is a glue node.

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `mode` | `Literal['is_present', 'is_empty', 'score_above', 'count_below']` |  | required | no | The test on all present rows of `value`: `is_empty`, `is_present`, `score_above` or `count_below`. | ADR-9HTX item 8; ADR-1T1X |
| `threshold` | `float \| None` | >= 0.0 | `null` | yes | The score threshold of the mode `score_above`. | ADR-9HTX item 8 |
| `points` | `list[str] \| None` | length >= 1 | `null` | no | score_above on a keypoints `value`: the points whose scores count. Empty: each point of the row. | ADR-HB6X |
| `count` | `int \| None` | >= 1 | `null` | no | The row count of the mode `count_below`: the test passes when `value` has fewer present rows. | ADR-1T1X |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `value` | input | `boxes`, `keypoints` |
| `flag` | output | `flag` |
<!-- /node-table:ports -->

- `value` is required, but an empty `value` does not stop the node (Behaviour step 1).
- The **score of a row** is as the [`gate`](gate.md#fields) gives it: the `instance_score` of a `boxes` row, and the mean score of the present points of a `keypoints` row. With `points`, only the points that it names count ([ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)).

## Behaviour

1. The node runs on each frame. It reads an empty `value`, so an empty `value` does not stop it. This is a rule of the node, as [Graph](../graph.md#behaviour) item 6 allows.
2. The node does one test for the frame, on the list of all present rows of `value`. The modes `is_empty`, `is_present` and `score_above` are the test of [`gate`](gate.md#behaviour) step 2. The mode `count_below` is a test of this node only ([ADR-1T1X](../decisions/entries/1T1X-flag-when-count-below.md)):
   - `is_empty`: the list has no row.
   - `is_present`: the list has one row or more.
   - `score_above`: the list has a row whose score is greater than `threshold`. The test is strict.
   - `count_below`: the list has fewer than `count` rows. A padding row is not in the list. An empty `value` has no row, so the test passes.
3. The output `flag` is true when the test passes, else false. A flag is never empty ([Graph](../graph.md#behaviour) item 5).
4. The node keeps no state. An `@prev` input makes the pipeline stateful, as each `@prev` input does ([Running](../running.md#behaviour) item 5). In the running mode `image`, each `@prev` value is empty, so the modes `is_empty` and `count_below` on an `@prev` value give true.
5. The timing span is `run`.

## Validation rules

- [ ] `V-node.flag_when-1` The mode `score_above` needs `threshold`, and the other modes have none. The mode `count_below` needs `count`, and the other modes have none. The reference model checks this rule.
- [ ] `V-node.flag_when-2` `points` needs the mode `score_above` and a `value` of the port type `keypoints`. Each name must be a point name of `value`. The host checks the port type and the names at load ([ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)).

## Implementer guidance

- The vector file `tracker-pipelines/vectors/node.flag_when.yaml` holds the cases of this node. `tools/make_vectors.py` runs the reference implementation `tracker-pipelines/reference/node_flag_when.py` on them.

## Authoring guidance

- To run a detector only when the previous frame has no person, test the keypoints of the previous frame with `is_empty`. On frame 0 the `@prev` value is empty, so the detector runs.
- To run a detector while a pipeline tracks fewer than `N` instances, test the boxes of the previous frame with `count_below` and `count: N`, as the hand landmarker of MediaPipe 1.2.2 does with `N` = its number of hands. With `count: 1`, the mode is `is_empty`. (google-ai-edge/mediapipe [`tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc:276-286`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L276-L286); [`calculators/util/collection_has_min_size_calculator.h:79-81`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/collection_has_min_size_calculator.h#L79-L81))
- To pass a value only on a frame with a flag, use [`gate`](gate.md) with the flag as its `condition`.

## Examples

Detect when lost:

```yaml
  - id: lost
    type: flag_when
    inputs: {value: body.keypoints@prev}
    params: {mode: is_empty}
  - id: person
    type: onnx_model
    inputs: {image: frame.image, run_if: lost.flag}
    params: {key: yolox-person@openmmlab-exporter, size: m}
```
