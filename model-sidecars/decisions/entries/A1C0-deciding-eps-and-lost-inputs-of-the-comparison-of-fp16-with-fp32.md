# A1C0 — Workflow change: the comparison of fp16 with fp32 decides on the deciding EPs, and a file that loses an input fails

**Status:** absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R1 - How we check that an fp16 file is good enough. You set the limits. The sessions chose how the comparison is counted, and two further rules: an fp16 file fails if it gives unusable numbers for any input that works in fp32, and only results on CUDA, TensorRT and Core ML can fail a file. DirectML results are only recorded, because they depend too much on the graphics card. Do you accept that?"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-26. [open-work.md](../open-work.md) holds the open fact.

## Decision

The text is in
[Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).
It changes the text of
[ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md), which that heading
holds. The limits of ADR-V59Y do not change.

1. The exporter does the comparison on each deciding EP
   ([ADR-S6PW](S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md), item 5). Only a result on a
   deciding EP stops the hand-over of a file. A result on another GPU EP is a record, with the
   same values as in ADR-S6PW. It is valid for that GPU only.
2. An fp16 file loses an input on an EP when each value of the outputs of the reference for
   that input is finite, and the fp16 file on that EP gives a value that is not finite for it.
3. The reference is the fp32 file on the CPU EP.
4. A file that loses one input or more fails on that EP. The check has no share.
5. The limits of ADR-V59Y stay a comparison of the two files on the same EP.
6. The intake records the count of the lost inputs.

## Reason

- Item 1: the two fp16 checks, this comparison and step 9 of a score map, read alike.
- Items 2 and 4: the limits of ADR-V59Y are means and shares. The fp16 file of one size lost 6
  of 654 persons on one EP, and passed each limit. Step 9 uses only the points that have a
  score in the two files. The overflow test runs the fp32 file on the CPU EP. Thus no check
  found the loss (Evidence). The measured fault is values that are not finite, so item 2 counts
  only them.
- Item 3: on one GPU, the fp32 file on the GPU EP also lost persons. A reference on the same EP
  hides such a loss. The parity gate and the batch-conversion check run on the CPU EP, so the
  fp32 file on the CPU EP is the checked result.
- Item 5: the limits measure the effect of the precision alone, so the two files run on the
  same EP (ADR-V59Y item 1, ADR-S6PW item 2). The check of item 4 asks only if each value is
  finite. A difference of values between two EPs does not count in it, so its reference can be
  of another EP.

## Consequences

- An exporter runs the fp32 file on the CPU EP for each input of the comparison.
- A detection that only the fp32 file reports is not a lost input. It stays a one-side
  detection of the shares of ADR-V59Y.
- The limits of ADR-V59Y do not find an EP on which the fp32 file is wrong.
- With the measured files, two sizes fail on one GPU EP that is not a deciding EP of
  skellytracker. That result is a record and stops no file.

## Evidence

This session read OpenMMLab-Exporter ADR-G0WY and ADR-A3GM at the commit
`bc7edf3fcdbe6529b4610165d45c625762593f60` of its branch `dom/more-models`, which is not its
default branch. It did not run their scripts (secondary).

- ADR-G0WY, `directml` with an NVIDIA GeForce RTX 3070 and the driver 610.88, 654 persons: the
  fp16 file of `rtmw-wholebody133` `x-384` gives values that are not finite for 79 persons, and
  that of `x-256` for 6 persons. `x-384` fails the share of the keypoints (12.8 %). `x-256`
  passes each limit (score mean 0.003, share of the keypoints 1.6 %) and step 9 (0.0086). The
  count is 0 for each fp32 file and for each of the 17 other sizes.
- ADR-G0WY: the largest value of `x-384` in the overflow test is 1301.5, and the limit is 32752.
- ADR-A3GM, `directml` with an Intel UHD Graphics 770 and the driver 32.0.101.7088: the fp32
  file of `x-384` loses 62 of 102 persons. On `trt-rtx`, the fp16 files of `x-256` and `x-384`
  lose no person.

## Alternatives rejected

- An input is also lost when the reference gives a detection for it and the fp16 file gives
  none, or gives an instance with each keypoint missing: a detection that goes away near a
  threshold already counts in the shares of ADR-V59Y. With no share, one such input fails a
  good file, and no exporter measured this case. Known user: none.
- A share of the lost inputs with a limit above 0: no measurement gives the limit.
- The fp32 file on the same EP as the reference: it was wrong on one GPU (Evidence).
- The fp32 file on a deciding EP that passed, as a second reference: no rule tells what an fp32
  file passes on a GPU EP. Known user: an exporter with a set of inputs that is too large for
  the CPU EP.
- The CPU EP as the reference of the limits of ADR-V59Y: each measured number changes, and the
  user accepted the limits for two files on the same EP.

## Open work

- The count of the exporter of the Evidence has the form of item 2, but its reference is the
  fp32 file on the same GPU EP. No exporter ran the check with the reference of item 3.
