# 2GS8 — Workflow change: the texts of three workflow entries until the user decides

**Status:** absorbed into [`batch-conversion-check.md#output`](../../model-addition-workflow/batch-conversion-check.md#output), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry; PR: pending). From that date it supersedes [ADR-492R](../../../decisions/entries/492R-the-bundle-holds-the-script-and-the-hashes-of-input-b.md). Item 1 was withdrawn on 2026-12-25. A session wrote the entry on 2026-12-25, after two reviews and the review of an exporter session.

## Decision

The user did not see these changes. Each one makes a text weaker, or stops a text that no file
can pass. When the user accepts the entry, it supersedes
[ADR-492R](../../../decisions/entries/492R-the-bundle-holds-the-script-and-the-hashes-of-input-b.md).
The rules that stay are in the headings below.

1. Withdrawn on 2026-12-25. The user decided the comparison of fp16 with fp32 and its limits:
   [ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md), which supersedes
   [ADR-P55N](P55N-fp16-against-fp32-on-a-gpu-ep-before-the-hand-over.md). The first text of
   this item put a record with no limit in place of items 4 and 5 of ADR-P55N.
2. [Output](../../model-addition-workflow/batch-conversion-check.md#output), in place of the last
   sentence of item 4 of ADR-492R: a different hash of a file of input B is not a failure. The
   reviewer records the difference and runs the check with the files that its own run of the
   script gives.
3. [The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files),
   added to item 2 of [ADR-DF79](DF79-the-keypoint-gate-compares-whole-bins.md): a result of the
   inverse that is more than 0.01 from an integer fails the check of that item.

## Reason

- Item 1: the first form was the raw comparison and the final check of the gate, with the limits
  of the fp16 array file. No healthy fp16 file passes it (Evidence).
- Item 2: [the gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files)
  says that a different input tensor is not a failure, because two builds of a library can give
  other pixels. The two texts gave two results for the same cause.
- Item 3: a rounding to the nearest index hides a result between two bins. Such a result shows
  an inverse that is wrong, not a decode that differs.

## Consequences

- Each point that waits for the user is in the open work. ADR-D5SZ gives the forms of the
  comparison of item 1 that the sessions tested, and why each one failed.
- A fact of [ADR-2XB7](2XB7-rounding-allowance-of-the-final-check.md), with no change of a text.
  Its sentence "The condition holds" is a finding of the coordinating session of 2026-12-25, not
  a judgement of the user: the package has one float64 function for the points and one for the
  boxes of each model (`unproject_points` and `unproject_boxes` of
  `skellytracker/core/detectors/processing/post/unprojection.py`).
- Note of a review on ADR-2XB7: the allowance cannot hide a fault of the decode. For
  `(x - pad) / gain` in float32 against float64, the difference is at most 1.2e-4 px. It is 0.7
  of the allowance for camera sizes, and 1.45 of the allowance for a model input of 1000 with
  an extreme aspect.
- ADR-492R is now in the root log: its commit changed a file of `exporter-guide/`.

## Evidence

Each item is secondary.

- Ultralytics-Exporter, `ultralytics_exporter/parity/fp16_gpu.py` at
  `41b75c4d350838a92563391f3bc6057748baf3a0` (branch `v2`): 10 fp16 files of a one-stage
  family, 19 images, `cuda` and `trt-rtx`. With the first form of item 1, 0 of 10 files pass.
  64 to 84 % of the rows of a top-k output hold another object, and 38 to 77 % do so for fp32
  on a GPU EP against fp32 on the CPU EP. The final check has the export error of the CPU EP as
  its limit: a box differs by 0.471 px against a limit of 0.260 px.
- Qualcomm-Exporter, its entries 1Z5W and JQX6 with the script `jqx6_same_ep.py` (branch `v2`,
  local, not pushed): 120 inputs of a detector and 120 crops of a top-down model. 0 of 4 runs
  pass. The largest score difference of fp16 against fp32 on the same EP is 0.0086 and 0.038,
  against the limit 0.002. fp32 on a GPU EP against fp32 on the CPU EP differs by 0.0054 and
  0.032. No decision of the top-down model changes.
- The defect of ADR-P55N comes from a trial of an OpenMMLab-Exporter session, which is not
  committed there.

## Alternatives rejected

- A change of the three accepted entries: the body of a decided entry does not change
  ([Rules](../../../.agents/skills/change-decision-log/SKILL.md#rules)).
- New limits for item 1 in this entry: the user did not decide them.
