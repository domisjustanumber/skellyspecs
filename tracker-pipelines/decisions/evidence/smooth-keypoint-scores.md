# The node `smooth_keypoint_scores`

These facts are evidence for
[ADR-PZ7S](../entries/PZ7S-smooth-keypoint-scores-node.md).

## What the user knew before the question

The status of the entry gives the question and the answer. Before the question, the user had
these points:

- The node has the ports `keypoints` in and `keypoints` out.
- It has one setting `period_frames`, a whole number of 1 or more. A period of 9 gives the blend
  of MediaPipe exactly.
- It changes only the score of each point. The positions and the raw model score pass.
- In Holistic it is one node on the body points, before the smoothing node.
- [ADR-HB6X](../entries/HB6X-param-forms-of-the-glue-nodes.md) item 4 removed a blend per frame
  from `smooth_boxes`, because it did not use the time between two frames. This node is per frame
  on purpose. A period of 9 is about 0.3 s at 30 fps and about 0.15 s at 60 fps.
- A period in time can be a later second setting.

Before that, the user said "I like the idea of having a node that can do core blending", and
asked for a review of a node of its own against a function of an existing node. "core blending"
is the text of a speech-to-text tool for "score blending".

## The source

The session read these lines of MediaPipe 1.2.2, commit
`2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f`, on 2026-12-29. The
[Implementer guidance](../../nodes/smooth_keypoint_scores.md#implementer-guidance) of the node
links each of them.

- `LowPassFilter::Apply`: the first value passes. Each next result is
  `alpha * value + (1.0 - alpha) * stored_value`. The stored value is a 32-bit float
  (`mediapipe/util/filtering/low_pass_filter.cc`, lines 25 to 36).
- The `VisibilitySmoothingCalculator` has one such filter for each landmark. It reads no time
  (`mediapipe/calculators/util/visibility_smoothing_calculator.cc`, lines 97 to 120).
- That calculator has a branch that clears its filters when its landmark packet is empty
  (lines 208 to 217 of the same file). The session did not find out if that branch runs in the
  Holistic graph on a frame with no body. The node keeps its state on an empty input.
- The Holistic graph gives the factor `0.1f` for the body landmarks, and smooths the positions
  after it (`mediapipe/tasks/cc/vision/holistic_landmarker/holistic_pose_tracking.cc`, lines 221
  to 223).

The entry holds no measurement. The session did not measure the difference between the node in
float64 and the source in 32-bit floats.

## The vector cases

- The 14 cases of `vectors/node.smooth_keypoint_scores.yaml` come from the Behaviour text. A
  session wrote each expected value by hand, and the note of each case gives its arithmetic. The
  values have no rounding: for example `0.1 x 0 + 0.9 x 1 = 0.9`.
- `uv run --group specs python tools/make_vectors.py land <file> --replaces` compared the given
  values with the reference module, one time on 2026-12-29: `land: no problems`. The tolerance
  of the file is `1e-9`.
- One session wrote the cases and the reference module. The cases have no `verified_against`
  entry: no independent implementation ran them.
- A refusal case names `V-pipeline.graph-7`, as the cases of `union_boxes`. No case has
  `period_frames` as a float with no fraction, for example `9.0`. `V-pipeline.graph-11` has no
  case for this node: a host checks it at load.
- No case checks that the `raw_score`, the position and the values of a row pass. No case has
  `period_frames` as a boolean.

## The other forms

Two reviews of the design compared these forms with a node of its own:

| Form | Why not |
|---|---|
| A setting of `smooth_keypoints` | That node uses time units, clears its state after a gap, has its own rule for an empty input and does not filter a score. The setting is an exception to each of these. |
| A function of `gate` | Only the gate then reads the blended score. The score that leaves the pipeline stays as before. A gate keeps no state, and it does not run on an empty `value`. |
| One node that smooths boxes or keypoints | Its port has two types. The score of a box is the `instance_score`, which no node changes ([Graph](../../graph.md#behaviour) item 8). |
| A node with no state that reads its own output through `@prev` | Each `@prev` input makes the pipeline stateful. The state is lost on a frame with no instance. |
| No node | A pipeline that copies an upstream program with such a blend gives other scores than that program. |

These features have no user, and the node does not have them. Each can come later as an optional
setting whose default keeps the result:

| Feature | Note |
|---|---|
| `period_ms`: the same blend with a period in time | It cannot give one fixed factor for each frame. |
| A reset of the state after a gap | It needs the time or a count of frames, and one more param. |
| `points`: a blend of only the named points | |
| `I` > 1, with a state for each track id | The other temporal nodes have the same limit. |
| A blend of the `instance_score` | No node changes an `instance_score`. |
| A weight above `1 / 2`, with a period that is a float | A float can hold a rounded figure. |
