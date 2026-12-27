# 2JKJ — Spec change: union-boxes-and-prev-with-more-than-one-row

**Status:** absorbed into [`union_boxes.md#fields`](../../nodes/union_boxes.md#fields), [`union_boxes.md#behaviour`](../../nodes/union_boxes.md#behaviour), [`union_boxes.md#validation-rules`](../../nodes/union_boxes.md#validation-rules), [`graph.md#behaviour`](../../graph.md#behaviour), [`graph.md#validation-rules`](../../graph.md#validation-rules), [`outputs.md#behaviour`](../../outputs.md#behaviour), [`gate.md#validation-rules`](../../nodes/gate.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", whose table has the row "Combine boxes from two sources, such as the last frame and a new detection" with the note "Changed: the pipeline chooses whether the old or the new box wins, and whether overlap is checked on single images"; the question lists this entry; PR: pending). The question also said: "Letting the new box win partly reverses your answer to Q71". That answer was "71 agree." to "Q71: remove the spec features that only the 2020 hand models needed.", and the value `keep: last` went with it. The value is back, because the face landmarker and the pose landmarker of MediaPipe 1.2.2 use its rule (Evidence). A session wrote the entry on 2026-12-25, and it changed the entry on 2026-12-26, after the requirement of the user: "R3&4 need to be generic so they can be used by future models that do similar things, not hand specific".

## Decision

- Sections: `node.union_boxes` (new), `pipeline.graph`, `pipeline.outputs` and `node.gate`.
- Change: a pipeline can track two or more instances in a loop through `@prev`.
  1. [Graph](../../graph.md#behaviour) item 8: `x@prev` has the `I` of `x`. At `I` > 1 its
     instance source is `<id>@prev`, not the instance source `<id>` of `x`. Each `@prev` adds
     one suffix, so `x@prev@prev` has the source `<id>@prev@prev`.
     `V-pipeline.graph-11` no longer names an `@prev` input. The smoothers and
     `redetect_trigger` keep `I` = 1.
  2. `V-node.gate-3` also needs one instance source at `I` > 1. It and the rules
     `V-node.hold_boxes-3`, `V-node.merge-7`, `V-node.first_of-2` and
     `V-node.boxes_from_points-7` then refuse a use of `x@prev` with a value of the current
     frame, row for row, at `I` > 1.
  3. New glue node [`union_boxes`](../../nodes/union_boxes.md#behaviour). Its `inputs` are a
     list of one or more `boxes` ports. Its candidates are the present rows, in list order.
     Two candidates overlap when the IoU of their upright boxes is greater than
     `iou_threshold`. With `keep: first`, each candidate of the first item stays, with no test
     among them. Then, in candidate order, a later candidate stays when it overlaps no
     candidate that stays. With `keep: last`, a candidate goes when a later candidate overlaps
     it, also inside the first item. With `image_overlap_test: false`, the node tests no
     overlap in the running mode `image`. The output has the first `max_instances` candidates
     that stay, in candidate order. The node is the instance source of its output. The output
     schema has `tracked: false` for it.
  4. `keep`, `max_instances` and `image_overlap_test` are required. A default of
     `max_instances` removes rows with no error. A default of `image_overlap_test` lets a
     file of before load and do a test that it did not do: a file with no such param does
     not load.
  5. New rule `V-node.union_boxes-1`: equal `class_names` of the inputs that have them.
  6. Graph item 8 and [Outputs](../../outputs.md#behaviour) items 5, 10 and 11 name the node:
     its row order, its row values, `class_names`, `detector_ran` and the rotation of a box.
     The output schema gives a source `<id>@prev` as that string.
  7. The resolved form has the four params. The order of `inputs` is in `pipeline_sha256`.
  8. Vectors: 28 cases, and load cases of item 2. The reference config checks the five
     rules of item 2. A host tests `V-node.union_boxes-1`.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"` (ADR-18SZ).

## Reason

- The hand landmarker of MediaPipe 1.2.2 tracks its hands in this way. No node did the job:
  `first_of` gives one value, and `merge`, `gate` and `hold_boxes` go row for row.
- The running mode `image` is a param: a rule that reads the graph was the rule of one
  upstream graph inside a generic node. The three landmarker graphs have the association
  only in their stream mode, so their pipelines write `false`.
- The rows of a union change their index. Thus item 1 gives the value of the previous frame
  its own instance source. Without it, a `hold_boxes` node on the two frames makes pairs of
  two different instances.

## Evidence

- The rule of `keep: first`, with `>`, the rectangle with no rotation and the threshold: the
  sources of [Implementer guidance](../../nodes/union_boxes.md#implementer-guidance)
  ([`hand_association_calculator.cc:82-113`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc#L82-L113)).
  The new rects are also tested among themselves, also on the first frame.
- The rule of `keep: last`: the `AssociationCalculator` of MediaPipe 1.2.2. Its face
  landmarker and its pose landmarker use it, with the rects of the previous frame first and
  the rects of the detector second, only in the stream mode. The lines are in the same
  guidance. This session read them.
- The association is only in the stream mode
  ([`hand_landmarker_graph.cc:297-332`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L297-L332)).
- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. On a recording of 3 views of 1,108 frames in the IMAGE mode, the ONNX
  files with the rules of that graph lose 1 of 3,875 hands. With the association, they lose 42.
- No host of this spec ran the node against MediaPipe. The vector cases come from the section
  text.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| A later candidate is tested only against the candidates of the first item | None. In a video it keeps two new boxes that overlap, which that graph does not do. |
| No overlap test in the running mode `image`, as a rule that the node finds from the graph | None. The param replaces it. |
| Rows that keep their index; the smoothers and `redetect_trigger` at `I` > 1 | A body pipeline that smooths each person ([open work](../open-work.md)). |
| Track ids from the union, also the ids of tracked inputs | The `rect_id` of that graph. Two tracked inputs can hold the same id. `associate` gives the ids. |

## Consequences

- skellytracker implements the node and the source `<id>@prev`. The host work for `keep: last` and for the required `image_overlap_test` follows this entry.
- A `gate` at `I` > 1 on two instance sources no longer loads. No example has one.

## Alternatives rejected

- `@prev` at `I` = 1 behind each source but a union: the rows of a detector also change.
- An IoU of rotated boxes: the source uses upright boxes.
