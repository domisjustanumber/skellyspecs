# ABF7 — Format 1.13.0: the camera model is the USB id and the product text

**Status:** accepted, 2026-12-14 (user: "yes, accept ABF7", in the session of this repository). Proposed
2026-12-14 (agent, from the request of the user of 2026-12-14).

## Decision

1. The camera model is the USB id `vvvv:pppp` and the product text of the camera together. The
   product text is the USB product string in the firmware of the camera after the filter of rule 16
   source 3 ([report-format.md 6](../../report-format.md#6-privacy-rules)).
2. A `camera` item of [3.7](../../report-format.md#37-summary) gets the optional field `product`:
   that text, or `null`. It is `null` for a camera with no USB id, for a personal device (rule 16
   source 2), and when the package cannot read the text or a rule of section 6 refuses it. A value
   that is not `null` has at most 60 characters and needs a `device` that is not `null`.
3. There is one `camera` item for each camera model. Two cameras with one USB id and different
   product texts give two items.
4. The list of known cameras of rule 16 source 1 can key an entry by the USB id and the product
   text. Such an entry applies only to a camera with that text.
5. The key of camera evidence ([7.4](../../report-format.md#74-camera-evidence)) is the USB id, the
   product text, the capture backend and the OS.
6. A report of 1.12.0 or earlier has no `product`. Its camera model is the USB id alone.
7. The calibration submissions of skellycalibrations identify a camera with the same two values,
   from the same reader and filter of skellycam. So a certify result and a camera profile of one
   camera model have one key.
8. This is a minor change, 1.13.0. It adds an optional field. The relay checks the form of
   `product`.

## Reason

- Many cameras of different makes share one generic USB id. The public USB id list names
  `0c45:6340` only `Camera`, and its Sunplus ids cover the built-in cameras of several laptop
  makers. A key of the USB id alone mixes the results of different cameras in one item and one
  evidence row.
- The design of the calibration submissions keys its camera catalog by the USB id and the filtered
  product text, for the same reason. The user asked that certify and the calibrations identify a
  camera the same way (2026-12-14).
- The product text is the same for each unit of a model, so it is not a unit id
  ([ADR-6GAN](6GAN-no-unit-id-of-a-camera.md)). The display name of the OS is not used, because a
  person or the OS can change it.

## Consequences

- A camera whose firmware text cannot be read, or whose text the filter refuses, has the model of
  its USB id alone. Two such cameras with one USB id stay one model.
- The text must be the same on each OS. skellycam reads it on Windows, Linux and macOS from the
  firmware string. Only the Windows reader is verified on real cameras.
- skellycam changes the label of a camera model and its local record, so a model that it checked
  before shows as not checked one time.

## Alternatives rejected

- The USB id alone, as before. It mixes different cameras that share a generic id.
- The display name of the OS. A person or the OS can change or translate it, and rule 16 forbids it.
- The `bcdDevice` release number of the USB device. It tells two firmware releases of one model
  apart, not two makes that share an id.

## Open work

[open-work.md](../open-work.md)
