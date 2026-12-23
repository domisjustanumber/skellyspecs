# Decision log of the certify report format

This log records the decisions that apply only to the certify report format (`certify-reports/`).
It is the log of the certify report module
([ADR-6V2R](../../decisions/entries/6V2R-certify-report-format-in-skellyspecs.md)). The entries came from the log of skellycertify and keep
their IDs. The [Rules](../../decisions/README.md#rules) of the root log apply to this log. To write
an entry, use the root [template.md](../../decisions/template.md). Read this file and
[open-work.md](open-work.md) before you change the format. Read an entry of
[historical.md](historical.md) only to find the reason for a decision.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [TGN3](entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md) | Format 1.13.0-alpha.4: a camera that the run did not reach is `skipped`; more privacy forms; the NVIDIA versions of Linux | accepted |
| [ABF7](entries/ABF7-format-1-13-0-camera-model-by-usb-id-and-product-text.md) | Format 1.13.0: the camera model is the USB id and the product text | accepted |
| [26W6](entries/26W6-format-1-13-0-apple-silicon-usb-controller-recording-disk-and-crash-exit-code.md) | Format 1.13.0-alpha.3: an Apple silicon USB controller has its IOKit class name; skellycam writes the recording disk; the exit code is a fact | accepted |
| [9BCA](entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md) | Reason codes are fixed lower-case codes; an uncaught cause is `raised` with the class as the fact `error`; templates cover record-only codes | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [M8E0](entries/M8E0-passive-record-design.md) | The passive record: design so far (13 settled points) and open questions Q15 to Q24 | `passive_record` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the certify report format is in [open-work.md](open-work.md).
