# Pairing record

**Status:** draft. Format version 1.0.0-alpha.1. The [common rules](common.md) apply.
No program writes this record yet. The bench tests that give its measured values are not built.

A pairing record describes one lens model on one camera model at one image size. Its key is
`camera`, `lens_id`, `width` and `height`.

The intrinsics of a pairing go as a submission, with the ChArUco corners as evidence. The pairing
record names that submission and adds the bench figures that have no such evidence.

[`examples/pairing-record.json`](examples/pairing-record.json) is an example with made-up values.

## 1. Top level

| Field | Value |
|---|---|
| `format` | `pairing-record` |
| `format_version`, `writer`, `measured_on`, `tools` | See [common.md section 2](common.md#2-the-common-fields) |
| `camera` | An object with the values of the camera identity, as in [section 2 of the camera record](camera-record.md#2-camera) |
| `lens_id` | The lens id |
| `width`, `height` | The image size in pixels |
| `copies` | The count of the lens copies that the record uses |
| `setup` | [Section 2](#2-setup) |
| `model` | [Section 3](#3-model) |
| `field_of_view` | [Section 4](#4-field-of-view-and-distortion) |
| `distortion` | [Section 4](#4-field-of-view-and-distortion) |
| `relative_illumination` | [Section 5](#5-relative_illumination) |
| `sharpness` | [Section 6](#6-sharpness) |
| `mjpeg_typical_frame_bytes` | A spread object: the typical MJPEG frame size with this lens, in bytes, or `null` |
| `derived_from` | [Section 7](#7-a-record-that-comes-from-another-image-size), or `null` |

Each measured number of this record is a spread object
([common.md section 4](common.md#4-a-measured-value-of-more-than-one-copy)), unless its row says
that it is not.

## 2. `setup`

| Field | Value |
|---|---|
| `focus_setting_m` | The distance of best focus, in m: a number |
| `ir_filter_fitted` | `true` or `false` |

## 3. `model`

| Field | Value |
|---|---|
| `name` | `brown_conrady` or `kannala_brandt` |
| `coefficients` | An object: the name of each coefficient with its value. `brown_conrady` has `k1`, `k2`, `p1`, `p2`, `k3`. `kannala_brandt` has `k1`, `k2`, `k3`, `k4`. The values are numbers of the median copy, not spread objects. |
| `fitted` | A list of the coefficient names that the fit changed. The other coefficients are 0. |
| `fx`, `fy`, `cx`, `cy` | The focal lengths and the principal point, in pixels |
| `fit_error_px` | The RMS error of the fit, in pixels |
| `holdout_error_centre_px`, `holdout_error_corner_px` | The RMS error on the corners that the fit did not use, in the centre and in the corners of the image |
| `session_difference_px` | The difference between the two board sessions, in pixels |
| `submission` | The id of the intrinsics submission, or `null`. Its form comes with the submission format. |

## 4. Field of view and distortion

| Field | Value |
|---|---|
| `field_of_view.h_deg`, `.v_deg`, `.d_deg` | From the model, in degrees |
| `distortion.tv_percent` | The TV distortion, in % |
| `distortion.corner_percent` | The distortion at the corner, in % |

## 5. `relative_illumination`

| Field | Value |
|---|---|
| `at_50_percent`, `at_70_percent`, `at_100_percent` | The level at 50%, 70% and 100% of the image height, in % of the centre |
| `grid` | 9 rows of 9 numbers, from the top left: the level of each cell in % of the centre, for the median copy |

## 6. `sharpness`

| Field | Value |
|---|---|
| `video_format` | The mode string of the test |
| `mtf50_centre` | MTF50 at the centre, in cycles per pixel |
| `mtf50_mid` | A list of 4 values: the mid points, clockwise from the top left |
| `mtf50_corner` | A list of 4 values: the corners, clockwise from the top left |

## 7. A record that comes from another image size

A mode that is a pure crop or a pure scale of another mode can take its model from that mode.

| Field | Value |
|---|---|
| `mode` | The mode string of the source |
| `check_error_px` | The RMS error of the derived model on a check capture of this image size, in pixels |

## 8. Versions

This section is the changelog of the pairing record. The newest version is first.

### 1.0.0

- Released: no.
- Pre-release 1.0.0-alpha.1: 2026-12-22. The first draft ([ADR-D5KJ](decisions/entries/D5KJ-alpha-drafts-of-the-camera-lens-and-pairing-records.md)).
