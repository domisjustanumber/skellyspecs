# Decision log of the sidecar spec

This log records the decisions that apply only to the model sidecar spec
([`model-sidecars/README.md`](../README.md)). It is the log of the sidecar spec
module. The [Rules](../../decisions/README.md#rules) of the root log apply to this log. To write an
entry, use the root [template.md](../../decisions/template.md). Read this file and
[open-work.md](open-work.md) before you change the spec, a sidecar or an example. Read an entry of
[historical.md](historical.md) only to find the reason for a decision.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [MJ9R](entries/MJ9R-final-limit-in-the-final-quantity.md) | `final_limit` of a detector is the export error in the final quantity, with no margin | accepted |
| [T52S](entries/T52S-package-check-with-the-model-spec-loader.md) | A contributor can check a sidecar with `skellytracker/core/model_spec/` at a recorded commit; the old `core/sidecar/` stays forbidden | accepted |
| [5NVK](entries/5NVK-parity-array-file-limit-512-kib.md) | A parity array file must be 512 KiB or smaller; a vector file stays at 256 KiB | accepted |
| [7QDA](entries/7QDA-pack-runs-in-the-checkout-environment.md) | `pack` runs in the environment of the `skellyspecs` checkout, as `pack --dry-run` | accepted |
| [5DVQ](entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md) | Parity arrays `__final_row_keypoints` and `__final_row_keypoint_scores` of a one-stage model; a `raw_limit` for each kind of column | accepted |
| [2XB7](entries/2XB7-rounding-allowance-of-the-final-check.md) | The final check of a coordinate permits one float32 step at the model input size more than the limit | accepted |
| [V59Y](entries/V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md) | fp16 against fp32 on a GPU EP before the hand-over: each score mean at most 0.05, and at most 10 % of the detections and of the keypoints fail | accepted |
| [DF79](entries/DF79-the-keypoint-gate-compares-whole-bins.md) | The keypoint gate compares the bin index of the two sides as integers | accepted |
| [D5SZ](entries/D5SZ-overflow-test-of-an-fp16-file-before-the-hand-over.md) | The largest value of each float16 tensor of an fp16 file must be 32752 or smaller in the fp32 run on the parity inputs, before the hand-over | accepted |
| [90PV](entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md) | The parity file of a model with both roles and packed keypoints holds only the 100 rows with the highest score; a tie goes to the lower index | accepted |
| [T862](entries/T862-keypoint-clamp-to-the-source-image.md) | Spec change: the optional `keypoint.decode.clamp_keypoints` clamps each unprojected keypoint to the source image | accepted |
| [AWT7](entries/AWT7-weighted-merge-of-the-nms-selection.md) | Spec change: `nms.method: weighted` gives each survivor the score-weighted mean of the boxes and the keypoints of its cluster | accepted |
| [F6AT](entries/F6AT-replicate-border-of-an-affine-crop.md) | Spec change: `crop_policy.border_mode: replicate` gives a pixel outside the image the value of the nearest pixel, before the interpolation | accepted |
| [741C](entries/741C-score-map-fit-generic-set.md) | Spec change: the fit procedure of the score map applies to each landmark schema; `fit` is required and lists the unannotated points | accepted |
| [59Y4](entries/59Y4-input-range-of-the-palm-detector.md) | The sidecar of the palm detector of the 2020 hand graph gives the model values from -1 to 1; the format does not change | accepted |

### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section. Find the pending
proposals of a section here.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [708M](entries/708M-home-of-a-sidecar-with-both-roles.md) | Spec change: the `role` of a sidecar gives its branch of the storage layout (`V-common.identity-9`); when a sidecar has both roles | none | proposed |
| [3H63](entries/3H63-score-of-a-keypoint-with-no-score-source.md) | Spec change: a keypoint with no score source has the score `1.0`; a keypoint with a coordinate that is not finite is missing | `post.keypoint.schema` | proposed |
| [RRP1](entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md) | Spec change: the output semantics `crop_score` and `binary_class` of a top-down coordinate model, with a required threshold | `post.keypoint.schema` | proposed |
| [VW9V](entries/VW9V-depth-of-a-keypoint-in-pixels.md) | Spec change: `z` with the new `depth_unit: input_pixel` is in model-input pixels, and the inverse of the resize does not change it; `pixel` is a source pixel | `post.keypoint.schema` | proposed |
| [2GS8](entries/2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) | Workflow change: a different hash of input B is not a failure, a result between two bins fails; its item on fp16 is withdrawn (V59Y) | none | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the sidecar spec and the spec defects are in [open-work.md](open-work.md).
