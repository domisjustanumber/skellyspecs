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
### Proposed

These entries are spec change proposals that wait for a decision of the user. Section is the spec
section of the change, or `none` when the change has no one section.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [A562](entries/A562-hand-side-associate-hands-output.md) | Spec change: a `keypoints` row gets `side`, the new node `associate` gives track ids for each camera, and the new output key `hands` delivers them | `node.associate` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the pipeline spec is in [open-work.md](open-work.md).
