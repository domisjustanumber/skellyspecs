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
| [RJ1Y](entries/RJ1Y-the-hand-models-of-mediapipe-exporter-join-the-scope-list.md) | Scope: the palm detector and the hand landmark model of MediaPipe-Exporter join the scope list; Qualcomm-Exporter stays out of scope | accepted |
| [S6PW](entries/S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md) | Spec change: the fp16 check of a score map must pass on each deciding GPU EP of the host; a result on another GPU EP is a record | accepted |
| [MJ9R](entries/MJ9R-final-limit-in-the-final-quantity.md) | `final_limit` of a detector is the export error in the final quantity, with no margin | accepted |
| [T52S](entries/T52S-package-check-with-the-model-spec-loader.md) | A contributor can check a sidecar with `skellytracker/core/model_spec/` at a recorded commit; the old `core/sidecar/` stays forbidden | accepted |
| [5NVK](entries/5NVK-parity-array-file-limit-512-kib.md) | A parity array file must be 512 KiB or smaller; a vector file stays at 256 KiB | accepted |
| [7QDA](entries/7QDA-pack-runs-in-the-checkout-environment.md) | `pack` runs in the environment of the `skellyspecs` checkout, as `pack --dry-run` | accepted |
| [5DVQ](entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md) | Parity arrays `__final_row_keypoints` and `__final_row_keypoint_scores` of a one-stage model; a `raw_limit` for each kind of column | accepted |
| [2XB7](entries/2XB7-rounding-allowance-of-the-final-check.md) | The final check of a coordinate permits one float32 step at the model input size more than the limit | accepted |
| [DF79](entries/DF79-the-keypoint-gate-compares-whole-bins.md) | The keypoint gate compares the bin index of the two sides as integers | accepted |
| [90PV](entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md) | The parity file of a model with both roles and packed keypoints holds only the 100 rows with the highest score; a tie goes to the lower index | accepted |
| [5WFS](entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md) | Parity: a chain reference with `chain_check`; the control or the upstream source confirms each value of the chain run; the gate has `pass` and `fail` | accepted |
| [30ZA](entries/30ZA-no-sidecar-for-the-hand-models-of-2020.md) | No sidecar is made for the hand models of 2020; to confirm: a hand model of the scope list takes its normalization from MediaPipe 1.2.2 | accepted |

### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section. Find the pending
proposals of a section here.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [708M](entries/708M-home-of-a-sidecar-with-both-roles.md) | Spec change: the `role` of a sidecar gives its branch of the storage layout (`V-common.identity-9`); when a sidecar has both roles | none | proposed |
| [3H63](entries/3H63-score-of-a-keypoint-with-no-score-source.md) | Spec change: a keypoint with no score source has the score `1.0`; a keypoint with a coordinate that is not finite is missing | `post.keypoint.schema` | proposed |
| [RRP1](entries/RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md) | Spec change: the output semantics `crop_score` and `binary_class` of a top-down model, with a required threshold | `post.keypoint.schema` | proposed |
| [A1C0](entries/A1C0-deciding-eps-and-lost-inputs-of-the-comparison-of-fp16-with-fp32.md) | Workflow change: the comparison of fp16 with fp32 decides on the deciding EPs only, and an fp16 file that loses one input fails | none | proposed |
| [1DGM](entries/1DGM-an-accepted-near-miss-does-not-block-a-sidecar.md) | Workflow change: a `near-miss` row that the user accepted, with a measured effect, stays `near-miss` and does not block a sidecar | none | proposed |
| [VW9V](entries/VW9V-depth-of-a-keypoint-in-pixels.md) | Spec change: with `depth_unit: pixel`, the host scales `z` to source pixels with the factor of `x` of each unprojection step; no `input_pixel` | `post.keypoint.schema` | proposed |
| [2GS8](entries/2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) | Workflow change: a different hash of input B is not a failure, a result between two bins fails; its item on fp16 is withdrawn (V59Y) | none | proposed |
| [6CTF](entries/6CTF-a-graph-output-that-outputs-does-not-list.md) | Spec change: the ONNX graph can have an output tensor that `outputs` does not list; the host does not read it | `common.outputs` | proposed |
| [4F2N](entries/4F2N-weighted-merge-of-a-model-with-a-class-source.md) | Spec change: a sidecar with `nms.method: weighted` can have a class source, and the merge reads `nms.class_agnostic` | `post.object.selection.nms` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the sidecar spec and the spec defects are in [open-work.md](open-work.md).
