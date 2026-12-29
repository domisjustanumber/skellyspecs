# 0PJT — Spec change: crop-only-groups-in-a-pipeline

**Status:** absorbed into [`README.md#terms`](../../README.md#terms), [`graph.md#behaviour`](../../graph.md#behaviour), [`outputs.md#fields`](../../outputs.md#fields), [`outputs.md#behaviour`](../../outputs.md#behaviour), [`outputs.md#validation-rules`](../../outputs.md#validation-rules), [`assign_keypoints.md#validation-rules`](../../nodes/assign_keypoints.md#validation-rules), [`merge.md#validation-rules`](../../nodes/merge.md#validation-rules), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Okay, yeah. So if it's follows the same kind of lines as the other Onyx models, where image in, stuff comes out, or key points come out, I think, yeah, it's a standard key points model, and I agree.", to the question "Accept the crop-points design: do you accept these four points? 1. A group of points is marked crop-only with a yes/no setting on the group. 2. Crop-only points are left out of what a pipeline delivers, while nodes inside the pipeline still see them. 3. No mapping to standard point names, and no node, may move a crop point into a group of real points. 4. A model with only crop points may have no skeleton."; PR: pending). A session wrote the entry on 2026-12-29. [Notes at acceptance](#notes-at-acceptance) tells which points of the question cover each item.

## Decision

- Sections: `pipeline.graph`, `pipeline.outputs`, `node.assign_keypoints` and `node.merge`.
  The terms of the [README](../../README.md#terms) get the term "crop-only group".
- Change: a `keypoints` port can hold a crop-only group, and no delivered output holds one.
  1. A group is crop-only when its landmark schema marks it. It is crop-only at each port
     that holds it, also under another name: the node id for a schema with one group, and the
     slot name of an adding slot of `assign_keypoints`. Each node that keeps a group of its
     input keeps it crop-only ([Graph](../../graph.md#behaviour) item 7).
  2. Each node reads a point of a crop-only group as it reads each other point of its input.
     The mark changes the result of no node. A `boxes_from_points` node reads the points by
     their names. A tap shows the group. No group of a `mediapipe_tasks` node is crop-only.
  3. Omission: the delivered value of `wholebody`, `holistic` and `hands` leaves each
     crop-only group out. The `point_names`, the `groups` and the `edges` of the output
     schema have no point of such a group. The value of the port does not change
     ([Outputs](../../outputs.md#behaviour) item 12).
  4. For the checks of the groups of `V-pipeline.outputs-4`, the groups of the port are its
     groups that are not crop-only, in their order. A port with only crop-only groups fails
     the check of each key.
  5. No node copies the value of a point of a crop-only group into a group that is not
     crop-only. The new rule `V-node.assign_keypoints-6`: when the group of `source` is
     crop-only, each key of `map` is a point of a crop-only group of `target`.
     `V-node.merge-6` now also refuses a part whose group is crop-only. For
     `V-node.first_of-2`, two groups are the same only when they have the same mark.
  6. Each other rule that counts the groups of a schema or of a port counts a crop-only
     group. Thus a file can hold only one node of a schema with a group of landmarks and a
     crop-only group (`V-pipeline.graph-10`), and such a model is not a part of `merge` and
     not a `source` of `assign_keypoints`.
  7. The port of a sidecar with an empty `keypoint.skeletons` and no overlay skeleton has no
     edge ([Outputs](../../outputs.md#behaviour) item 2).
  8. The change adds no node type, no port type, no input and no param. The reference model
     and the JSON Schema do not change: the reference model does not know the mark, and the
     host checks the rules of item 5 at load. The change has no vector case, because a case
     needs the mark as a new input of the reference model.
- Version: the pipeline spec stays `2.0.0-alpha.3`.

## Reason

- The sidecar spec gets the mark `groups[].crop_only` of a landmark schema
  ([ADR-3DQA](../../../model-sidecars/decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)).
  The user decided on 2026-12-29 that crop points can be a keypoint model, in a group of a crop
  kind. That entry has these words of the user. They do not cover the items of this entry.
- No new node: skellytracker ADR-9HTX item 13 says "No hand box node: two `boxes_from_points`
  nodes do the work". The crop points come through a `keypoints` port, and the existing node
  makes the box.
- Item 1: the name of a group can change at a port, so the mark belongs to the group and not
  to its name. Each rule tests the mark.
- Item 3 uses the canonical form of the sidecar spec, which has no point of a crop-only group
  ([Canonical mapping](../../../model-sidecars/post/keypoint/canonical-mapping.md#behaviour)
  item 5). Each `keypoints` output delivers the canonical form, so the outputs need no step of
  their own.
- Item 4: a body model can give the group `body` and a crop-only group in one output. The
  output `wholebody` of its port must load with no `merge` node, and `hands` must load for a
  model with one group of landmarks and a crop-only group.
- Item 5 makes item 3 true by the rules. The session read each path of a point value:
  - `map` of `assign_keypoints`, also with a replacing slot: the new rule closes it.
  - An adding slot: the group keeps its mark under the slot name.
  - A replacing slot with no `map`: a crop point has no canonical name, so it fills no point.
  - A part and `map` of `merge`: `V-node.merge-6`. A group of `body` keeps its mark.
  - `associate`, `unique_keypoints`, `smooth_keypoints`, `gate` and `first_of` keep the
    points and the groups of their input.
  - A skeleton edge: the output schema has no edge with a point of a crop-only group.
- Item 6: the behaviour is a refusal that the rules of today give. The first models need no
  more: the body model is one node, and each crop model has one group.

## Alternatives rejected

- A role or a `boxes` output for such a model, or a node that makes a box from a model
  output: a new node type for a job that `boxes_from_points` does.
- A schema with one group of landmarks and a crop-only group gives its group of landmarks
  the id of the node: no model of today needs it.
- A refusal at load in place of the omission: the port of a `keypoints` output must hold no
  crop-only group. The delivered value is then always the full value of the port, and the
  spec has such a refusal for a rotated box (`V-pipeline.outputs-5`). But no node removes a
  group from a value but `merge`, and `merge` gives only the two fixed layouts. A file with a
  body model that has a crop-only group then needs a `merge` node or a new node only to drop
  that group, also for `hands`, which no `merge` layout fits.

## Notes at acceptance

- The answer of the user covers these items, by the points of its question:
  - Point 2, left out of what a pipeline delivers, while the nodes still see the points:
    items 2 and 3, and item 4, whose checks read the groups that the output delivers.
  - Point 3, no node moves a crop point into a group of real points: the two node rules of
    item 5.
  - Point 4, no skeleton: item 7.
- These follow from the accepted points and from the rules of before:
  - Item 1: point 1 puts the mark on the group, and points 2 and 3 need the mark at each
    port.
  - The sentence of item 5 on `V-node.first_of-2` follows from item 1.
  - Item 6 states what the rules of before give. It changes no rule.
  - Item 8 states facts.
- The host does the checks of the groups at load. No host implements the mark.
