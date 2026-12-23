# D5KJ — Alpha drafts of the camera record, the lens record and the pairing record

**Status:** proposed, 2026-12-22. The owner asked for the drafts. The owner did not review them.

## Decision

1. skellyspecs gets the module `calibration-records/` with three formats: `camera-records`,
   `lens-records` and `pairing-records`. Each starts at `1.0.0-alpha.1`.
2. [`common.md`](../../common.md) gives the rules for the three records. They come from the plan of
   skellycalibrations: JSON with `format`, `format_version` and `writer`; a seller's figure and a
   measured figure never in one field; a spread for a value of more than one copy; no sticker
   number, device path, host name, image or free text; CC0 1.0 for the data.
3. The camera record is for one model with one firmware. Its key is the camera identity: the USB
   id, the product text, the device release, the firmware version, the serial text in the form of a
   version, a fingerprint, and a SHA-256 of the USB descriptors. A person gives the model a name.
   A record can name the unit of the calibration by its serial number. No match rule uses it.
5. The camera record has the fields that calbench measures now: the USB link, the control ranges,
   the declared and the measured MJPEG figures of each mode, and the image orientation.
4. The lens record and the pairing record have the fields of the plan. No test gives their values
   yet, so their examples have made-up values.

## Questions for the owner

- **Q1. The module.** One module for the three records, with its own decision log?
- **Q2. Three versions.** One version for each record, or one version for the three?
- **Q3. Plain numbers in the camera record.** The camera record has plain numbers and
  `units_measured`. The other two records have a spread object for each measured value. Must the
  camera record also have spread objects?
- **Q4. Units.** The drafts use bytes and bit/s, as the plan does. The exposure time keeps the unit
  of the camera control (100 µs), not µs. Is that right?
- **Q5. `behaviours`.** A record has no free text. So the notes of a run become a fixed list of
  words, for example `start-pause`. Is a word list the right form, and are the four words right?
- **Q6. The trigger modes.** Some cameras set a trigger mode with `backlight_compensation` and
  `hue`. The draft gives only the ranges and the word `backlight-sets-trigger-mode`. Must the record
  name the meaning of each value? The meanings are a seller's text. No bench test measured them.
- **Q7. `limited_by`.** Must the record say what sets the worst case (scene, encoder or link)? The
  writer has no rule for it yet.
- **Q8. Conditions of one bench.** `usb_controller` and `hub_depth` describe the bench, not the
  camera model. The plan lists them as test conditions. Do they stay in a shared record?
- **Q9. The lens id.** Is `<maker>-<model>` with the pattern of
  [common.md section 5](../../common.md#5-identifiers) the fixed pattern of the plan?
- **Q10. The camera calibration of a recording.** The take folder has
  `<rec>_camera_calibration.toml`. What is its relation to the pairing record?
- **Q11. The readers.** Which programs read the three records? `formats.toml` says "not decided".

- **Q12. Two turns of a picture.** The camera record gives the turn of the camera model, with the
  text on its board upright. A take has `display_rotation`, which also holds the turn of the mount.
  Must the spec say that `display_rotation` is the sum of the two? The take has no field for a
  mirrored picture.
- **Q13. The flip controls and the intrinsics.** A camera with `hflip` or `vflip` set gives other
  stored frames, so the principal point moves. Must the pairing record say the flip state of its
  measurement?
- **Q14. The distortion model.** The calibration TOML of a take allows only `k1`, `k2`, `p1` and
  `p2`. The pairing record also allows `k3` and `kannala_brandt`. Which one changes?
- **Q15. The fingerprint on another system.** The fingerprint uses the controls that the Linux driver
  lists. What does a writer on Windows or macOS write?

## Reason

- The plan gives skellyspecs each format, and its phase 2 is these drafts.
- The camera record now has measured data of three camera models behind it. The fields of the image
  orientation, the control ranges of the trigger modes and the per-mode conditions came from that
  work.

## Consequences

- calbench writes a draft record that does not agree with the camera record. It changes after the
  review ([open work](../open-work.md)).
- A format can change in each part until its first release.

## Alternatives rejected

- **`planned = true` in `formats.toml` with no spec.** The plan asks for drafts that the owner can
  review.
- **One file for the three records.** The three have different keys and different sources.

## Open work

[`open-work.md`](../open-work.md)

## Evidence

- The example of the camera record holds values of one run of calbench 0.1.0a1 on one camera
  (USB id 1bcf:2d50, mono), in one mode, on 2026-12-22. `nominal` holds the seller's figures of the
  sensor. The run started with the sharpness control at its maximum, which makes the frames of this
  camera smaller: the values are an example, not a result.
