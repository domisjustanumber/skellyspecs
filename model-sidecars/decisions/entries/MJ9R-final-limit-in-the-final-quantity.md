# MJ9R — `final_limit` of a detector is the export error in the final quantity, with no margin

**Status:** accepted, 2026-12-08 (user: rulings of the first test run of the exporter guide).

## Decision

1. `final_limit` of an `object_detector` in `parity/parity.yaml` is the export error of step 3 of
   [Parity](../../model-addition-workflow/parity.md#parity), measured in the final quantity. The
   contributor runs the upstream decode on the ONNX outputs of the upstream tensors, and compares
   the result with the upstream final values. `box` is in model-input pixels.
2. `final_limit` is the measured value. It has no margin and no floor.

The text is in [Manifest](../../model-addition-workflow/parity.md#manifest).

## Reason

- The text said "the export error of step 3" and did not name the quantity. The first test run read
  it as the error of the raw outputs. The gate then failed one fp16 YOLOX image: one box was 4.31
  source pixels off, with a tolerance of 0.97. Two scores were near a tie in fp16, and the NMS kept
  a neighbour anchor. An error of the raw outputs cannot show a change of the row that the NMS
  keeps. The final quantity shows it.
- No margin (item 2): the user ruled to keep the measured value as the gate.

## Consequences

- The fp32 check of the contributor passes at a ratio of exactly 1.0, because the limit and the
  check are the same measurement. A run on another CPU can fail by a small amount. A failure of the
  gate is then a finding for the session, not a reason to make the limit larger.

## Evidence

- OpenMMLab-Exporter ADR-0XHV (branch `v2`): the parity gates of `yolox-person` `m` and
  `rtmw-wholebody133` pass in fp32 and fp16 with this reading. The 4.31-pixel case is the fp16
  YOLOX image that failed with the raw reading.

## Alternatives rejected

- **The error of the raw outputs.** It fails a detector at an NMS tie that the export did not
  cause.
- **The measured value times 2, never below `raw_limit`.** The user kept the measured value.
