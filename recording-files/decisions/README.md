# Decision log of recording-files

This log records the decisions of the module `recording-files/`: the take-folder spec, its
conformance list, its golden folders and its conformance tests
([ADR-YYP7](../../decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 4).
Read this file and [open-work.md](open-work.md) before you change a file of this module. The
[Rules](../../decisions/README.md#rules) and the [template](../../decisions/template.md) of the root
log apply. The root log has the decisions for the whole repository.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [5B03](entries/5B03-choices-for-the-format-changes-f1-to-f10.md) | Choices for F-1 to F-10: player marks, completion after a write error, tail repair, summary nulls, DHT order, F-5 as a player rule, test inputs | accepted |
| [76NN](entries/76NN-details-for-the-format-changes-f1-to-f10.md) | Details for F-1 to F-10 from a review: byte-field rows, tail repair steps, SFF-828, no-block file, terms, `stored_px`, tests | accepted |
| [6PNN](entries/6PNN-format-field-skellyspecs.md) | The format field is `skellyspecs`; no old name; adapter variables; golden folders made again | accepted |
| [91PB](entries/91PB-choices-for-the-v1-camera-file-rules.md) | Choices for SFF-896 to SFF-903 and SFT-774 to SFT-778: place, draft form, scope beyond Q741 and Q765, refusals, roundings, tests | accepted |
| [3XYN](entries/3XYN-v1-camera-file-rules-move-to-recording-files.md) | The v1 camera-file rules (time map, refused eras, frame table) move here from the skellycam player spec | accepted |
| [P3HY](entries/P3HY-one-semver-format-version-and-no-inner-versions.md) | One SemVer `format_version` for the take folder from `formats.toml`; `alpha.N` from the draft counter; no inner versions | accepted |
| [WD0P](entries/WD0P-a-lock-that-shows-that-a-take-is-recorded.md) | `.recording.lock`: each writer process of a recording holds a shared lock; a repair needs the exclusive lock | accepted |
| [DJK6](entries/DJK6-corrections-for-crashed-files-times-and-reasons.md) | Crashed files with no block or fragment, a damaged finished sidecar, no tail repair, the counter restart, and the order of the reason codes | accepted |
| [S9WV](entries/S9WV-stored-transforms-euler-order-and-undefined-cases.md) | The Euler order, the stored transforms of a run, and one result for each of seven undefined cases | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work is in [open-work.md](open-work.md).
