# 2JKJ — Spec change: union-boxes-and-prev-with-more-than-one-row

**Status:** proposed, 2026-12-25 (skellyspecs session; facts of a Qualcomm-Exporter session).

## Decision

- Sections: `node.union_boxes` (new), `pipeline.graph`, `pipeline.outputs` and `node.gate`.
- Change: a pipeline can track two or more instances in a loop through `@prev`.
  1. [Graph](../../graph.md#behaviour) item 8: `x@prev` has the `I` of `x`. At `I` > 1 its
     instance source is `<id>@prev`, not the instance source `<id>` of `x`.
     `V-pipeline.graph-11` no longer names an `@prev` input. The smoothers and
     `redetect_trigger` keep `I` = 1.
  2. `V-node.gate-3` also needs one instance source at `I` > 1. The rules
     `V-node.hold_boxes-3`, `V-node.merge-7`, `V-node.first_of-2` and
     `V-node.boxes_from_points-7` do not change. Each of the five rules then refuses a use of
     `x@prev` with a value of the current frame, row for row, at `I` > 1.
  3. New glue node [`union_boxes`](../../nodes/union_boxes.md#behaviour). Its `inputs` are a
     list of one or more `boxes` ports. Its candidates are the present rows, in list order.
     With `keep: last`, a candidate goes when a later candidate has an IoU of the upright boxes
     with it that is greater than `iou_threshold`. The output has the first `max_instances`
     candidates that stay, in candidate order. The node is the instance source of its output.
  4. `keep` is required and has only the value `last`.
  5. New rule `V-node.union_boxes-1`: equal `class_names` of the inputs that have them.
  6. Graph item 8 and [Outputs](../../outputs.md#behaviour) items 5, 10 and 11 name the node:
     its row order, the values that a row copies, `class_names`, `detector_ran` and the
     rotation of a box that it passes. The output schema gives a source `<id>@prev` as that
     string.
  7. The resolved form has the three params. The order of `inputs` is in `pipeline_sha256`.
  8. Vectors: eleven cases. The reference module and the reference config have the node.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"`
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- The hand graph of MediaPipe of 2020 tracks two hands in this way. No node did the job:
  `first_of` gives one whole value, and `merge`, `gate` and `hold_boxes` go row for row.
- The rows of a union change their index: a lost row leaves no hole, and a new box goes to the
  end. Thus a row index is not an identity between two frames, and item 1 gives the value of
  the previous frame its own instance source. Without it, a `hold_boxes` node on the two frames
  loads and makes pairs of two different instances.

## Evidence

- The rule of `keep: last`, also inside one list, with `>` and with no rotation
  ([`association_calculator.h:137-211`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_calculator.h#L137-L211);
  [`association_norm_rect_calculator.cc:56-67`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_norm_rect_calculator.cc#L56-L67)).
  The threshold 0.5 and the order of the two lists
  ([`multi_hand_tracking_desktop_live.pbtxt:81-91`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/multi_hand_tracking_desktop_live.pbtxt#L81-L91)).
- Secondary, entry 6NR1 of Qualcomm-Exporter (`6nr1_hand_loop.py`; from a message of its
  session of 2026-12-25, and this session did not read that repository): a port of this node
  equals a port of that list code on 20,000 random pairs of lists. The loop with a limit of 7
  rows gives the hands of a port of that graph, in the same order, on 6,400 of 6,400 frames.
- No MediaPipe run exists. The vector cases come from the section text.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| `keep: first`: a later candidate goes when it overlaps a candidate that stays | The current hand graph of MediaPipe ([`hand_association_calculator.cc:78-116`](https://github.com/google-ai-edge/mediapipe/blob/e41c6b6251f5a469f031e876ccd7d287568b0e2b/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc#L78-L116)). Secondary, entry GHE4 of Qualcomm-Exporter (`ghe4_loop_variants.py`, 3 views of 1,108 frames; same source as above): a loop with this rule and 4 rows has 365 / 290 / 257 frames with more than 2 hands for one person, against 19 / 26 / 36 with `keep: last` and 2 hands. It needs a removal of duplicates by keypoint distance ([`hand_landmarks_deduplication_calculator.cc`](https://github.com/google-ai-edge/mediapipe/blob/e41c6b6251f5a469f031e876ccd7d287568b0e2b/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_landmarks_deduplication_calculator.cc)), which the spec does not have. |
| Rows that keep their index; the smoothers and `redetect_trigger` at `I` > 1 | A body pipeline that smooths each person ([open work](../open-work.md)). |
| Track ids from the union | The `rect_id` of the current graph. `associate` gives the ids. |
| A limit of the rows after the model that takes the boxes | None. |

## Consequences

- skellytracker, to do: the node; an instance source that is not an inference node (the `I`
  at load, the crop batch, `instance_source`, `detector_ran`); the source `<id>@prev`.
- A file that used `gate` at `I` > 1 with two instance sources no longer loads. No example
  does.

## Alternatives rejected

- A rule that keeps `@prev` at `I` = 1 behind each source but a union: the rows of a detector
  also change between frames.
- A non-maximum suppression by score: a tracked row has the score of an earlier frame.
- An IoU of rotated boxes: the source uses the upright rectangle.

## Before acceptance

- The user must accept or refuse the change.
- To confirm, as text of a session: `detector_ran` of a source `<id>@prev` and of a union;
  `keep` with no default; `set_params` can change `iou_threshold`; the default 1 of
  `max_instances`; the name `union_boxes`.
