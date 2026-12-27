# 4F2N — Spec change: the weighted merge of a model with a class source

**Status:** absorbed into [`selection-nms.md#weighted-merge`](../../post/object/selection-nms.md#weighted-merge), [`selection-nms.md#fields`](../../post/object/selection-nms.md#fields), [`selection-nms.md#validation-rules`](../../post/object/selection-nms.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Merge overlapping boxes by their scores, instead of keeping only the best" with the note "Changed: now also works for models that detect several kinds of thing"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-26, after the requirement of the user: "R3&4 need to be generic so they can be used by future models that do similar things, not hand specific". [open-work.md](../open-work.md) holds the open fact.

## Decision

- Section: `post.object.selection.nms`, the headings
  [Weighted merge](../../post/object/selection-nms.md#weighted-merge) and
  [Validation rules](../../post/object/selection-nms.md#validation-rules).
- Change: a sidecar with `nms.method: weighted` can have a class source. This changes one rule
  of item 5 of [ADR-AWT7](AWT7-weighted-merge-of-the-nms-selection.md): "the sidecar has no
  `class_field`". Each other rule of that entry stays, as the heading Weighted merge states it.
  1. `V-post.object.selection.nms-2` does not refuse `class_field` with `weighted`.
  2. `nms.class_agnostic: false`, which is the default: the host does the merge for the
     candidates of each class by itself, as hard NMS does.
  3. `nms.class_agnostic: true`: one list holds the candidates of all classes. The survivor
     has the class index, the score and the row index of the first row of its cluster.
  4. The class filter stays before the merge (step 3 of the selection). A candidate that the
     filter drops is in no cluster.
  5. Step 5 of the selection sorts the survivors of all classes together: descending score,
     and a tie goes to the lower row index of the first row. `nms.post_nms_top_k` limits this
     one list.
  6. The keypoint limit of `V-post.object.selection.nms-2` stays: packed keypoints with only
     `x` and `y`.
  7. Vectors: the validator case of a sidecar with `class_field` is now valid, and six new
     numeric cases. The function `select_weighted` of the reference module groups by class.
     No landed numeric value changes.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.2"`: no program release wrote it.
- Models: none. No model in scope has a class source and this merge. The rule lands before a
  measured model, by the requirement of the user.

## Reason

- No new field: the two values of `nms.class_agnostic` are the two modes of the source, its
  option `multiclass_nms` on and off (Evidence).
- The order and the limit are those of hard NMS, so one text of step 5 applies to the two
  methods. The source with the option on also sorts the collected rows by descending score and
  then cuts the list.
- The tie rule is the rule of the object decode. The source has no order for equal scores.
- Item 6: the source gives no meaning for a keypoint score or a keypoint `z`. Its keypoints
  have `x` and `y` only, and the merge reads only them.

## Evidence

All upstream lines are of google-ai-edge/mediapipe at the commit of version 1.2.2. This
session read them. No run of the source exists for a model with classes, and no model with
classes is measured. The vector cases come from the section text.

- Option off, the default: one call takes all detections
  ([`non_max_suppression_calculator.cc:254-256`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L254-L256)).
  The loop that makes a cluster compares no label, and the survivor is a copy of the first
  detection
  ([`:358-368`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L358-L368)).
- Option on: the calculator groups the detections by label, merges each group by itself,
  sorts the collected rows by descending score and cuts the list
  ([`:223-252`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L223-L252)).
- The sort compares only the scores, with `std::sort`
  ([`:41-44`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L41-L44),
  [`:129-138`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L129-L138)).
  The groups are in the order of a hash map.
- The keypoints of a detection have `x` and `y`
  ([`:370-407`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L370-L407)).

The text does not follow the source in these points:

- With the option off, the source does not sort and does not cut the rows after the merge.
  The text does step 5 in each mode, as ADR-AWT7 item 4 has it for one class.
- A detection of the source can have two or more labels, and the calculator keeps the label
  with the highest score
  ([`:263-274`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/non_max_suppression_calculator.cc#L263-L274)).
  A row of a sidecar has one class.

## Consequences

- A host that implements `weighted` also reads `nms.class_agnostic` for the merge. This host
  work follows the entry.
- A sidecar with no class source gives the same rows as before.
- The row of
  [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added)
  on a weighted merge with a class source goes.

## Alternatives rejected

- To refuse a class source until a model is measured: the requirement of the user is a
  generic feature.
- A new field for the class mode: `nms.class_agnostic` has the two meanings.
