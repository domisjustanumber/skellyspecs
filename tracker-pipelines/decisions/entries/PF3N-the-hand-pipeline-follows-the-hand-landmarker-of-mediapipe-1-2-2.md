# PF3N — The hand pipelines of the 2020 graph are not made; to confirm: the hand pipeline follows the hand landmarker of MediaPipe 1.2.2

**Status:** accepted, 2026-12-26 (user: item 1; PR: pending). On 2026-12-26 the user accepted item 2, which a session chose (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?"; the question lists item 2 of this entry; PR: pending). The value `keep: last` of item 1 is back: the same answer accepted [ADR-2JKJ](2JKJ-union-boxes-and-prev-with-more-than-one-row.md), and the question said that this partly reverses the answer to Q71. It stays accepted: no absorb document states item 1, which is a decision on two pipelines that are not made.

## Decision

This entry supersedes [ADR-W7YW](W7YW-the-tracked-hand-pipeline-is-form-a.md) in full. The
rules of ADR-W7YW do not apply while its exporter is out of scope: the user said "for now".

1. The user said "completely drop the Qualcomm exporter for now". Thus the two pipelines of
   ADR-W7YW are not made: the tracked pipeline of form A, and the untracked pipeline that joins
   its one list of palm boxes. They were pipelines for the files of that exporter. The user
   also answered "71 agree." to this question: "Q71: remove the spec features that only the
   2020 hand models needed." Thus the features that only these pipelines used go:
   - the size rule `axis_aligned_bounds` of `boxes_from_points`
     ([ADR-2MYG](2MYG-boxes-from-points-axis-aligned-bounds.md), `rejected`);
   - the value `keep: last` of `union_boxes`
     ([ADR-2JKJ](2JKJ-union-boxes-and-prev-with-more-than-one-row.md)).
2. To confirm: the hand pipeline for the hand models of the scope list is a copy of the hand
   landmarker of MediaPipe 1.2.2. One file serves each running mode. The guidance of the node
   sections gives its values:
   [boxes from points](../../nodes/boxes_from_points.md#authoring-guidance),
   [union boxes](../../nodes/union_boxes.md#authoring-guidance) and
   [flag when](../../nodes/flag_when.md#authoring-guidance).

## Reason

- Item 1: the hand models of the scope list are those of MediaPipe-Exporter
  ([ADR-RJ1Y](../../../model-sidecars/decisions/entries/RJ1Y-the-hand-models-of-mediapipe-exporter-join-the-scope-list.md)).
  The pipelines of ADR-W7YW were for the hand graph of 2020, which Qualcomm-Exporter converts.
  That exporter is out of scope.
- Item 2: the graph of 1.2.2 has other rules than the graph of 2020. A tracked box stays and
  a new palm box that overlaps it goes. The box of the next frame is measured in the rotated
  frame. The number of hands is an option.

## Consequences

- The record of the measurements of the 2020 pipelines stays:
  [measurements](../evidence/hand-loop-measurements.md). No rule uses it.
- A pipeline file for the hand models lands with its bundle, after the two sidecars.

## Open work

- The user confirms item 2 ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
