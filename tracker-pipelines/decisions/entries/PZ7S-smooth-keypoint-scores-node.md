# PZ7S — Spec change: smooth-keypoint-scores-node

**Status:** absorbed into [`smooth_keypoint_scores.md#fields`](../../nodes/smooth_keypoint_scores.md#fields), [`smooth_keypoint_scores.md#behaviour`](../../nodes/smooth_keypoint_scores.md#behaviour), [`smooth_keypoint_scores.md#validation-rules`](../../nodes/smooth_keypoint_scores.md#validation-rules), [`graph.md#fields`](../../graph.md#fields), [`graph.md#behaviour`](../../graph.md#behaviour), [`graph.md#validation-rules`](../../graph.md#validation-rules), [`running.md#behaviour`](../../running.md#behaviour), [`outputs.md#fields`](../../outputs.md#fields), [`outputs.md#behaviour`](../../outputs.md#behaviour), [`README.md#terms`](../../README.md#terms), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Yes, add it", to the question "Q107 - Score blending: Should I add `smooth_keypoint_scores` as a new node with the one setting `period_frames`, knowing it blends per frame and not per second?", with the recommendation "Yes."; PR: pending). A session wrote the entry on 2026-12-29. [Notes at acceptance](#notes-at-acceptance) gives each point that the answer does not cover. [open-work.md](../open-work.md) lists the points to confirm.

## Decision

- Sections: `node.smooth_keypoint_scores` (new), `pipeline.graph`, `pipeline.running` and
  `pipeline.outputs`.
- Change: a new glue node blends the score of each point of a `keypoints` value over the frames.
  1. The node [`smooth_keypoint_scores`](../../nodes/smooth_keypoint_scores.md#behaviour) has one
     required input `keypoints` and one output `keypoints`, with the `I`, the instance source,
     the point names and the groups of the input.
  2. Its one param `period_frames` is a whole number that is 1 or more. It is required and has
     no default. The weight of the new score is `w = 1 / (1 + period_frames)`: 9 gives `1 / 10`.
  3. A point has a measurement when its input row is present and its x and its y are not NaN.
     The first score of such a point passes: `s = score`. Each next one gives
     `s = w · score + (1 - w) · s`. The output score is `s`.
  4. The node changes only the score. Each position, each `raw_score` and each value of a row
     is that of the input.
  5. The blend is per frame. The node reads no `timestamp_ms` and no `frame_index`. A frame
     counts for a point only when the point has a measurement on it.
  6. The state of one camera has one `s` for each point of each row. It is empty at the start.
     No param and no frame clears it. It ends with the run.
  7. On an empty input, the node does not run, its output is empty, and its state stays:
     [Graph](../../graph.md#behaviour) item 6 applies.
  8. A point with no measurement passes unchanged, with the score 0 of a missing point. Its `s`
     stays. A row that is not present stays a padding row, and each `s` of the row stays.
  9. In the running mode `image`, the output is the input, and the node keeps no state.
  10. `set_params` can change `period_frames`. The new weight applies from the next frame, and
      no `s` changes.
  11. The node has no rule of its own. `V-pipeline.graph-7` checks the param.
      `V-pipeline.graph-11` names the node: its input has `I` = 1.
  12. The node is a temporal node ([Running](../../running.md#behaviour) item 5).
      [Outputs](../../outputs.md#behaviour) item 9 says that it changes the score and copies the
      `raw_score`. The cells of `score` and `raw_score` in [Outputs](../../outputs.md#fields)
      name the blended score. The type list and the glue node list have the node.
  13. The reference model, the JSON Schema, a reference module, 14 vector cases and a load test
      have the node. No example file gets it. No result of an existing file or vector changes.
- Version: the pipeline spec stays `2.0.0-alpha.3`
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 4).

## Reason

- A blend of a score is another job than a filter of a position. It counts frames, it is never
  cleared, and it changes a score. In an existing node, each of the three is an exception to a
  sentence of that node. In a node of its own, no sentence gets an exception.
- Item 5 and [ADR-HB6X](HB6X-param-forms-of-the-glue-nodes.md) item 4. That item removed the
  filter `ema` from `smooth_boxes`, because `ema` did not use the time between two frames: after
  a long gap, it blended a new box with the old position. This node also does not use the time,
  on purpose. A score is not a box:
  - A stale box puts the crop of the next frame in a wrong place. A stale score moves no point.
  - A stale score fades without a reset: the old part of `s` becomes smaller by the factor
    `1 - w` on each frame with a measurement.
  - The form per frame is the only form that gives the factor of the evidence exactly. That
    factor is one number for each frame, at each frame rate. A period in time gives a weight
    that changes with the time step.
  - The param name gives the unit, and the node is separate. Thus no node that uses time gets a
    part that counts frames.
- Item 2: the user requires that no setting holds a rounded figure. A weight as a float can hold
  one, and `1 / (1 + period_frames)` cannot. A default hides a value that a file copies from its
  upstream program.
- Item 4: the canonical form takes a point as missing from its `raw_score`
  ([Outputs](../../outputs.md#behaviour) item 9).
- Item 11: the state is for each row, and a row has no identity.
- The name `smooth_scores` is not exact: a `boxes` row also has a score. The node names no
  model, and it works on each `keypoints` port.

## Evidence

- [The node `smooth_keypoint_scores`](../evidence/smooth-keypoint-scores.md): what the user knew
  before the question, the source lines of MediaPipe 1.2.2 that the session read, and the check
  of the vector cases.
- No host ran the node. The entry holds no measurement.

## Alternatives rejected

- A setting of `smooth_keypoints`, a function of `gate`, one node for boxes and keypoints, a
  node with no state that reads its own output through `@prev`, and no node. The evidence file
  gives the reason against each, and the features that were not added.

## Notes at acceptance

- The answer and the points that the user knew before the question cover items 1 and 4, of
  item 5 that the blend is per frame and reads no time, and of item 2 the name, the whole
  number and the range.
- The words of the user confirm no other part. A session chose each of these, from two reviews
  of the design:
  - Item 2: that the param is required and has no default.
  - Item 3: that a measurement is a present row with x and y not NaN, that the first score
    passes, that the node blends the score 0 of a point with a measurement, and that a frame
    counts for a point only when the point has a measurement (item 5).
  - Item 6. The first scores of another instance in a row thus blend with the old scores.
  - Item 7. The session did not compare it with a source: the evidence file gives the state.
  - Item 8. The source has no missing point, so no source gives this rule.
  - Items 9 and 10.
  - Item 11: that the input has `I` = 1.
  - Item 12: that the node makes a pipeline stateful before an `onnx_model` node. The words of
    the sentence in Outputs item 9, and of the two cells of Outputs Fields.
  - Item 13: that the example `mediapipe-holistic-decomposed` does not get the node.
  - That `period_frames: 1`, the weight `1 / 2`, is the lightest blend of the node.
  - The words of each step. The guidance: the place before `smooth_keypoints`, and float64.
