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
| [2QFX](entries/2QFX-a-new-version-of-a-landed-model-bundle.md) | A new version of a `landed` `model` bundle is `submitted` again; no `@` in the name of a fields file | accepted |
| [MJ9R](entries/MJ9R-final-limit-in-the-final-quantity.md) | `final_limit` of a detector is the export error in the final quantity, with no margin | accepted |
| [K9X5](entries/K9X5-landed-means-the-spec-commit-on-main.md) | The response state `landed` means that the spec commit is on `main` of skellyspecs; the skellytracker pin follows and does not change the state | accepted |
| [T52S](entries/T52S-package-check-with-the-model-spec-loader.md) | A contributor can check a sidecar with `skellytracker/core/model_spec/` at a recorded commit; the old `core/sidecar/` stays forbidden | accepted |
| [5NVK](entries/5NVK-parity-array-file-limit-512-kib.md) | A parity array file must be 512 KiB or smaller; a vector file stays at 256 KiB | accepted |
| [7QDA](entries/7QDA-pack-runs-in-the-checkout-environment.md) | `pack` runs in the environment of the `skellyspecs` checkout, as `pack --dry-run` | accepted |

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
