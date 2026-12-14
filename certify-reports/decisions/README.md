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
| [E4S8](entries/E4S8-format-1-13-0-platform-codec-usb-controller-and-host-fields.md) | Format 1.13.0: the platform, codec and USB controller items, the OS key, the GPU driver stack and the recording disk | accepted |
| [P5TB](entries/P5TB-format-1-13-0-failure-facts.md) | Format 1.13.0: failure facts from one word list | accepted |
| [8Q3X](entries/8Q3X-failure-text-templates-and-the-ste-check.md) | Failure descriptions from templates of each package, with a plain STE check | accepted |

### Proposed

These entries wait for a decision of the user. Section is the section or area of the change, or
`none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [ABF7](entries/ABF7-format-1-13-0-camera-model-by-usb-id-and-product-text.md) | Format 1.13.0: the camera model is the USB id and the product text | `summary` | proposed |
| [M8E0](entries/M8E0-passive-record-design.md) | The passive record: design so far (13 settled points) and open questions Q15 to Q24 | `passive_record` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the certify report format is in [open-work.md](open-work.md).
