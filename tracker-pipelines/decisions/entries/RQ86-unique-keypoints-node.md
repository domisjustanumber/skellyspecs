# RQ86 — Spec change: unique-keypoints-node

**Status:** proposed, 2026-12-26 (skellyspecs session). The user answered "69 agree. 70 agree. 71 agree." to the questions on a hand pipeline that copies the hand landmarker of MediaPipe 1.2.2. No question named this node: each rule here is to confirm. On 2026-12-26 the user answered a request to accept the new nodes: "R3&4 need to be generic so they can be used by future models that do similar things, not hand specific". This is a requirement and no acceptance. A session then changed `base_points` from three points to two or more.

## Decision

- Sections: `node.unique_keypoints` (new) and `pipeline.graph`.
- Change: a new glue node makes the rows of a `keypoints` value unique.
  1. The node [`unique_keypoints`](../../nodes/unique_keypoints.md#behaviour) has one required
     input `keypoints` and one output `keypoints`, with the `I`, the instance source, the
     point names and the groups of the input.
  2. `base_points` names two or more points. The base length of a row is the largest
     distance between two of them that are not missing. Row `b` is a duplicate of an earlier row `a` that stays when
     `min_points` or more points are nearer than `distance_ratio` times the larger base
     length, and the IoU of the two point boxes is greater than `iou_threshold`.
  3. The tests are strict: `<` for a distance and `>` for the IoU. The row with the lower
     index stays. A row that goes removes no row.
  4. A duplicate row becomes a padding row at its index. The node moves no row. A padding
     row of the input stays.
  5. A missing point is never near, and the point box has only the points that are not
     missing. A row with fewer than two base points that are not missing has no base
     length and is not compared: it stays, and no row is a duplicate of it.
  6. The four params are required and have no default. `set_params` can change
     `distance_ratio` and `iou_threshold`.
  7. New rules `V-node.unique_keypoints-1` (two or more point names of the input, each one
     time only) and
     `V-node.unique_keypoints-2` (`min_points` is not greater than `P`).
  8. The node runs in each running mode. It keeps no state.
  9. [Graph](../../graph.md#behaviour) item 8 names the node as a source of a padding row.
     The type list and the glue node list have the node.
  10. Vectors: 22 cases, and a load test of the reference model. With three base
      points, each result is the result of the rule for exactly three points.
- Version: the pipeline spec stays `2.0.0-alpha.3`, because no program release wrote it.

## Reason

- A top-down keypoint model can find one instance in two boxes: a detector box and a tracked
  box that do not overlap enough can be on one hand. The hand landmarker of MediaPipe 1.2.2
  removes such a hand in its two modes. No node did the job: `union_boxes` reads boxes
  before the model, and the duplicate shows only in the points.
- A padding row, not a shorter array: [Graph](../../graph.md#behaviour) item 8 says that no
  row is dropped but by a `union_boxes` node, and a later node pairs the rows by index.
- No default: the four values are facts of one upstream graph. A default hides them in a
  file for another model.
- Two or more base points: the scale of an instance needs two points, and a body model has
  no three points that copy the three of a hand. The two shoulders are an example. The rule
  of the hand landmarker is the case with three points.
- The name: the node makes the rows unique. A name with "duplicate" says the opposite of
  the output.

## Evidence

- The rule, its three tests and the scan order: the sources of
  [Implementer guidance](../../nodes/unique_keypoints.md#implementer-guidance).
- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. Its copy of the graph has this step.
- No host of this spec ran the node. The vector cases come from the section text.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| Defaults 0.2, 10 and 0.2 | The hand landmarker of MediaPipe. The values belong to one model family. |
| A scan from the last row | None. The calculator has the option, and the hand landmarker does not use it. |
| A test on `boxes` rows | None. `union_boxes` does an overlap test of boxes. |
| An output that says which row was a duplicate | None. |
| A base length from a point box, for a model with no two points that are far from each other in each pose | None. |

## Consequences

- skellytracker implements the node. The host work for a missing base point follows this
  entry.
- A hand pipeline puts the node after the hand landmark model and before `associate`.

## Alternatives rejected

- A row that goes makes the array shorter: it breaks the pairing by index of graph item 8.
- A mode of `gate`: a gate reads each row alone, and this rule compares two rows.
- No test for a row with one missing base point: one missing point then switches the test
  off, and a duplicate stays. No source has a rule for a missing point.

## Before acceptance

- The user must accept or refuse the change.
- To confirm, as text of a session: the name; two or more base points, which no source
  has; each rule of item 5, which no source has;
  params with no default; which params `set_params` can change.
