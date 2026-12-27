# 5DVQ — Workflow change: parity arrays for the keypoints of a one-stage model

**Status:** absorbed into [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: the answer to the question on the two arrays, the limit for each kind of column and the keypoint that is missing on one side; findings of two exporter sessions; a session chose the case with no score array of item 6, the last two sentences of item 8 and item 9). On 2026-12-26 the user accepted these three parts (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry; PR: pending).

## Decision

The text is in [Manifest](../../model-addition-workflow/parity.md#manifest),
[Array files](../../model-addition-workflow/parity.md#array-files) and
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files).

1. An array file of a model with both roles and packed keypoints holds the arrays of an
   `object_detector` model and two new arrays for each image.
2. `<image key>__final_row_keypoints` is float32, (K, P, 2): `x` and `y` in source pixels of the
   P points of each of the K rows of `<image key>__final_boxes`, in the order of these rows and
   of `keypoint.point_names`. The values are the final values of the upstream library, after its
   clamp when it has one. A point that the upstream library does not give is NaN.
3. `<image key>__final_row_keypoint_scores` is float32, (K, P). The file has it only when the
   keypoints have a score source.
4. `final_limit` of such a model has `box`, `score` and `keypoint`. `keypoint` is the export error
   of the keypoint coordinates in model-input pixels, measured as `box` is
   ([ADR-MJ9R](MJ9R-final-limit-in-the-final-quantity.md)). It has `keypoint_score` only with the
   score array.
5. The raw side has no new array: the array of the `packed_detections` output holds the keypoint
   columns at the rows of `<image key>__raw_rows`.
6. The gate does the `object_detector` check, then compares the keypoints of each pair of rows. It
   applies the missing rule of "Decoded keypoints" to the stored keypoints, with the score `1.0`
   when the file has no score array. A keypoint that is missing on the two sides passes. One that
   is missing on one side passes only when the score of the other side is `keypoint_score` or
   smaller; with no score array, it fails. Each other coordinate must be within `keypoint` times the
   resize scale, and each score within `keypoint_score`. The keypoints of a row that only one
   side keeps are not compared.
7. `tools/parity_check.py` and `tools/intake_bundle.py` do not change: they check the manifest
   keys and the form of each array file, and they read no array name and no key of `final_limit`.
   A test gives the tool a file with the new array.
8. For a `packed_detections` output, `raw_limit` can be a mapping from the kind of a column
   (`box`, `score`, `keypoint`, `keypoint_score`) to its limit, with the values that a box
   output and a score output have. A column of no kind uses the smallest limit. One number
   stays valid.
9. The measured `score` of `final_limit` includes each row that the export error moves across
   `min_score`, measured against the same row of the other side before the score threshold.

## Reason

- The workflow said that a model with another output form needs a proposal for its arrays. Two
  exporters have such a model now: YOLO26 pose of Ultralytics-Exporter (17 points with a score)
  and a palm detector of Qualcomm-Exporter (7 points with no score).
- The names have `row` in them. A top-down file has `<person key>__final_keypoints`, (K, 2), with
  K the number of keypoints of one person, and a person key is `<image key>_<name>`. With the
  name `__final_keypoints` for the two forms, a reader cannot tell an image key that has `_` from
  a person key. `<image key>__final_scores` is the box score already.
- A sigmoid in fp16 gives exactly `0` below a logit of about -17, so a keypoint with a very
  small score can be missing on one side only. The score limit is the margin for it.
- One number for a packed output gave the box limit, `0.05` or `1.0`, to its score columns.
- The clamp needs no rule: a clamp does not make a difference larger, so a clamped coordinate is
  in the limit when the coordinate before the clamp is.

## Consequences

- skellytracker, to do: the keypoint comparison of item 6 in its model gate.
- Each exporter writes the two arrays and the two limits in its parity script. Qualcomm-Exporter
  proposed the name `__final_keypoints`: it uses `__final_row_keypoints`.
- The sample of `model-sidecars/examples/parity/` does not change: it is an `object_detector`.

## Alternatives rejected

- A keypoint score array of ones for a model with no keypoint score: it stores a value that the
  model does not give.
- A top-down coordinate model in the same change: no open model needs it now.
