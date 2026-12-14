# E4S8 — Format 1.13.0: the platform, codec and USB controller items, the OS key, the GPU driver stack and the recording disk

**Status:** absorbed into [`report-format.md` 3.3](../../report-format.md#33-host), [3.7](../../report-format.md#37-summary), [3.10](../../report-format.md#310-the-os-key), [4.2](../../report-format.md#42-layout), [6](../../report-format.md#6-privacy-rules), [7.5](../../report-format.md#75-evidence-of-a-platform-a-codec-and-a-usb-controller), [8](../../report-format.md#8-versioning-of-the-format), 2026-12-14 (#2). Accepted 2026-12-14 (user; answers Q1, Q5 to Q10 of the task "Add the certification
report format changes to skellyspecs").

## Decision

1. The changes go into 1.13.0 with the change of [ADR-ABF7](ABF7-format-1-13-0-camera-model-by-usb-id-and-product-text.md),
   as the pre-release `1.13.0-alpha.2`. Each change adds an optional field or group, so each is a
   minor change.
2. `host.os.key` is one key of the OS and the CPU architecture, `<id>-<version>-<arch>`. Each
   writer makes it with the rule of [report-format.md 3.10](../../report-format.md#310-the-os-key).
   The feature release stays out of the key. `host.os.distro` is the `ID` of `/etc/os-release` on
   Linux.
3. An item of `host.gpus` gets `driver_stack`: `nvidia`, `wddm`, `rocm`, `mesa`, `intel-compute` or
   `apple`. Each stack has a fixed pattern of `driver_version`. On Linux an AMD GPU has the ROCm
   version when ROCm is installed ([3.3](../../report-format.md#33-host)).
4. A new group `platform`: at most one item in a run, from freemocap, with no device. Its evidence
   key is the OS key.
5. A new group `codec`: `codec` (`jpeg` now), `direction` (`encode` or `decode`), `implementation`
   (a fixed word of the package) and `device` (the GPU, or `null` for the CPU). skellytracker
   gives the decode items and skellycam the encode items. `gpu-jpeg` stays until 2.0.0. Then
   `codec` replaces it.
6. A `camera` item gets `source`: `usb` (the default), `continuity-camera`, `phone-link`,
   `phone-app`, `obs-virtual`, `v4l2loopback` or `gige-vision`. A camera of another source than
   `usb` has no USB id and no product text, and its name is the fixed class text of its source.
7. A new group `usb-controller`: its `device` is the PCI id of the controller, and `capacity` lists
   each camera load that skellycam tried and the frame rate that it held. The result is `pass` when
   each planned load held. Its evidence key is the PCI id and the OS key. A camera check that
   fails names its controller in the failure fact `controller`.
8. `host.recording_disk` has `kind` (`nvme`, `ssd`, `hdd`, `usb`, `network` or `unknown`) and
   `write_mib_s`, rounded to a multiple of 10. It has no model, no serial number, no path and no
   free space. freemocap measures it.

## Reason

- The certification design (rev 5) needs results that do not depend on a GPU or a camera: the
  install and the start of the app, the image codecs and the bandwidth of a USB controller. The
  groups of 1.12.0 cannot hold them.
- A failure of one OS release must group with other reports of that release, and two packages on
  one system must give the same key. `os.label` is text for a person and differs between writers.
- A driver version is only comparable inside one stack. A WDDM version and an NVIDIA version of one
  GPU look different, and ROCm and Mesa versions of one AMD GPU have no order.
- Virtual cameras and phones used as cameras have no stable USB id, and their product text can
  hold the name of a person.

## Consequences

- skellytracker, skellycam and freemocap write the new fields. The relay checks their form.
- `gpu-jpeg` and `codec` give the same decode result until 2.0.0.
- The write speed of a disk changes from run to run, so it is a fact for a person and not a key.

## Alternatives rejected

- The feature release in the OS key, for example `windows-11-24h2`. It splits the evidence of one
  OS into many keys with no difference of result in most cases.
- The WDDM version for an NVIDIA GPU on Windows. It holds the NVIDIA version only in its last five
  digits, and it differs from the version on Linux.
- A new group for each codec. One `codec` group with fields keeps the summary short.
- The model name of the recording disk. It identifies one system more than a class of system.

## Open work

[open-work.md](../open-work.md)
