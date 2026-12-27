# NG47 — Spec change: boxes-from-points-takes-the-box-of-the-instance-source

**Status:** absorbed into [`boxes_from_points.md#fields`](../../nodes/boxes_from_points.md#fields), [`boxes_from_points.md#behaviour`](../../nodes/boxes_from_points.md#behaviour), [`boxes_from_points.md#validation-rules`](../../nodes/boxes_from_points.md#validation-rules), [`graph.md#behaviour`](../../graph.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", whose table has the row "Take a box straight from the detector"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, with facts of a Qualcomm-Exporter session.

## Decision

- Sections: `node.boxes_from_points` and `pipeline.graph`.
- Change: the node can take the centre and the size of its box from a detection box.
  1. New optional input `boxes`, of the type `boxes`.
  2. New value `box` of `size_rule`: `cx`, `cy`, `w` and `h` are those of row `i` of `boxes`. The
     node does not use the rotation of that row. The rotation is the result of step 6, from
     `alignment_start`, `alignment_end` and `target_rotation_deg`, or 0.
  3. The transform and the floors do not change: shift, `square_long`, `expand_ratio`, floors.
  4. A row of `boxes` that is not present gives an empty output row.
  5. The output row has the `class_index` of the box row, and the output port has the
     `class_names` of the input `boxes`. Its `instance_score` does not change:
     `boxes` and `keypoints` have one instance source.
  6. New rule `V-node.boxes_from_points-8`: the size rule `box` and a connected `boxes` input
     need each other. `V-node.boxes_from_points-4` also applies to `box`.
     `V-node.boxes_from_points-7` also applies to `boxes`.
  7. [Graph](../../graph.md#behaviour) item 6 lists `boxes` as an optional input, and item 8
     gives the `class_index`.
  8. Vectors: eight cases. The reference module and the reference config have the rule.
- Target spec version: `2.0.0`.

## Reason

- The hand graph of 2020 makes the crop rectangle from the box of the palm detection, not from
  a box around the palm points. The points give only the rotation. The node had no input for
  that box.
- One new value of `size_rule` uses the steps that the node has. The order shift, square, scale
  of the upstream is the order of step 9.

## Evidence

- The rectangle has the centre and the size of the detection box
  ([`detections_to_rects_calculator.cc:55-69`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/detections_to_rects_calculator.cc#L55-L69)).
- Rotation from point 0 to point 2 with the target 90 degrees, then `scale` 2.6, `shift_y` -0.5
  and `square_long`
  ([`multi_hand_detection_cpu.pbtxt:162-192`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/multi_hand_detection_cpu.pbtxt#L162-L192)).
- The order shift, square, scale
  ([`rect_transformation_calculator.cc:205-244`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/rect_transformation_calculator.cc#L205-L244)).
  The vectors `box-rule-upright-palm` and `box-rule-palm-turned-90-degrees` use these constants.
- No landed vector value changes.

## Consequences

- skellytracker, to do: the input, the size rule and rule 8 in its node.
- A difference that stays: the spec has no size rule for it
  ([ADR-2MYG](2MYG-boxes-from-points-axis-aligned-bounds.md), `rejected`). For the box of the next frame, the 2020 graph takes the
  axis-aligned bounds of 12 landmarks and then gives that box a rotation
  ([`hand_detections_to_rects_calculator.cc:77-90`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/calculators/hand_detections_to_rects_calculator.cc#L77-L90)).
  The size rule `bounds` measures in the rotated frame, as the newer calculator does.
  Secondary, entry 1Z5W of Qualcomm-Exporter (`1z5w_geometry.py`, 5,000 images; branch `v2`,
  local): this step alone moves the 21 points by 8.5 / 32.9 / 102.0 pixels of the model input
  (median / 95 % / maximum, 3,507 hands), and by 5.6 / 19.6 / 53.0 for 334 clear hands. It has
  an effect only in a pipeline with the loop of the next frame. The user removed the size rule
  for this box on 2026-12-26, with the other features that only the hand models of 2020 needed.
- With the size rule `box` and no `points`, a row with no present point is not empty: the rule
  reads no point (vector `box-rule-with-no-present-point`).
- The size rule `box` reads the box after the sidecar decode. The sidecar default
  `clamp_boxes: true` changes the centre and the size of a box over the image edge, and the
  2020 graph does not clamp. Secondary, entry 18CG of Qualcomm-Exporter
  (`decisions/scripts/18cg_box_rule.py`, 5,000 images; branch `v2`, local): 64 of 7,981 palm
  boxes are over the image edge. For the 35 of them with a hand flag above 0.5, the clamp moves
  the 21 points by 6.3 / 18.5 / 21.8 pixels of the model input (median / 95 % / maximum), and
  2 hand flags decrease to 0.1 or less.

## Alternatives rejected

- The crop rectangle of the application of Qualcomm AI Hub Models (a shift of 0.5 of the width
  along the points, no square step, scale 2.5): it equals this rule only for a square box, and
  it is not the source of the weights.
- A new node type: the transform and the floors would be two times in the spec.
- The rotation of the input box as the rotation of the output: a detector gives rotation 0.

## Notes at acceptance

- Plan decision: the `class_index` of the box row. `instance_score` is the same on the two inputs.
