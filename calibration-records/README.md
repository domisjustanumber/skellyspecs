# Calibration records

**Status:** draft for the review of the owner. Format version 1.0.0-alpha.1 of each of the three records
([ADR-D5KJ](decisions/entries/D5KJ-alpha-drafts-of-the-camera-lens-and-pairing-records.md)).

This module holds the formats of the three records of a calibration: the camera record, the lens
record and the pairing record. The bench tool calbench of skellycalibrations writes them. The plan
of skellycalibrations gives the tests that make each value.

| File | Content |
|---|---|
| [`common.md`](common.md) | The rules for the three records: the file, the common fields, nominal and measured figures, the spread of a value, the identifiers, the privacy rules and the versions |
| [`camera-record.md`](camera-record.md) | The camera record: one camera model, with any lens |
| [`lens-record.md`](lens-record.md) | The lens record: one lens model, on any camera |
| [`pairing-record.md`](pairing-record.md) | The pairing record: one lens model on one camera model at one image size |
| [`examples/`](examples/) | One example of each record. The camera record has measured values of one camera. The other two have made-up values. |
| [`decisions/`](decisions/README.md) | The decision log of the formats and its [open work](decisions/open-work.md) |

## Version

skellyspecs gives the version of each format in [`formats.toml`](../formats.toml): `camera-records`,
`lens-records` and `pairing-records`. The last section of each spec is its changelog.
