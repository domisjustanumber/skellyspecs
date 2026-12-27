# 2JKJ — Spec change: union-boxes-and-prev-with-more-than-one-row

**Status:** proposed, 2026-12-25 (skellyspecs session). On 2026-12-26 the user answered "71 agree." to "Q71: remove the spec features that only the 2020 hand models needed.": the value `keep: last` went, and a session wrote `keep: first` in its place. On 2026-12-26 the user answered a request to accept the new nodes: "R3&4 need to be generic so they can be used by future models that do similar things, not hand specific". This is a requirement and no acceptance. A session then replaced the rule of the running mode `image` by the param `image_overlap_test`. To confirm: `keep: first` and that param.

## Decision

- Sections: `node.union_boxes` (new), `pipeline.graph`, `pipeline.outputs` and `node.gate`.
- Change: a pipeline can track two or more instances in a loop through `@prev`.
  1. [Graph](../../graph.md#behaviour) item 8: `x@prev` has the `I` of `x`. At `I` > 1 its
     instance source is `<id>@prev`, not the instance source `<id>` of `x`. Each `@prev` adds
     one suffix, so `x@prev@prev` has the source `<id>@prev@prev`.
     `V-pipeline.graph-11` no longer names an `@prev` input. The smoothers and
     `redetect_trigger` keep `I` = 1.
  2. `V-node.gate-3` also needs one instance source at `I` > 1. The rules
     `V-node.hold_boxes-3`, `V-node.merge-7`, `V-node.first_of-2` and
     `V-node.boxes_from_points-7` do not change. Each of the five rules then refuses a use of
     `x@prev` with a value of the current frame, row for row, at `I` > 1.
  3. New glue node [`union_boxes`](../../nodes/union_boxes.md#behaviour). Its `inputs` are a
     list of one or more `boxes` ports. Its candidates are the present rows, in list order.
     With `keep: first`, each candidate of the first item stays, with no test among them.
     Then, in candidate order, a later candidate stays when it has an IoU of the upright boxes
     greater than `iou_threshold` with no candidate that stays. With one item, each candidate
     stays. With the param `image_overlap_test: false`, the node tests no overlap in the
     running mode `image`. The default `true` tests in each mode, and a run cannot change the
     param. The output has the first
     `max_instances` candidates that stay, in candidate order. The node is the instance
     source of its output. The output schema has `tracked: false` for it, also when each
     input is tracked.
  4. `keep` is required and has only the value `first`. `max_instances` is required: a
     default of 1 removes rows with no error.
  5. New rule `V-node.union_boxes-1`: equal `class_names` of the inputs that have them.
  6. Graph item 8 and [Outputs](../../outputs.md#behaviour) items 5, 10 and 11 name the node:
     its row order, its row values, `class_names`, `detector_ran` and the rotation of a box.
     The output schema gives a source `<id>@prev` as that string.
  7. The resolved form has the four params. The order of `inputs` is in `pipeline_sha256`.
  8. Vectors: nineteen cases, and load cases of item 2. The reference config checks the five
     rules of item 2. A host tests `V-node.union_boxes-1`.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"` (ADR-18SZ).

## Reason

- The hand landmarker of MediaPipe 1.2.2 tracks its hands in this way. No node did the job:
  `first_of` gives one value, and `merge`, `gate` and `hold_boxes` go row for row.
- The running mode `image` is a param: a rule that reads the graph was the rule of one
  upstream graph inside a generic node. That graph has the association only in its stream
  mode, so its pipeline writes `false`. Each other pipeline keeps the default.
- The rows of a union change their index. Thus item 1 gives the value of the previous frame
  its own instance source. Without it, a `hold_boxes` node on the two frames makes pairs of
  two different instances.

## Evidence

- The rule of `keep: first`, with `>`, the rectangle with no rotation and the threshold: the
  sources of [Implementer guidance](../../nodes/union_boxes.md#implementer-guidance)
  ([`hand_association_calculator.cc:82-113`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/calculators/hand_association_calculator.cc#L82-L113)).
  The new rects are also tested among themselves, also on the first frame.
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
| `keep: last`: a candidate goes when a later candidate overlaps it | The hand graph of MediaPipe of 2020, which Qualcomm-Exporter converts. It was in the spec in `2.0.0-alpha.3`, which no program release wrote. The user removed it with the features that only that graph needed. |
| A later candidate is tested only against the candidates of the first item | None. In a video it keeps two new boxes that overlap, which that graph does not do. |
| No overlap test in the running mode `image`, as a rule for a node with an item that depends on the previous frame | None. It was in the text of `2.0.0-alpha.3`. The param replaces it: a file states the rule, and a node does not find it from the graph. |
| Rows that keep their index; the smoothers and `redetect_trigger` at `I` > 1 | A body pipeline that smooths each person ([open work](../open-work.md)). |
| Track ids from the union, also the ids of tracked inputs | The `rect_id` of that graph. Two tracked inputs can hold the same id. `associate` gives the ids. |
| A limit of the rows after the model that takes the boxes | None. |

## Consequences

- skellytracker implements the node, with the param `image_overlap_test`, and the source `<id>@prev` (its commit `6b82e565f19f74ab80ce47d5c9bafe53e41e481b`, local).
- A `gate` at `I` > 1 on two instance sources no longer loads. No example has one.

## Alternatives rejected

- `@prev` at `I` = 1 behind each source but a union: the rows of a detector also change.
- An IoU of rotated boxes: the source uses upright boxes.

## Before acceptance

- The user must accept or refuse the change.
- To confirm, as text of a session: `keep: first` and its rule for one input; the param
  `image_overlap_test`, its name and its default; `detector_ran` of a source `<id>@prev` and
  of a union;
  `keep` and `max_instances` with no default; `set_params` can change `iou_threshold`; the
  name `union_boxes`; that each `@prev` adds a suffix.
