# H5VC — Workflow change: the raw limit of a normalized box output

**Status:** absorbed into [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (a session; nobody asked the user; PR: pending). To confirm: items 1 and 2.

## Decision

The text is in [Manifest](../../model-addition-workflow/parity.md#manifest), at `raw_limit`.

1. The value in pixels is divided by the same factor for a box output as for a
   `keypoint_coordinates` output: 1 for `pixel`, the larger side of the model input for
   `normalized_01`, and half of that side for `normalized_11`. For a box output, the space is
   `object.decode.box_space`.
2. `raw_limit` has one number for the output. Thus an input that is not square uses its larger side.

## Reason

- The text gave the value of a box output in pixels only. For a normalized output, 0.05 is 5 % of the
  input side, and such a limit finds no fault.
- Item 2: each axis has its own side. The larger side gives the smaller limit, so no axis gets more
  than the value in pixels.

## Consequences

- The kinds `box` and `keypoint` of a `packed_detections` output use the same values, and packed
  keypoints use `box_space` too. Thus the division applies to them.
- A box output in pixels keeps its limit. `parity_format` stays 2.

## Evidence

Secondary, from the RF-DETR bundle of Roboflow-Exporter, 2027-01-01: the output `dets` is
`normalized_01`, and its limits for an input of 384 pixels are 0.05 / 384 = 0.00013 with fp32 and
1.0 / 384 = 0.0026 with fp16. The author used this division before the text had it.

## Alternatives rejected

- One limit for each axis: the form of `raw_limit` then changes for a small gain.
