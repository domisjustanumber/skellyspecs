# BJ1D — Workflow change: a chain reference replaces the parity reference on the input tensor

**Status:** accepted, 2026-12-26 (user: items 1 and 2; a session wrote items 3 to 9, which are to confirm).

## Decision

This entry supersedes
[ADR-V2EK](V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md). The text
is in [A chain reference](../../model-addition-workflow/parity.md#a-chain-reference),
[Manifest](../../model-addition-workflow/parity.md#manifest),
[Array files](../../model-addition-workflow/parity.md#array-files) and
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files).

1. The user answered "71 agree." to "Q71: remove the spec features that only the 2020 hand
   models needed." The parity reference on the input tensor goes: its heading, the manifest keys
   `upstream_functions`, `input_environment` and `input_check`, the channel order and
   normalization check, and the gate result `no result`. Items 1 to 5 of ADR-V2EK do not stay.
2. The user answered "70 agree." to "Q70: count it as a match if, on your sample recording, the
   typical difference is within 0.1 px, 95% of hands are within 1 px, and missed, extra and
   swapped hands are each 0.5% or less." The question had these conditions: the full sample
   recording, the pinned OpenCV, each frame starts from Google's previous result, a plain pass
   or fail, deliberate mistakes that the test must catch, and a depth limit once it is measured.
   These numbers are the limits of the hand models. Their intake holds them. No rule of the
   workflow holds one of them.
3. A chain reference is for models that an upstream program runs as a chain, when that program
   gives only the final output of the chain, and the user accepted the reference. The models
   share one chain run: the upstream program on the source image, against the pipeline.
4. Each model keeps its export error check on a tensor of the sidecar path. The run compares
   no input tensor. It compares the instances, the keypoints in source pixels, `z` and the
   class.
5. A pairing rule is fixed before the run and recorded. The distance of a pair is its largest
   keypoint distance. The quantities are `median`, `p95`, `missing`, `extra`, `other_class`,
   `depth_median` and `depth_p95`.
6. The user sets a limit for each quantity before the run, in `chain_check.limit`. A limit of
   a chain is not a `final_limit`. With no limit for a quantity, the result is `to run`.
7. A negative control for each value that the run must prove: each one must fail. A value whose
   control does not fail is `unverified`.
8. The gate has two results, `pass` and `fail`. A file with no compared item fails. The array
   file of a model of a chain has no final array, and the reviewer does the chain run again
   with the package. A pipeline with an `@prev` input runs stepwise
   ([ADR-74DC](../../../tracker-pipelines/decisions/entries/74DC-a-pipeline-with-a-loop-is-compared-stepwise.md)).
9. The manifest key `chain_check` records the run. `parity_format` stays 2: no program release
   read the value.

The rules of ADR-V2EK that stay are its items 6 to 9, in
[Array files](../../model-addition-workflow/parity.md#array-files) and
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files):
the arrays, the limits and the gate of a top-down model with the `coordinate` decode, the raw
limit of a coordinate output, the decision rule on a stored value, and the rows after a
weighted merge. One thing changes: such a file has no `upstream_functions`, and its final
values come from the upstream library on the crop of the ROI of the item.

## Reason

- The reference on the input tensor was for the hand models of 2020, whose upstream was a
  library with functions on a tensor. The hand models of the scope list have another upstream:
  a program that takes an image and gives the points of each hand.
- That program gives no palm box and no tensor. Thus steps 4 and 5 have no reference for one
  model, and only the chain has one.
- The two programs differ by the pixels of a warp of the image library. An export error limit
  with no margin cannot pass, so the allowance is a decision of the user with its own key.
- A largest value near 1 px has low power on thousands of instances. The median, the 95 %
  point and the rates describe the run, and the controls show that the gate can fail.

## Evidence

- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. On 3 views of 1,108 frames, stepwise, with OpenCV 5.1.0: 4,876
  hands, 17 missing, 7 extra, 9 with the other side, median 0.0661 px, 95 % 0.6986 px,
  maximum 29.3 px; `z` median 0.0633 px, 95 % 0.4223 px, maximum 9.8 px. A free run with the
  older warp: 22 missing, 25 extra, median 0.1378 px. Its controls: `z` with no division by
  0.4 gives 11.19 px, a target angle of 90 degrees gives 5.80 px, and a zero border gives a
  maximum of 3.82 px.
- Secondary, from a report of the exporter session: the missing and extra counts moved from
  23 and 18 to 19 and 14 when the pairing distance changed. This is the reason of the rule to
  fix the pairing rule before the run.
- No host of this spec did a chain run.

## Consequences

- skellytracker: the gate has two results, the manifest has `chain_check` and not the three
  removed keys, and the reviewer does the chain run with the package.
- `tools/parity_check.py` checks `chain_check`: each measured value against its limit, and
  that each control fails.
- The measurements of the removed reference stay as a record
  ([measurements](../evidence/parity-on-the-input-tensor.md)).

## Alternatives rejected

- A limit on the largest distance: one hand at a threshold decides the result.
- Stored final values of the upstream program for each frame: no array form is measured, and
  a recording gives files above the 512 KiB limit. The reviewer runs the upstream program.
- The limits in `final_limit`: that key is an export error with no margin (ADR-MJ9R).

## Open work

- The points to confirm, and the depth limit, which the user has not set
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
