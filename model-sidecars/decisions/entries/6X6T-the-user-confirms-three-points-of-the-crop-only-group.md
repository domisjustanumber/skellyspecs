# 6X6T — The user confirms three points of the crop-only group

**Status:** done, 2026-12-29 (user; PR: pending).

## Decision

On 2026-12-29 the user confirmed three points of
[ADR-3DQA](3DQA-crop-only-group-of-a-landmark-schema.md) that a session chose. This entry
changes no rule and no text of the spec.

- The question: "Q110 - Details I chose for you: Do you accept the tag name `crop_only`, the
  three setting names and values above, and the three safety behaviours, as written?"
- The answer of the user: "Yes, accept them".
- The text above the question said this of the tag. `crop_only` is a tag, a yes/no key, on a
  group of points of a landmark schema. The nodes inside the pipeline can read the points of
  such a group. The results of a pipeline leave them out. The overlays never draw them. There
  is no naming rule: the tag alone decides, and the group does not need a special name.

The answer confirms these points of ADR-3DQA:

1. The name `crop_only` of the key (item 2).
2. No rule limits the name of a crop-only group (item 4).
3. The overlay draws no point of a crop-only group (items 3 and 6).

The answer does not confirm these points. [open-work.md](../open-work.md) lists them.

- The edges of item 6: the overlay draws no edge with a point of a crop-only group, or with a
  derived point that has such a point as a source. The text above the question names only the
  points.
- The parity text of item 8. The question does not name it.

The settings and the behaviours of the question are of the node `smooth_keypoints` of the
pipeline spec. The status of
[ADR-3TM0](../../../tracker-pipelines/decisions/entries/3TM0-smooth-keypoints-nan-box-size-and-depth-units-of-the-input.md)
records that part of the answer.

## Reason

- The status paragraph of ADR-3DQA is at its size limit. It cannot hold the question and the
  answer, so this entry holds them.
- The entry is `done`: it records one answer, and it has no rule of its own.
