# Z1QA — Spec change: smooth-keypoints-speed-options-and-depth

**Status:** absorbed into [`smooth_keypoints.md#fields`](../../nodes/smooth_keypoints.md#fields), [`smooth_keypoints.md#behaviour`](../../nodes/smooth_keypoints.md#behaviour), [`smooth_keypoints.md#validation-rules`](../../nodes/smooth_keypoints.md#validation-rules), [`smooth_boxes.md#behaviour`](../../nodes/smooth_boxes.md#behaviour), [`file.md#behaviour`](../../file.md#behaviour), [`graph.md#behaviour`](../../graph.md#behaviour), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Q103, yes. Q104, yes. Q105, yes. Q106, yes. Explain 107 further. Now you know these answers.", to three questions on the node `smooth_keypoints`. Q104: "Should the node get a setting to choose between the two?", with the recommendation "Yes, with today's behaviour as the default." The two are the speed from the smoothed positions, as before, and the speed from the raw positions. Q105: "Should the smoothing node get an optional box input, together with a setting that says 'measure speed in pixels' or 'measure speed in boxes'?", with the recommendation "Yes, the box input plus the setting, defaulting to pixels." Q106: "Should the node get a yes/no setting to smooth depth?", with the recommendation "Yes, defaulting to no."; PR: pending). Q103 is a question of the sidecar spec ([ADR-4DET](../../../model-sidecars/decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)). The user did not decide Q107, the smoothing of the score of a point. A session wrote the entry on 2026-12-29. [Notes at acceptance](#notes-at-acceptance) tells which answer covers each item. [open-work.md](../open-work.md) lists the points to confirm. On 2026-12-29 the user confirmed the names and the values of the three params, and parts of items 3, 4 and 8: the status of [ADR-3TM0](3TM0-smooth-keypoints-nan-box-size-and-depth-units-of-the-input.md) gives the question and the answer.

## Decision

- Sections: `node.smooth_keypoints`. `pipeline.file` item 8 and `pipeline.graph` item 6 name the
  new params and the new input. Step 6.1 of `node.smooth_boxes` names `previous = est` and
  `size = 1` for the step 7 that it uses: words only.
- Change: the node gets three options. Each default gives the result of before. A run cannot
  set the three params.
  1. `filter.derivative_from` of the method `one_euro` has the values `estimate`, the default,
     and `input`. With `input`, the line of `d` of step 7 reads the input position of the last
     detection of the point in place of `est`. That position is the value before step 6.3 of
     the frame: it is not the input of the frame. The line of `est` does not change.
  2. `filter.speed_unit` of the method `one_euro` has the values `px`, the default, and `box`.
     The node gets the optional input `boxes`. With `box`, the line of `d` divides the speed by
     `size = (w + h) / 2` of row `i` of `boxes`, and `beta` is in Hz per box size per second.
     `max_velocity` stays in pixels per second.
  3. With `box`, a row has no box size when `boxes` is empty, when its row of `boxes` is not
     present, or when `size < 1e-6`. For a `detected` point with an estimate, the output is then
     the input, and `est` and `d` keep their values. No other step changes: the frame is a
     detection and not a miss.
  4. The new rule `V-node.smooth_keypoints-4`: `filter.speed_unit: box` needs a connected `boxes`
     input, and the input is not connected with another value or with the method `kalman`. The
     new rule `V-node.smooth_keypoints-5`: `boxes` has the instance source and the `I` of
     `keypoints`. `V-pipeline.graph-7` refuses the two params in the method `kalman`.
  5. `filter_z` is a boolean param of the node, with the default `false`. It applies to each
     method. With `true`, z is a third axis of step 7 or step 8, with the params of x and y and
     with the box size of item 2. A point stays valid from its x and its y only.
  6. The z axis has its own estimate. It has a measurement when the point is `detected` and its
     z is not NaN. A `detected` point with z NaN has the output z NaN, and the z axis starts
     again on the next z (step 6.6).
  7. Step 11: with `filter_z: true`, a held point has the estimate of z, or its prediction with
     the method `kalman`. With `false`, a held point has z NaN, as item 3 of
     [ADR-C8W9](C8W9-smooth-keypoints-speed-limit-from-the-last-accepted-position.md) says.
  8. The new rule `V-node.smooth_keypoints-6`: with `filter_z: true`, the input has the
     `geometry` `3d`, and each group of the input has the depth unit `pixel`. The host checks it
     at load. Thus the load refuses `filter_z: true` on a `2d` input.
  9. The resolved form of a config leaves out `filter.derivative_from: estimate`,
     `filter.speed_unit: px` and `filter_z: false`. The `pipeline_sha256` of a file that gives
     none of them stays ([File](../../file.md#behaviour) item 8).
  10. The reference model, the JSON Schema, the node tables, the reference module and 16 new
      vector cases have the options. The 19 cases of before keep their results.
  11. A filter of the score of a point is not part of this change.
- Version: the pipeline spec stays `2.0.0-alpha.3`.

## Reason

- No option names a model. Each one is a choice of a one-euro filter of points: the previous
  value of the speed, the unit of the speed, and the axes.
- Item 2 has a param and a port, not a port alone. With a port alone, a wire changes the unit of
  `beta` and no param shows it. The form is that of `size_rule: box` of `boxes_from_points`
  (`V-node.boxes_from_points-8`).
- Item 5 is a boolean: x and y always have the filter, so a list of axes has two legal values.
- Item 8: `beta`, the noise params of the method `kalman` and the box size are in pixels. A
  `2d` input is refused, because the load knows the geometry, and a setting that does nothing
  gives no message.
- Item 9: the user requires that each default keeps the result of an existing file. The hash of
  the resolved form is a part of that result.

## Evidence

- [The options of `smooth_keypoints`](../evidence/smooth-keypoints-options.md): the proposal,
  the source lines of MediaPipe that a review read, and the second calculation of the new
  vector cases with `scripts/z1qa_smooth_keypoints_options.py`.

## Alternatives rejected

- The port `boxes` with no param, as the proposal gives it: see Reason.
- A param that takes the size from the extent of the points of the row: a `boxes_from_points`
  node with `size_rule: bounds` gives this box to the input.
- A param with two point names whose distance is the size: it puts a size rule into the filter.
- A second node type for a filter with these options: it copies each step of this node.
- One list param for the axes and the score: `min_cutoff` and `beta` do not apply to a score.

## Notes at acceptance

- The answers cover these: the param and the default of item 1 (Q104); the port, the param
  and the default of item 2 (Q105); the param and the default of item 5 (Q106).
- The words of the user confirm no other part. A session chose each of these, most of them
  from a review of the proposal:
  - The names and the values of the three params, and that a run cannot set them.
  - Item 1: that the raw position is the input of the last detection of the point, as it was
    before step 6.3.
  - Item 2: that `max_velocity` stays in pixels per second.
  - Item 3. On the frame after a frame with no box size, `derivative_from: input` reads the
    input of that frame. The session did not compare this with a source.
  - Item 4: that `V-node.smooth_keypoints-4` ties the port and the param in each direction,
    and refuses the input with the method `kalman`. `V-node.smooth_keypoints-5`. The words
    of each rule.
  - Item 5: that z has the params and the box size of x and y, that a point stays valid from
    x and y only, and that `filter_z` applies to the method `kalman`.
  - Item 8: that the load refuses `filter_z: true` on a `2d` input. In the proposal, the param
    has no effect there. A review of the draft advised the refusal. The user did not see this
    question.
  - Items 6, 7 and 9, and the depth unit of item 8.
- No host implements the options. `V-node.smooth_keypoints-5` has no vector case: a test of
  `tools/tests/test_pipeline_schema.py` checks it.
