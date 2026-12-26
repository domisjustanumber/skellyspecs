# BJ1D — Workflow change: a chain reference replaces the parity reference on the input tensor

**Status:** accepted, 2026-12-26 (user: items 1 to 4; a session wrote items 5 to 10, which are to confirm, and the reading of item 1; PR: pending). It stays accepted: no absorb document of this repository holds the limits of the hand models of items 2 to 4. [A chain reference](../../model-addition-workflow/parity.md#a-chain-reference), [Manifest](../../model-addition-workflow/parity.md#manifest), [Array files](../../model-addition-workflow/parity.md#array-files) and [The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files) state items 5 to 10. [open-work.md](../open-work.md) lists the points that are to confirm.

## Decision

This entry supersedes
[ADR-V2EK](V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md).

1. The user answered "71 agree." to "Q71: remove the spec features that only the 2020 hand
   models needed." A session reads this answer as the end of the parity reference on the input
   tensor, which only those models used: its heading, the manifest keys `upstream_functions`,
   `input_environment` and `input_check`, the channel order and normalization check, and the
   gate result `no result`. The user did not name these parts. Items 1 to 5 of ADR-V2EK do
   not stay.
2. The user answered "70 agree." to "Q70: count it as a match if, on your sample recording, the
   typical difference is within 0.1 px, 95% of hands are within 1 px, and missed, extra and
   swapped hands are each 0.5% or less." The question had these conditions: the full sample
   recording, the pinned OpenCV, each frame starts from Google's previous result, a plain pass
   or fail, deliberate mistakes that the test must catch, and a depth limit once it is measured.
3. The user answered "76, yes." to "Should depth use the same limits you agreed for position:
   a typical difference within 0.1 px, and 95% of hands within 1 px?"
4. The user answered "in which case, yes." to "Should the hand models have to pass both tests,
   using these limits for the photo test: typical difference within 0.5 px, 95% of hands
   within 3 px, and missing, extra and swapped hands each 1% or less?" The photo test is the
   same recording with each frame as a separate image. The user set no depth limit for it.

   Items 2 to 4 are the limits of the hand models only. Items 2 and 3 are the part `stepwise`,
   and item 4 is the part `image`. The two parts must pass. The output of the hand models has
   depth, so the part `image` needs depth limits: they are not set, and the chain run of the
   hand models is not done until the user sets them. The intake of the hand models holds the
   numbers. No rule of the workflow holds one of them.
5. A chain reference is for models that an upstream program runs as a model chain, when that
   program gives only the final output, and the user accepted the reference. The models share
   one chain run: the upstream program on the source image, against the pipeline. Each model
   keeps its export error check on a tensor of the sidecar path.
6. The chain run has the part `image`. A pipeline with an `@prev` input also has the part
   `stepwise`, on one recording
   ([ADR-74DC](../../../tracker-pipelines/decisions/entries/74DC-a-pipeline-with-a-loop-is-compared-stepwise.md)).
   Each part has its own limits, and each part must pass.
7. A pairing rule is fixed before the run and recorded. The distance of a pair is its largest
   keypoint distance. The quantities are the keys of a part of `chain_check`.
8. The user sets a limit for each quantity of each part before the run. The depth limits and
   the class limit are required when the output has depth or two or more classes. With no
   limit, the chain run is not done, and parity is `to run`.
9. A negative control for each value that the run must prove, also for each constant that the
   export put into a graph. Each control must fail in one part or more. Else the result is
   `fail`. The reviewer does each part again with the package, and one control or more.
10. The gate has two results, `pass` and `fail`. A file with no compared item fails. The array
    file of a model of a model chain has no final array. The manifest key `chain_check` records
    the run. `parity_format` stays 2: no program release read the value.

The rules of ADR-V2EK that stay are its items 6 to 9: the arrays, the limits and the gate of a
top-down model with the `coordinate` decode, the raw limit of a coordinate output, the decision
rule on a stored value, and the rows after a weighted merge. Such a file now has no
`upstream_functions`: its final values come from the upstream library on the crop of its ROI.

## Reason

- The reference on the input tensor was for the hand models of 2020. The upstream of the hand
  models of the scope list is a program that takes an image and gives the points of each
  hand: no palm box and no tensor.
- The two programs differ by the pixels of a warp of the image library. An export error limit
  with no margin cannot pass, so the user decides the allowance, in its own key.
- A largest value has low power on thousands of instances. The median, the 95 % point and
  the rates describe the run, and the controls show that the gate can fail.
- The part `stepwise` alone does not test the path from the detector: 227 of the 4,876 hands
  of that run come from the detector, fewer than the 5 % that a 95 % point does not see.

## Evidence

Secondary: MediaPipe-Exporter-v2, read at the commits `78e0584a04b9dddda9041de3d9e81dd182f687ca`
(ADR-JFX7) and `66765a137dc6245b7b53851cb75d040b78f30086` (ADR-23N0) of its branch `v2`, which is
local. This session did not run its scripts. The recording has 3 views of 1,108 frames.

- Stepwise, OpenCV 5.1.0 (JFX7): 4,876 hands, 17 missing, 7 extra, 9 with the other side,
  median 0.0661 px, 95 % 0.6986 px; `z` median 0.0633 px, 95 % 0.4223 px.
- Single images, the package on the CPU (23N0): 3,875 hands, 19 missing, 15 extra, 20 with the
  other side, median 0.2318 px, 95 % 2.0240 px; `z` median 0.2257 px, 95 % 1.2141 px.
- Controls (JFX7): `z` with no division by 0.4 gives 11.19 px, and a target angle of 90 degrees
  gives 5.80 px.
- The 227 hands: a count on the stored arrays of that run, from a report.
- The missing and extra counts moved from 23 and 18 to 19 and 14 with another pairing distance
  (a report of the exporter session): thus the pairing rule is fixed before the run.
- No host of this spec did a chain run.

## Consequences

- skellytracker: the gate has two results, and the reviewer does the chain run with the
  package. `tools/parity_check.py` checks `chain_check`.
- The measurements of the removed reference stay as a record
  ([measurements](../evidence/parity-on-the-input-tensor.md)).

## Alternatives rejected

- A limit on the largest distance: one hand at a threshold decides the result.
- Stored final values of the upstream program for each frame: the files of a recording are
  above the 512 KiB limit.
- The limits in `final_limit`: that key is an export error with no margin (ADR-MJ9R).
