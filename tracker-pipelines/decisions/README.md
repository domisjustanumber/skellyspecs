# Decision log of the pipeline spec

This log records the decisions that apply only to the pipeline spec (`tracker-pipelines/`). It is the
log of the pipeline spec module
(skellytracker ADR-3SF2). The
[Rules](../../decisions/README.md#rules) of the root log apply to this log. To write an entry, use
the root [template.md](../../decisions/template.md). Read this file and
[open-work.md](open-work.md) before you change the pipeline spec. Read an entry of
[historical.md](historical.md) only to find the reason for a decision.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [PF3N](entries/PF3N-the-hand-pipeline-follows-the-hand-landmarker-of-mediapipe-1-2-2.md) | The hand pipelines of the 2020 graph are not made; the hand pipeline follows the hand landmarker of MediaPipe 1.2.2 | accepted |
### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [Z80X](entries/Z80X-keypoints-output-and-one-subject-models.md) | Spec change: the output `keypoints` with the names of the model, and keypoint models of one subject with no boxes | `pipeline.outputs` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the pipeline spec is in [open-work.md](open-work.md).
