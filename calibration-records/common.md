# Rules for the three calibration records

**Status:** draft. Format version 1.0.0-alpha.1 of each record. skellyspecs gives the versions in
[`formats.toml`](../formats.toml).

A calibration is three linked records. Each record is one JSON file.

| Record | Describes | Key | Spec |
|---|---|---|---|
| Camera record | One camera model with one firmware, with any lens | The values of the camera identity | [`camera-record.md`](camera-record.md) |
| Lens record | One lens model, on any camera | `lens.lens_id` | [`lens-record.md`](lens-record.md) |
| Pairing record | One lens model on one camera model at one image size | `camera`, `lens_id`, `width` and `height` | [`pairing-record.md`](pairing-record.md) |

## 1. The file

- The file is JSON in UTF-8, with LF line ends. Its top level is one object.
- A writer must write each field that the spec of the record does not mark optional.
- A value that was not measured is `null`. A writer must not write a guess, and must not write 0
  for a value that it does not have.
- A reader of major version N reads each record of major version N. It ignores each field that it
  does not know.

## 2. The common fields

Each record starts with these fields.

| Field | Value |
|---|---|
| `format` | `camera-record`, `lens-record` or `pairing-record` |
| `format_version` | The version of the format, for example `1.0.0-alpha.1` |
| `writer` | An object: `name` and `version` of the program that wrote the file |
| `measured_on` | The date of the newest measurement in the record, as `YYYY-MM-DD` |
| `tools` | An object: the name of each other tool that made a value of the record, with its version as text. `{}` when there is none. A lens record and a pairing record name Caliscope and MTF Mapper here when they used them. |

## 3. A seller's figure and a measured figure

A figure of a seller and a figure of the bench never have the same field.

- A seller's figure is in an object with the name `nominal`.
- A measured figure is in an object with the name `measured`, or in a field whose table says
  "measured".
- A writer must store a measured figure as measured. It must not add padding to it.

## 4. A measured value of more than one copy

A measured value of a lens record or a pairing record is a spread object.

| Field | Value |
|---|---|
| `value` | The median of the copies |
| `copies` | The count of the copies: an integer of 1 or more |
| `low` | The lowest value |
| `high` | The highest value |

With one copy, `low` and `high` have the value of `value`.
The camera record of format 1.0.0-alpha.1 holds plain numbers, and one field `units_measured`.

## 5. Identifiers

| Identifier | Form | Example |
|---|---|---|
| USB id | `vvvv:pppp`, four lower-case hexadecimal digits two times | `1bcf:2d50` |
| Product text | The product text of the camera after the filter of rule 16 source 3 of [section 6 of the certify report format](../certify-reports/report-format.md#6-privacy-rules), or `null` | `DECXIN Camera` |
| Lens id | `<maker>-<model>`: lower-case letters, digits and `.`, in parts with `-` between them. It matches `^[a-z0-9]+(-[a-z0-9.]+)+$`. | `acme-m12.2.8mm-f2.0` |
| Mode | The mode string of the certify report format: `<width>x<height>@<fps>/<fourcc>` | `1920x1200@120/MJPG` |

## 6. Privacy

A record must not hold these:

- a sticker number;
- a serial number, but for `calibrated_on_unit` of the camera record, which names the unit of the
  calibration;
- a device path, a host name or a user name;
- an image, or a path to an image;
- free text. Each text value is an identifier of [section 5](#5-identifiers), a name of a camera
  control, or a word from a list of the spec of the record.

The results of each copy stay in the local bench folder. They use the field names of these specs,
with the sticker number added. They are not a record of this module.

## 7. License of the data

The data of a shared record has the license CC0 1.0. This document has the license of this
repository.

## 8. Versions

- skellyspecs gives the version of each of the three formats in [`formats.toml`](../formats.toml).
  Change a version only with `tools/format_versions.py bump`.
- The three formats have their own versions. A change of one record does not change the version of
  another record.
- The last section of each spec is its changelog. It has one heading for each version.
- A change that adds an optional field is a minor change. A change that removes or renames a field,
  changes the meaning or the unit of a field, or makes an optional field required is a major
  change.
