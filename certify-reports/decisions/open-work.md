# Open work of the certify report format

This file holds the open work of the [decision log](README.md) of the certify report format.
Read the items that apply to your task. Delete an item when its work is done. The PR that
closes an item records the result. The open work of the relay stays in skellycertify.

Each package and the relay have one target: the format `1.13.0-alpha.4`, with the schema id
`skellycertify.report/1.13.0-alpha.4`. The [changelog](../report-format.md#changes-of-the-format) gives
the changes of each version. On 2026-12-23, each package writes `1.13.0-alpha.3`. When the format
steps, change the target here. Do not add an item for each version.

- **skellytracker: write the target format.**
  - Take the NVIDIA pattern of [3.3](../report-format.md#33-host), the path patterns of
    [section 6](../report-format.md#6-privacy-rules) and the version `rolling` of openSUSE Tumbleweed
    ([3.10](../report-format.md#310-the-os-key))
    ([ADR-TGN3](entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md)).
  - The `codec` items that decode: the format says that skellytracker writes them beside `gpu-jpeg`
    ([3.7](../report-format.md#37-summary),
    [ADR-E4S8](entries/E4S8-format-1-13-0-platform-codec-usb-controller-and-host-fields.md)), and
    skellytracker ADR-A0Z2 says that it does not. The owner decides.
- **skellycam: write the target format.**
  - Give a camera model with no check that ran the result `skipped` with `cancelled`, `interrupted` or
    `over-budget`, not `partial` ([3.7](../report-format.md#37-summary)). Print the three new displays
    ([4.2](../report-format.md#42-layout)). Take the privacy rules 1 to 5 and 21 and the clean step of
    the note ([section 6](../report-format.md#6-privacy-rules)) and the version `rolling` of openSUSE
    Tumbleweed. The start check of the app must not count such a camera as passed
    ([ADR-TGN3](entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md)).
  - Check each check against [2.7](../report-format.md#27-the-two-levels),
    [5.6](../report-format.md#56-when-a-check-can-exist-and-its-level) and
    [5.8](../report-format.md#58-what-a-check-writes)
    ([ADR-M8J1](entries/M8J1-quick-and-full-levels-defined.md),
    [ADR-TWK1](entries/TWK1-when-a-check-can-exist-and-the-aims-of-the-levels.md),
    [ADR-ZW66](entries/ZW66-what-a-check-writes-and-the-aims-of-both-levels.md)).
  - Shorten the text `fix.none` of the code `previous-process-alive` to two sentences
    ([failure-text.md 3](../failure-text.md#3-an-entry)).
- **freemocap: write the target format.**
  - Take the version `rolling` of openSUSE Tumbleweed ([3.10](../report-format.md#310-the-os-key)). The
    app writes the report file with the code of skellycam, so the other changes of the file come from
    there ([ADR-TGN3](entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md)).
  - Check each check against [2.7](../report-format.md#27-the-two-levels),
    [5.6](../report-format.md#56-when-a-check-can-exist-and-its-level) and
    [5.8](../report-format.md#58-what-a-check-writes), as for skellycam.
  - Show each item of `setups` of each plan as its own yes/no question before the run, and give the `id`
    of each accepted setup to `certify()` ([2.6](../report-format.md#26-the-plan-function), "Setups")
    ([ADR-974S](entries/974S-format-1-8-0-second-opt-in-for-a-setup.md)).
  - Shorten the text `affects.all` of the code `bad-hash` to one sentence
    ([failure-text.md 3](../failure-text.md#3-an-entry)).
- **The relay: check the target format.**
  - Check the form of `os.key`, `driver_stack` with its pattern of `driver_version`, `recording_disk`,
    the groups `codec`, `usb-controller` and `platform` with their fields, `source` and `facts`
    ([ADR-E4S8](entries/E4S8-format-1-13-0-platform-codec-usb-controller-and-host-fields.md),
    [ADR-P5TB](entries/P5TB-format-1-13-0-failure-facts.md)). The `device` of a `usb-controller` item
    and the fact `controller` have the type `usb-controller-id`
    ([ADR-26W6](entries/26W6-format-1-13-0-apple-silicon-usb-controller-recording-disk-and-crash-exit-code.md)).
    Refuse a fact that is not in the word list, and `facts` on a check that did not fail and has no
    reason ([ADR-9BCA](entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md)).
  - Accept and print the three new `skipped` reasons of a `camera` item. Take the privacy rules 1 to 5
    and 21. Refuse a `created_utc` that does not exist
    ([ADR-TGN3](entries/TGN3-format-1-13-0-alpha-4-camera-not-reached-privacy-forms-and-nvidia-versions.md)).
  - Key the evidence of the new items as
    [7.5](../report-format.md#75-evidence-of-a-platform-a-codec-and-a-usb-controller) says, and write
    each failure description from the templates of the package version of the report.
- **This repository: correct the table of [section 9](../report-format.md#9-packages).** It gives old
  facts, for example that skellycam writes schema 1.11.0.
- **The passive record: wait for the owner (ADR-M8E0).** The design waits for the answers of the owner to round 2 (Q15 to Q24). Nothing of it is in [`report-format.md`](../report-format.md) yet. Read [ADR-M8E0](entries/M8E0-passive-record-design.md).

## Requests from packages

A package asks for a change as [5.5](../report-format.md#55-how-a-package-adds-a-check), "How to
ask", says. Each request is one short item. Delete it when its work is done.
