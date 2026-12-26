# V2EK — Workflow change: a parity reference on the input tensor, and the parity files of a top-down coordinate model

**Status:** absorbed into [`parity.md#a-reference-on-the-input-tensor`](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor), [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`tools/parity_check.py`](../../../tools/parity_check.py), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: "Q43 yes", to the question of the Reason; a session chose the generic text of items 1 to 10; items 1, 3, 4 and 5 and the marked parts of items 6 and 9 are to confirm, and [open-work.md](../open-work.md) lists each point).

## Decision

The text is in [Parity](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor).

1. To confirm: a reference on the input tensor needs two things. The user accepted each
   difference of the preprocessing from the upstream, and the intake and the manifest name each
   one. The user accepted this reference for the model. The upstream is the library of
   `upstream`. A port by the exporter is only for a measurement.
2. The upstream model and each upstream function after it get the input tensor of the item.
   `upstream_functions` names the function of each kind of final array, or `constant: one
   class`. An upstream function is code of the upstream, or of a repository that it loads at a
   fixed commit.
3. To confirm: the six permitted steps of the parity script; float64 values for a function
   after the model; the Inverse of the sidecar in the parity script, which the final check then
   does not check.
4. To confirm: step 4 is a measurement and a pass gate. The gate is the channel order and
   normalization check: the two preprocessings on inputs where no accepted difference changes
   a value, with a colour input and the limit 0.01 grey levels. `input_check` records it. The
   difference from another full chain is a measurement.
5. To confirm: the gate has the results `fail`, `no result` and `pass`. For a file with
   `upstream_functions`, the result is `fail` when a check of a compared item fails. If not, it
   is `no result` when an image is not reproduced, an item has another input tensor or no item
   is compared. It is `pass` only when each item of each image is compared. The share of step
   1 does not apply. With another ONNX Runtime version than `onnx_runtime`, the result is
   `no result`: no measurement exists.
   `input_environment` records the package with its full version, the accelerated branch, one
   thread and the system. The script and the reviewer set one thread and that branch.
6. The parity files of a top-down model with the `coordinate` decode: an item is one ROI. The
   arrays are `__roi`, `__raw_<output name>`, `__final_keypoints`, `__final_depth`,
   `__final_crop_score` and `__final_binary_class`. `final_limit` has `keypoint`, `depth`,
   `crop_score` and `binary_class`, not rounded down. The file has `upstream_functions`. To
   confirm: the author gives the ROIs, and `__roi` and `__final_keypoints` are float64.
7. A value with no upstream decision: the file holds the value of the upstream model, with no
   threshold and no conversion. The gate compares the two values within the limit. The
   decision of the package must be the result of the sidecar rule on the stored value, except
   within the limit of the threshold.
8. The gate of that model: each compared item must pass. `x` and `y` are compared in
   model-input pixels, with the rounding allowance of
   [ADR-2XB7](2XB7-rounding-allowance-of-the-final-check.md), which does not change. A depth has
   no rounding allowance.
9. `nms.method: weighted`: the rows of the gate are the rows after the merge. The IoU of the
   excuse of a row that one side keeps is that of two first rows of clusters before the merge.
   A pair with a changed cluster has no allowance. To confirm: the first row of a stored row is
   the candidate with the nearest score, of those with an IoU above `nms.iou_threshold`.
10. `parity_format` stays 2. `tools/parity_check.py` checks the three keys of the reference, the
    items and the limits of the arrays of each form, and the arrays of the form of item 6.

## Reason

- The question of the user: "Parity reference for the two hand models (final form): Should the
  pass-or-fail parity check use these upstream references, each called on the same input our
  path produces? Palm detector, model and decode: Qualcomm's library. Palm detector, merged
  boxes and points: the weighted merge function of the PyTorch port that Qualcomm's model
  comes from. Palm detector, scores: Qualcomm's library. Hand model: Qualcomm's library model
  on our crop, and its map-back function. Handedness and depth: compared with the model's raw
  output. Differences from the full 2020 graph: recorded as measurements, not part of pass or
  fail." The answer covers the references of these two models. Items 1 to 10 are the
  generic rules that make their parity files valid.
- The full upstream chain cannot be the reference: its preprocessing differs from the sidecar
  by decisions of the user.
- Item 4: without the gate, a sidecar with a wrong colour order passes, because the two sides
  get the same tensor.
- Item 5: a small change of the input tensor moves a final value by more than its limit. A
  share of compared items is wrong in two directions: a wrong crop of few items passes, and
  another build of the image library fails a correct package.
- Item 7 keeps code of the exporter out of a stored value.
- Item 10: no program release read the value 2
  ([ADR-5F2Q](../../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md) item 2;
  [ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 4). Thus the four bundles that exist with the value 2 stay valid.

## Evidence

[Measurements for a parity reference on the input tensor](../evidence/parity-on-the-input-tensor.md):
secondary numbers of an exporter session, from one machine. A processor with AVX-512, an AMD
processor, an ARM processor and the CPU dispatch of OpenCV are not tested.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| A share of the items that the gate must compare | None: the measured share is 25 to 27 of 27, or 0. |
| An allowance for a pair with a changed cluster | None: no measured case in a parity set. |
| A second library in `upstream` | None: the library of the question loads the repository of the merge function. |
| A larger rounding allowance for a small crop | None: with float64 arrays, the allowance of ADR-2XB7 is sufficient. |
| The form of item 6 with a reference on the image | None. |
| A raw limit for a `z` in `m`, `mm` or `pixel`; arrays of a present flag or of a class | None. |

## Consequences

- skellytracker, to do: the final check of the new form, and items 5 and 9 in its model gate.

## Open work

[open-work.md](../open-work.md)
