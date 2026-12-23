# Lens record

**Status:** draft. Format version 1.0.0-alpha.1. The [common rules](common.md) apply.
No program writes this record yet. The bench tests that give its measured values are not built.

A lens record describes one lens model, on any camera. Its key is `lens.lens_id`. The `nominal`
object is also the entry of the lens catalog.

[`examples/lens-record.json`](examples/lens-record.json) is an example with made-up values.

## 1. Top level

| Field | Value |
|---|---|
| `format` | `lens-record` |
| `format_version`, `writer`, `measured_on`, `tools` | See [common.md section 2](common.md#2-the-common-fields) |
| `lens` | [Section 2](#2-lens) |
| `nominal` | [Section 3](#3-nominal) |
| `measured` | [Section 4](#4-measured) |

## 2. `lens`

| Field | Value |
|---|---|
| `lens_id` | The lens id |
| `maker`, `model` | The two parts of the lens id |
| `mount` | `M12`, `CS` or `C` |
| `ir_filter` | `built-in`, `none` or `in-holder` |

## 3. `nominal`

The figures of the seller's sheet. Each can be `null`.

| Field | Value |
|---|---|
| `focal_length_mm` | mm |
| `f_number` | A number |
| `image_circle_mm` | mm |
| `view_angle_h_deg`, `view_angle_v_deg`, `view_angle_d_deg` | Degrees, with the sensor size of `for_sensor` |
| `for_sensor` | The sensor format that the seller gives the view angles for, for example `1/2.6`, or `null` |
| `distortion_percent` | The TV distortion of the seller, in % |

## 4. `measured`

Each value is a spread object ([common.md section 4](common.md#4-a-measured-value-of-more-than-one-copy)) or `null`.

| Field | Value |
|---|---|
| `copies` | The count of the copies of the lens that the bench measured |
| `focal_length_mm` | The fitted focal length in pixels × the pixel size, in mm |
| `t_number` | The T-number, relative to the reference lens |
| `t_number_reference` | The lens id of the reference lens: text, not a spread object |
| `f_number` | From the aperture photo. Only a reference lens has it. |
| `focus_setting_m` | The distance of best focus of the setting of the test, in m |
| `focus_near_m`, `focus_far_m` | The near limit and the far limit of the sharp range, in m |
| `focus_threshold` | The part of the peak sharpness that gives the two limits, for example 0.8: a number, not a spread object |

## 5. Versions

This section is the changelog of the lens record. The newest version is first.

### 1.0.0

- Released: no.
- Pre-release 1.0.0-alpha.1: 2026-12-22. The first draft ([ADR-D5KJ](decisions/entries/D5KJ-alpha-drafts-of-the-camera-lens-and-pairing-records.md)).
