# 26W6 — Format 1.13.0-alpha.3: the Apple silicon USB controller, skellycam measures the recording disk, and the exit code is a fact

**Status:** accepted, 2026-12-14 (user; answers Q2, Q5 and Q7 of the task "Add the new
certification checks to FreeMoCap and SkellyCam").

## Decision

1. The `device` of a `usb-controller` item and the failure fact `controller` have the new type
   `usb-controller-id` ([report-format.md 3.7](../../report-format.md#37-summary),
   [5.9](../../report-format.md#59-failure-facts), [`failure-facts.toml`](../../failure-facts.toml)).
   A value is a PCI id `vvvv:dddd`, or the IOKit class name of a USB host controller that is not on
   PCI, with the pattern `^Apple[A-Za-z0-9]{1,40}$`. An example is `AppleT8103USBXHCI` on an
   Apple M1.
2. skellycam writes `host.recording_disk` ([3.3](../../report-format.md#33-host)). freemocap does
   not write it. This changes rule 8 of [ADR-E4S8](E4S8-format-1-13-0-platform-codec-usb-controller-and-host-fields.md).
3. From 1.13.0, the exit code of a check that fails is the fact `exit_code` in `facts`. This
   applies also to a child process that crashed. The exit code is not in `numbers`
   ([2.5](../../report-format.md#25-runtime-rules), [3.6](../../report-format.md#36-example-skellytracker)).
4. These changes go into the pre-release `1.13.0-alpha.3`
   ([8](../../report-format.md#8-versioning-of-the-format)).

## Reason

- The USB controller of an Apple silicon chip is part of the chip. It is not on PCI, so it has no
  PCI id. Its IOKit class name names the chip, for example `T8103` for the M1. So it is a model of
  a controller, like a PCI id, and not one system.
- The user decided on 2026-11-25 that skellycam owns the disk speed and the load of a take. The
  check `system:disk` of skellycam runs the real recorder. freemocap keeps only the free space.
- Rule 9 of [5.8](../../report-format.md#58-what-a-check-writes) moves the failure facts out of
  `numbers`. The text on crashes and the example of skellytracker still put `exit_code` in
  `numbers`. The user said to use the latest format with no copy of a fact in two places.

## Consequences

- skellycam reads the class name from the IORegistry on macOS. On an Intel Mac and behind a
  Thunderbolt dock, the controller is on PCI and has a PCI id.
- The relay accepts both forms of `usb-controller-id`.

## Alternatives rejected

- `unknown` for an Apple silicon controller. The reports of the most common Macs then give no
  evidence of a controller.
- The bus number of the controller from the USB location id. It is a number of one system and not
  a model.
- freemocap measures the disk speed. It does not write recordings, and the user gave the check to
  skellycam.

## Open work

[open-work.md](../open-work.md)
