# AWT7 — Spec change: the weighted merge of the NMS selection

**Status:** absorbed into [`selection-nms.md#weighted-merge`](../../post/object/selection-nms.md#weighted-merge), [`selection-nms.md#fields`](../../post/object/selection-nms.md#fields), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: item 1; a session chose the field of item 2 and items 3 to 6). On 2026-12-26 the user accepted the field of item 2 and items 3 to 6 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Merge overlapping boxes by their scores, instead of keeping only the best"; the question lists this entry; PR: pending). [ADR-4F2N](4F2N-weighted-merge-of-a-model-with-a-class-source.md) changes one rule of item 5.

## Decision

1. On 2026-12-25 the user answered yes to this question: "Should the spec gain two optional
   features, so the hand pipeline can match the 2020 graph more closely? Weighted merging of
   overlapping boxes. The 2020 graph averages overlapping palm boxes; ours keeps the best one.
   Measured effect: hand points move a median of 4.2 px in the 256 px model input.
   Repeated-edge padding for a crop. The 2020 graph repeats the edge pixels where a crop runs
   over the image edge; ours fills with a constant. Measured effect: none for most hands, a
   median of 2.4 px for crops over the edge. Three other differences would stay recorded as
   known differences and not be added: nearest-pixel crop sampling, the corner convention, and
   the resize mapping." This entry is the first feature.
   [ADR-F6AT](F6AT-replicate-border-of-an-affine-crop.md) is the second.
2. [Selection: NMS](../../post/object/selection-nms.md#fields) gets the optional field
   `nms.method` with the values `hard` and `weighted`. The default `hard` is the NMS before
   this change.
3. [Weighted merge](../../post/object/selection-nms.md#weighted-merge), as the source has it:
   the candidates are in descending score order. The cluster of the first row is each
   candidate whose IoU with the box of the first row is greater than `nms.iou_threshold`. The
   survivor has the mean of the four box values and of the `x` and the `y` of each keypoint,
   with the score of each row as its weight. It has the score of the first row. The clusters
   are not transitive, and two survivors can overlap. The question names only the boxes: the
   mean of the keypoints is the rule of the source.
4. Where the source gives no rule, or a defect, the text says:
   - Equal scores: the lower row index is first. The source sorts with no rule for a tie.
   - The first row is always in its cluster. In the source, a first row with no area has an
     empty cluster, and the loop stops and loses each later row.
   - The means and the IoU are in float64, with the IoU of the section. The source uses
     float32 on values divided by the input size.
   - `nms.score_threshold` stays strict, and `post_nms_top_k` applies to the survivors. A
     candidate with a NaN score goes before the merge.
   - The mean reads the corners of a box in order, as the IoU does. In the source, a box
     whose corners are not in order is empty, and no row merges with it.
5. New rule `V-post.object.selection.nms-2`: the two values of `method`. With `weighted`, the
   sidecar has no `class_field`, and its keypoints are `packed_keypoints` with only `x` and
   `y`. The other forms are in
   [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added).
6. [Bottom-up decode](../../post/keypoint/bottom-up.md#bottom-up-decode) links the merge.
7. The value stays `"2.0.0-alpha.2"`
   ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- The palm detector of the hand graph of MediaPipe of 2020 has `algorithm: WEIGHTED` with the
  threshold 0.3 and the IoU ([graph, lines 119 to 121](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/multi_hand_detection_cpu.pbtxt#L119-L121)). The function:
  the sort ([226](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/non_max_suppression_calculator.cc#L226)), the cluster with `>` ([316 to 325](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/non_max_suppression_calculator.cc#L316-L325)), the
  weights and the means of the box and the keypoints ([336 to 366](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/non_max_suppression_calculator.cc#L336-L366)), the
  copy of the first row with its score ([326](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/non_max_suppression_calculator.cc#L326)), and the stop of the loop
  ([372 to 374](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/non_max_suppression_calculator.cc#L372-L374)). It does not use its row limit.
- Item 5 lands only the measured form. The measured model has one class, no class source, and
  7 keypoints with `x` and `y`. The source compares no labels.

## Evidence

Each item is secondary. No MediaPipe run exists.

- Entry 1Z5W of Qualcomm-Exporter (`1z5w_geometry.py`, all 5,000 images of COCO val2017;
  branch `v2`, local): plain NMS in place of the weighted merge moves the 21 points of a hand
  by 7.1 / 36.5 / 81.8 pixels of the 256 px model input (median / 95 % / maximum, 3,507
  hands), and by 4.2 / 14.8 / 55.0 for 334 clear hands. The median of 4.2 px of the question
  is the one of the clear hands. The largest of the 7 palm points moves by 0.72 / 2.14 / 27.7.
- A message of a Qualcomm-Exporter session of 2026-12-25 (not committed): its reading of the
  source agrees with the reading of this entry on each point. On 133 images, 1,258 rows give
  291 survivors. A cluster has 4 rows at the median and 10 at most, and 70 survivors have one
  row. In 11 images, two survivors overlap above the threshold. No row has a side below
  3.25 px, and no image has two equal scores. A line-by-line port of the function and the
  port of entry 1Z5W agree on 3,000 random inputs. It reports that float32 and float64 differ
  by 2.2e-6 px or less there. Its script is not tracked, and a review reports up to 5.7e-5 px
  from a simulation.
- Four vector cases come from that port.

## Consequences

- A filter at `max(nms.score_threshold, confidence threshold)` before the merge, and a limit
  of the rows before it, change the means. The guidance says so.
- skellytracker does not implement `weighted` yet.
- The parity gate has no rule for a merge yet.
- A palm with a score equal to the threshold stays a known difference
  ([open work](../open-work.md#choices-to-revisit)).

## Alternatives rejected

- The stop of the loop of the source: a defect, not a rule.
- A second pass that removes a survivor that overlaps another: the source has none.

## Open work

[open-work.md](../open-work.md)
