# RJ1Y — Scope: the hand models of MediaPipe-Exporter join the scope list

**Status:** accepted, 2026-12-26 (user: "completely drop the Qualcomm exporter for now" and "first of all we'll do the hands model"; a session chose the file name and the variant of item 1). On 2026-12-26 the user accepted the file name and the variant (user: "Otherwise yes to R1-6", to the question "R6 - Version and scope details. This covers refusing files from older test versions with a clear error, and which Google file and size the hand models come from (`hand_landmarker.task`, full size, with its own image scaling). Do you accept these?"; the question lists item 1 of this entry; PR: pending).

## Decision

1. [Scope of this revision](../../changelog.md#scope-of-this-revision) gets this row:
   "MediaPipe-Exporter: the palm detector and the hand landmark model of `hand_landmarker.task`,
   variant `full`."
2. The sentence of that heading on Qualcomm-Exporter stays: that exporter is out of scope.
3. This entry adds no rule to the spec, and it accepts no change proposal. Each feature that
   the two models need is a change proposal of its own.

## Reason

- The scope list has two join events: the user accepts a change proposal that the model needs,
  or skellytracker lands the model. No event applied to these models. Thus the decision of the
  user needs this entry.
- The spec adds only the features that a model of the list needs. With the row, a proposal for
  the two models is in scope.
- The hand models were work of Qualcomm-Exporter, which converts the hand graph of MediaPipe of
  2020. The user moved the work to MediaPipe-Exporter and put the hand models first.

## Consequences

- The open-work point on the scope list and the models of Qualcomm-Exporter has its answer: the
  sentence on that exporter stays, and the hand models join from MediaPipe-Exporter.
- [ADR-AWT7](AWT7-weighted-merge-of-the-nms-selection.md) and
  [ADR-F6AT](F6AT-replicate-border-of-an-affine-crop.md) each added a feature for a hand model
  of Qualcomm-Exporter. This entry does not decide if a model of the list needs them.

## Open work

- The user confirms the file name `hand_landmarker.task` and the variant `full` of item 1
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
- A session compares each feature that the spec has for the hand graph of 2020 with the two
  models of the list.
