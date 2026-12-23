# Calibration Record Format Rules

These rules apply to work on the formats of the calibration records. The root
[`AGENTS.md`](../AGENTS.md) also applies.

- The normative documents of this module are [`common.md`](common.md),
  [`camera-record.md`](camera-record.md), [`lens-record.md`](lens-record.md) and
  [`pairing-record.md`](pairing-record.md).
- The decision log of the formats is in [`decisions/`](decisions/README.md). Read it with the root
  log. An entry whose files are all in `calibration-records/` goes there. An entry with files in
  another module goes in the [root log](../decisions/README.md).
- Each change of a format has a decision entry, a step of the version with
  `tools/format_versions.py bump` and a line in the last section of its spec.
- The three formats are alpha drafts. The owner did not accept them
  ([ADR-D5KJ](decisions/entries/D5KJ-alpha-drafts-of-the-camera-lens-and-pairing-records.md)).
- A record must not hold a sticker number, a device path, a host name, an image or free text. A
  serial number is only in `calibrated_on_unit` of a camera record ([common.md section 6](common.md#6-privacy)). An example obeys the same rule.
- An example with made-up values must say so in the spec that links it. Do not put a made-up value
  in the example of the camera record.
- Do not put a figure of a seller and a measured figure in the same field.
- skellycalibrations holds the writer. This repository does not change skellycalibrations. Name the
  work for the writer in [`decisions/open-work.md`](decisions/open-work.md).
