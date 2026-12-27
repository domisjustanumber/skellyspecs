# V59Y — Workflow change: the limits of the comparison of fp16 with fp32 on a GPU EP

**Status:** absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: "Q47 yes", to the question of the Reason, for items 2 and 3; the earlier question of the same round, which the Reason quotes and which the same answer covered, gave the move limits of item 3; item 1 is kept from ADR-P55N; a session chose items 4 to 10). On 2026-12-26 the user accepted items 4 to 10 (user: "Otherwise yes to R1-6", to the question "R1 - How we check that an fp16 file is good enough. You set the limits. The sessions chose how the comparison is counted, and two further rules: an fp16 file fails if it gives unusable numbers for any input that works in fp32, and only results on CUDA, TensorRT and Core ML can fail a file. DirectML results are only recorded, because they depend too much on the graphics card. Do you accept that?"; the question lists this entry; PR: pending). [open-work.md](../open-work.md) holds the open facts.

## Decision

This entry supersedes
[ADR-P55N](P55N-fp16-against-fp32-on-a-gpu-ep-before-the-hand-over.md). The text is in
[Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).

1. Kept from ADR-P55N, as that heading states them: the exporter compares each fp16 file with
   its fp32 file on each GPU EP that it can run, before the hand-over; the run uses the package
   and its EP pack, on the same EP for the two files; a file that fails is not handed over as it
   is.
2. Scores: for each kind of score, the mean of `|fp16 - fp32|` over the pairs is 0.05 or smaller.
3. Positions: at most 10 % fail. A keypoint fails when it moves more than the larger of 1 px and
   1 % of the box diagonal. A box fails when its IoU is below 0.9 and it moves more than 1 px.
   A detection that only one file reports fails, and it is in no score mean. A score near a
   threshold does not excuse it.
4. The detections and the keypoints are two shares, each with the limit 10 %. A pair or a
   one-side detection is one position of the first share. A keypoint of a pair is one position
   of the second share.
5. The compared values are the results of the decode of the sidecar, with its selection and
   its thresholds, in model-input pixels. Each keypoint of a pair counts: no keypoint
   threshold applies. A keypoint with a coordinate that is not finite on one side only fails.
6. Rows pair one to one in each input, in the same class, the largest IoU first, with an IoU
   above 0. The instances of one crop of a top-down model are a pair when the two are present.
7. The kinds of score are the row score, the keypoint score, the crop score and the value of a
   binary class.
8. A box moves by the largest difference of its four coordinates. A keypoint moves by the
   distance of its `(x, y)` positions. The box diagonal is that of the fp32 box, or of the
   model input for a top-down model.
9. The inputs are at least the input tensors of the parity items. The limits apply to the full
   set. A file with no pair fails.
10. The intake records the counts, the mean of each kind of score, the two shares and the
    result.

The comparison has no limit for a depth value `z`.

## Reason

- The question of the user: "Should an fp16 file, compared with its fp32 file on the same GPU
  provider, have to meet both of these? 1. Scores: the average size of the difference is at most
  0.05, for each kind of score, over detections that both files report. 2. Positions: at most
  10 percent move too far or are reported by only one file. A detection that only one file
  reports counts in the second line only, so it is not counted twice. The rule stays a detector
  for gross faults, alongside the overflow test you already accepted." An earlier question of
  the same round gave the moves: "A keypoint moves too far beyond 1 percent of the box diagonal
  or 1 px, whichever is larger. A box counts when it overlaps by less than 0.9 and also moves
  more than 1 px."
- The two limits are between the worst healthy file and the smallest fault that the
  comparison found (Evidence).

## Consequences

- Item 1 of [ADR-2GS8](2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) is
  withdrawn. Item 6 of
  [ADR-D5SZ](D5SZ-overflow-test-of-an-fp16-file-before-the-hand-over.md) gives the state before
  this entry. The overflow test does not change.
- Correction of a sentence of ADR-D5SZ: its Consequences say that a limit relative to the box
  fails healthy files on boxes of 5 to 18 px. Most of those failures came from a fault of the
  fp16 file of that detector: its decode to pixels ran in float16. The counts were made with no
  floor of 1 px and no permitted share. They are not a reason for a limit of this entry.
- The comparison does not find a fault on few values, a small loss on each value, or a fault
  of `z`.

## Evidence

Each item is secondary, from messages of exporter sessions of 2026-12-25. This session did not
read those repositories. Each exporter used its own reading of the points of items 4 to 10; no
run used each definition of this entry.

- Ultralytics-Exporter, its entry 2FS6 (`2fs6_fp16_comparison_rule.py`; branch `v2`, local):
  10 files, 20 images, two EPs. Largest mean for a row score: 0.0127, with 45 pairs. Largest
  mean for a keypoint score: 0.00082. Largest share: 1 one-side row of 46, 2.17 %. With halved
  scores, the mean is 0.36 to 0.42.
- OpenMMLab-Exporter (not committed): the healthy files have a mean of 0.0103 or less on the
  parity items, and 0.09 % or less of failing positions, with a keypoint threshold of 0.4. Two
  sizes with an overflow have 0.24 to 0.35 and 36.8 to 45.3 %. Three sizes with an overflow
  pass: only the overflow test finds them.
- Qualcomm-Exporter, its entries JJ6E and 9FDX (branch `v2`, local): the healthy files have a
  mean of 0.0030 or less, and at most 2 one-side rows: 0.98 % and 1.12 % of the positions of a
  detector, and 0 of 74 instances of a top-down model. A wrong input range gives 75 % and 94 %.
  A fault that makes 46 absent instances present gives 38 %. With an excuse for a score within
  0.1 of its threshold, that fault passes: the threshold is 0.1, and the mean over the pairs
  stays at 0.0009.

## Alternatives rejected

- An excuse for a one-side row with a score near the threshold: see the Evidence.
- A limit for the largest difference of one item: a row that the NMS almost ties and a keypoint
  with two almost equal peaks fail healthy files (ADR-D5SZ).
- A limit for `z`: no measurement gives one. The known user is the hand model of
  Qualcomm-Exporter.

## Open work

[open-work.md](../open-work.md#points-that-wait-for-the-user)
