# Camera record

**Status:** draft. Format version 1.0.0-alpha.1. The [common rules](common.md) apply.

A camera record describes one camera model with one firmware, with any lens. calbench of
skellycalibrations writes it. Its key is the camera identity of [section 2](#2-camera): two camera
models can have the same USB id, and another firmware can behave in another way.

[`examples/camera-record.json`](examples/camera-record.json) is an example.

## 1. Top level

| Field | Value |
|---|---|
| `format` | `camera-record` |
| `format_version`, `writer`, `measured_on`, `tools` | See [common.md section 2](common.md#2-the-common-fields) |
| `units_measured` | The count of the units of this camera model that the record uses: an integer of 1 or more |
| `camera` | [Section 2](#2-camera) |
| `usb` | [Section 3](#3-usb) |
| `controls` | [Section 4](#4-controls) |
| `modes` | [Section 5](#5-modes): a list, one object for each mode |
| `image_orientation` | [Section 6](#6-image_orientation), or `null` when it was not tested |
| `behaviours` | [Section 7](#7-behaviours): a list of words |
| `response_curve` | `null` in this version. A later version gives the table of exposure against level. |

The timing fields of the camera timing tests are not in this version.

## 2. `camera`

| Field | Value |
|---|---|
| `usb_id` | The USB id |
| `product` | The product text after the filter, or `null` |
| `device_release` | The device release of the USB device descriptor (`bcdDevice`) as 4 hexadecimal digits, or `null` |
| `firmware_version` | The firmware version that the camera gives in a control of the maker, or `null` |
| `firmware_serial` | The serial text of the USB device, only when it has the form of a version: 2 to 4 groups of digits with `.` between them. Else `null`. A writer must not write a serial text of another form. |
| `fingerprint` | 64 lower-case hexadecimal digits: a SHA-256 of what the camera declares ([2.1](#21-the-fingerprint)) |
| `descriptors_sha256` | 64 lower-case hexadecimal digits: the SHA-256 of the USB descriptors of the device, as the device sends them at the speed of `link_speed_mbps`. `null` when a writer cannot read them. |
| `link_speed_mbps` | The speed of the link of the test in Mbit/s: 480, 5000 or 10000 |
| `named` | The name that a person gave the model ([2.2](#22-named)) |
| `calibrated_on_unit` | Optional. An object with `serial`: the serial number of the unit of the calibration, or `null` when the camera gives none. It is not a part of the camera identity. |
| `nominal` | An object with the seller's figures. Each can be `null`. |
| `nominal.sensor` | The sensor name in upper case, for example `AR0234` |
| `nominal.colour` | `mono` or `colour` |
| `nominal.pixel_size_um` | The pixel size in µm |
| `nominal.native_width`, `nominal.native_height` | The native resolution in pixels |
| `nominal.lens_mount` | `M12`, `CS` or `C` |

These values are the camera identity: `usb_id`, `product`, `device_release`, `firmware_version`,
`firmware_serial`, `fingerprint`, and `descriptors_sha256` with `link_speed_mbps`. Each unit of one
model with one firmware gives the same values. The identity does not tell two units of one model
apart. A program gets each value with no rights of an administrator.

A program matches a camera to a record with this rule:

| Result | When | What the program does |
|---|---|---|
| `unknown` | `usb_id` or `product` is not the same | The record is of another model. Do not use it. |
| `other-firmware` | The two are the same, and `device_release`, `firmware_version`, `firmware_serial` or `fingerprint` is not. Or `link_speed_mbps` is the same and `descriptors_sha256` is not. | Do not trust the figures of the record. |
| `exact` | Each other case | Use the record. |

A camera sends other descriptors on a slower link. So `descriptors_sha256` counts only when
`link_speed_mbps` is the same. The rule does not use `named` or `calibrated_on_unit`.

### 2.1 The fingerprint

The fingerprint is the SHA-256 of the UTF-8 text of one JSON object with sorted keys and no spaces:

- `modes`: the sorted list of the mode strings of each MJPEG mode of the camera;
- `controls`: for each control that the driver lists, its control ID as 8 hexadecimal digits, with
  the list of its type, minimum, maximum, step and default;
- `extension_units`: the sorted list of the GUIDs of the UVC extension units.

It uses no value of a control. This version gives the fingerprint of the Linux V4L2 driver only.

### 2.2 `named`

| Field | Value |
|---|---|
| `maker` | 1 to 40 letters, digits, spaces and `. _ + -`. It starts with a letter or a digit. |
| `model` | The same form |
| `sensor` | The sensor name in upper case, or `null` |
| `colour` | `mono`, `colour` or `null` |

A person gives these values. They are not measured and they are not a seller's figure.

## 3. `usb`

| Field | Value |
|---|---|
| `speed` | `high` (480 Mbit/s), `super` (5 Gbit/s) or `super-plus` (10 Gbit/s): the speed of the link of the test |
| `usb_version` | The USB version that the camera declares, for example `3.20` |
| `stream_transfer` | A list with `isochronous`, `bulk` or the two: the transfer types of the video stream |

## 4. `controls`

An object. Each name is a control of the camera from this list: `gain`, `exposure_100us`,
`sharpness`, `backlight_compensation`, `hue`, `hflip`, `vflip`, `rotate`. A control that the camera
does not have is not in the object.

Each control is an object with `minimum`, `maximum`, `step` and `default`: integers in the unit of
the camera. `exposure_100us` is the exposure time in units of 100 µs.

Some cameras use `backlight_compensation` and `hue` to set a trigger mode. The range in this object
is then the range of the trigger modes. This version has no field for the meaning of each value.

## 5. `modes`

One object for each mode that the camera offers and the test measured.

| Field | Value |
|---|---|
| `mode` | The mode string |
| `relation` | The relation of the mode to the native resolution: `full`, `crop`, `scale`, `binned`, or `null` when it was not measured |
| `crop_box` | For `crop`: `[left, top, width, height]` in native pixels. Else `null`. |
| `scale` | For `scale` and `binned`: the ratio of the mode width to the native width. Else `null`. |
| `fps_held` | Measured: the lowest frame rate of a step of the test, in frames per second |
| `declared` | [5.1](#51-declared) |
| `measured` | [5.2](#52-measured), or `null` when the mode gave no result |
| `conditions` | [5.3](#53-conditions) |

### 5.1 `declared`

The figures that the camera declares in its USB descriptors. They are not measured.

| Field | Value |
|---|---|
| `max_frame_bytes` | The largest frame, in bytes |
| `max_bit_rate`, `min_bit_rate` | In bit/s |

### 5.2 `measured`

The MJPEG worst case of the mode: the step of the test with the largest frames.

| Field | Value |
|---|---|
| `bytes_max`, `bytes_p99`, `bytes_mean` | The largest frame, the 99th percentile and the mean, in bytes |
| `bit_rate` | The mean bit rate of the worst step, in bit/s |
| `frames` | The count of the frames of the worst step |
| `frames_dropped`, `frames_broken` | Counts for all steps of the mode |
| `jpeg_quality_min`, `jpeg_quality_max` | The approximate JPEG quality factor of the luma tables, 1 to 100: the lowest and the highest value of the steps |
| `subsampling` | `4:2:2`, `4:2:0`, `4:4:4` or `4:0:0` |
| `limited_by` | What sets the worst case: `scene`, `encoder` (the camera lowers the quality to hold a bit rate), `link` (the frames fill the USB setting), or `null` when the test cannot tell |

### 5.3 `conditions`

| Field | Value |
|---|---|
| `pass` | `rough` or `refined` |
| `scene` | `noise-pattern-on-screen` or `not-stated` |
| `block_px` | The block size of the noise pattern in screen pixels, or `null` |
| `gain`, `exposure_100us`, `sharpness` | The control values of the worst step, or `null` for a control that the camera does not have |
| `lens_id` | The lens id, or `null` |
| `usb_controller` | The driver name of the USB host controller, for example `xhci_hcd` |
| `hub_depth` | The count of the hubs between the camera and the controller |

## 6. `image_orientation`

| Field | Value |
|---|---|
| `rotation_cw_deg` | The clockwise turn that makes the picture upright: 0, 90, 180 or 270 |
| `mirrored` | `true` when the picture is also mirrored |
| `reference` | The way up of the camera in the test: `text_on_board_upright` |
| `method` | `target_on_screen` |
| `corrected_by` | What a program must do: `none` (the picture is upright), `camera` (set the controls of `camera_controls`) or `display` (turn the picture in the program) |
| `camera_controls` | For `camera`: an object with the values of `hflip`, `vflip` and `rotate` that make the picture upright. Else `null`. |
| `verified` | For `camera`: `true` when a second reading with the controls set gave an upright picture. Else `null`. |

## 7. `behaviours`

A list of words for things that a program must know about the camera model. The list is empty when
the test found none.

| Word | Meaning |
|---|---|
| `start-pause` | After the start of a stream the camera gives some frames, then no frame for more than 1 second, then frames with no pause |
| `sharpness-lowers-frame-rate` | A high value of `sharpness` lowers the frame rate |
| `sharpness-makes-frames-smaller` | A high value of `sharpness` makes the frames smaller |
| `backlight-sets-trigger-mode` | The range of `backlight_compensation` is the range of the trigger modes of the seller |

## 8. Versions

This section is the changelog of the camera record. The newest version is first.

### 1.0.0

- Released: no.
- Pre-release 1.0.0-alpha.1: 2026-12-22. The first draft ([ADR-D5KJ](decisions/entries/D5KJ-alpha-drafts-of-the-camera-lens-and-pairing-records.md)).
