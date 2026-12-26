# V2EK — Workflow change: a parity reference on the input tensor, and the parity files of a top-down coordinate model

**Status:** absorbed into [`parity.md#a-reference-on-the-input-tensor`](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor), [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`tools/parity_check.py`](../../../tools/parity_check.py), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: "Q43 yes", to the question of the Reason; a session chose the generic text of items 1 to 8; [open-work.md](../open-work.md) lists the points that are to confirm).

## Decision

The text is in [Parity](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor).

1. A reference on the input tensor. With the word of the user for one model, the upstream
   model and each upstream function after it run on the input tensor of the item. The optional
   manifest key `upstream_functions` says so, and it names the function of each kind of final
   array. An upstream function is code of the upstream library, or of a repository that the
   library loads at a fixed commit. The final arrays of one file can come from different
   functions.
2. With such a reference, step 4 and the difference from the full chain of the upstream are measurements, not
   gates. The final check does not check the preprocessing: only the SHA-256 of `inputs` and
   the vector cases check it.
3. The parity files of a top-down model with the `coordinate` decode: an item is one ROI. The
   arrays are `__roi` (float64, with the rotation), `__raw_<output name>`, `__final_keypoints`
   (float64, source pixels), `__final_depth`, `__final_crop_score` and `__final_binary_class`.
   `final_limit` has `keypoint`, `depth`, `crop_score` and `binary_class`.
4. A value with no upstream decision: the file holds the value of the upstream model, with no
   threshold and no conversion. The gate applies the rule of the sidecar to the two sides. A
   decision that differs passes only when the value of the package is within its limit of the
   threshold.
5. The gate of that model: each compared item must pass. `x` and `y` are compared in
   model-input pixels, with the rounding allowance of
   [ADR-2XB7](2XB7-rounding-allowance-of-the-final-check.md), which does not change. A depth has
   no rounding allowance.
6. For a file with `upstream_functions` and for that model, the final check compares an item
   only when its input tensor has the SHA-256 of `inputs`. The reviewer reports each other
   item with its key and the reason. The gate fails when it compares fewer than half of the
   items, and when it compares no item.
7. `nms.method: weighted`: the rows of the gate are the rows after the merge. The IoU of the
   excuse of a row that one side keeps is that of two first rows of clusters before the merge.
   A pair with a changed cluster has no allowance.
8. `parity_format` stays 2. The tool `tools/parity_check.py` accepts the optional key and
   checks its keys against the final arrays.

## Reason

- The question of the user: "Parity reference for the two hand models (final form): Should the
  pass-or-fail parity check use these upstream references, each called on the same input our
  path produces? Palm detector, model and decode: Qualcomm's library. Palm detector, merged
  boxes and points: the weighted merge function of the PyTorch port that Qualcomm's model
  comes from. Palm detector, scores: Qualcomm's library. Hand model: Qualcomm's library model
  on our crop, and its map-back function. Handedness and depth: compared with the model's raw
  output. Differences from the full 2020 graph: recorded as measurements, not part of pass or
  fail." The answer covers the references of these two models. Items 1 to 8 are the
  generic rules that make their parity files valid.
- The upstream chain of these two models cannot be the reference: its preprocessing
  differs from the sidecar by decisions of the user, and the graph of 2020 runs only in C++.
- Item 4 keeps code of the exporter out of a stored value: a threshold or a conversion in the
  parity script is a copy of the rule that the gate checks.
- Item 6: one grey level in 1 % of the input values moves a point of that model by up to 0.89
  px, against a limit of 2.6e-4 px. Without the rule, another OpenCV build fails a correct
  package. The share stops a pass with nothing compared.
- Item 8: no program release read the value 2
  ([ADR-5F2Q](../../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md) item 2;
  [ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 4). Each addition is optional, or it is the form of a model that had no form. Thus the
  four bundles that exist with the value 2 stay valid.

## Evidence

Secondary: a Qualcomm-Exporter session reported the numbers on 2026-12-25 (its entries A3EY
and YM4T, not pushed). This session did not read that repository, and git does not track the
scripts here. The package side was the ONNX file with the reference modules of this
repository at 7b89d2e, not skellytracker. The unit px is a pixel of the 256 px model input.

- A detector with the weighted merge, on the 13 parity images: 24 = 24 rows, each value within
  `final_limit` (box 1.5e-05 px, keypoint 2.8e-05 px, score 1.2e-06) plus the rounding
  allowance. Thus the allowance is sufficient after a merge, when the merge function gets
  float64 rows. With float32 rows, that function differs by up to 4.2e-05 px, which is above
  the allowance of 3.05e-05 px.
- On 613 images: 955 = 955 rows, no changed cluster with fp32. On the 13 parity images, no
  cluster changes with fp32 or fp16, on the CPU, CUDA or TensorRT RTX. With fp16 on 613
  images, 20 of 952 pairs have a changed cluster, with a move of up to 3.2 px.
- A top-down model with the `coordinate` decode: 27 items on 8 images, 23 present; the largest
  difference of a point is 2.6e-04 px. A float32 position has a rounding error of 1.3e-04 px,
  and a float32 call of the upstream map-back 2.1e-04 px.

## Considered and deliberately not added

| Feature | Known user and reason |
|---|---|
| An allowance for a pair with a changed cluster | None in a parity set: no measured case. The fp16 comparison of ADR-V59Y counts such rows in its share. |
| A second library in `upstream` | None: the library of the question loads the repository of the merge function. |
| A larger rounding allowance for a small crop | None: with float64 arrays, the allowance of ADR-2XB7 is sufficient. |
| A raw limit for a `z` in `m`, `mm` or `pixel`; arrays of a present flag or of a class | None. |

## Consequences

- skellytracker, to do: the final check of the new form, item 6 and item 7 in its model gate.
- The crop matrix is the same code on the two sides. An error in it shows only in the SHA-256
  of `inputs` and in the vector cases of the crop.

## Open work

[open-work.md](../open-work.md)
