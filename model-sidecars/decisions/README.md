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
| [MJ9R](entries/MJ9R-final-limit-in-the-final-quantity.md) | `final_limit` of a detector is the export error in the final quantity, with no margin | accepted |
| [T52S](entries/T52S-package-check-with-the-model-spec-loader.md) | A contributor can check a sidecar with `skellytracker/core/model_spec/` at a recorded commit; the old `core/sidecar/` stays forbidden | accepted |
| [5NVK](entries/5NVK-parity-array-file-limit-512-kib.md) | A parity array file must be 512 KiB or smaller; a vector file stays at 256 KiB | accepted |
| [7QDA](entries/7QDA-pack-runs-in-the-checkout-environment.md) | `pack` runs in the environment of the `skellyspecs` checkout, as `pack --dry-run` | accepted |
| [90PV](entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md) | The parity file of a model with both roles and packed keypoints holds only the 100 rows with the highest score; a tie goes to the lower index | accepted |
| [5WFS](entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md) | Parity: a chain reference with `chain_check`; the control or the upstream source confirms each value of the chain run; the gate has `pass` and `fail` | accepted |
| [30ZA](entries/30ZA-no-sidecar-for-the-hand-models-of-2020.md) | No sidecar is made for the hand models of 2020; a hand model of the scope list takes its normalization from MediaPipe 1.2.2 | accepted |
| [3DQA](entries/3DQA-crop-only-group-of-a-landmark-schema.md) | Spec change: a group of a landmark schema can be crop-only (`groups[].crop_only`): its points only place the crop of a later model and are not landmarks | accepted |
| [4DET](entries/4DET-score-component-of-a-keypoint-coordinates-output.md) | Spec change: a `keypoint_coordinates` output can hold a score for each keypoint, with the new key `components` of the output | accepted |

### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section. Find the pending
proposals of a section here.

| # | Decision | Section | Status |
|---|----------|---------|--------|

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the sidecar spec and the spec defects are in [open-work.md](open-work.md).
