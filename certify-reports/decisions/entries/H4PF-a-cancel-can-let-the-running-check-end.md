# H4PF — A cancel can let the running check end

**Status:** absorbed into [`report-format.md` 2.4](../../report-format.md#24-cancel),
[2.5](../../report-format.md#25-runtime-rules),
[8](../../report-format.md#8-versioning-of-the-format), 2026-12-16 (direct commit to `main`).
Accepted 2026-12-16 (user: "everything can go into a new 1.13.0-alpha3", in the session of this
repository). Proposed 2026-12-16 (agent, from the request of the skellycam session, which the user
approved).

## Decision

1. When `cancel.is_set()` is true, the package must stop the run. It can let the running check
   end, so that the check puts back its devices itself. The package must document the longest time
   of this wait ([2.4](../../report-format.md#24-cancel)).
2. After that time, the package must kill the child process of the running check with its process
   tree. Before the kill, it can give a child process that holds a device a grace time to put back
   the device. The package must document this fixed time.
3. After a time-out, the same grace time can come before the kill
   ([2.5](../../report-format.md#25-runtime-rules), "Time limits").
4. The package must not start a new check after a cancel. This rule does not change.
5. A check that ended keeps its result. Each check that did not end and each check that did not
   start get the result `not-run` with the reason `cancelled`.
6. A cancelled report stays not valid as evidence. No field and no reason code changes.
7. A package that kills the child process at once obeys the new text. So no package must change.
8. This rule goes into the pre-release `1.13.0-alpha.3`, with
   [ADR-26W6](26W6-format-1-13-0-apple-silicon-usb-controller-recording-disk-and-crash-exit-code.md)
   and [ADR-9BCA](9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md). It
   makes no new version step. The schema id of a module report gives the rules of that module report
   ([section 8](../../report-format.md#8-versioning-of-the-format)). So a package that waits after a
   cancel writes `1.13.0-alpha.3` or later.

## Reason

- A kill in the middle of a camera check left cameras with changed settings. The settings of a
  camera stay in the camera or in the driver after the process ends. skellycam (skellycam ADR-BE76)
  now lets the running check end at a cancel. The session then closes its cameras and puts back the
  settings. The old text forbade this.
- A documented longest wait and a fixed grace time keep a cancel finite. The app can tell the person
  how long a cancel can take.

## Consequences

- A cancel can take longer. skellycam documents at most 52.5 s, plus 14.5 s for each camera, in its
  `specs/certify.md` 9.3.
- A check that ends during the wait gives a real result in a cancelled report. The report is still
  not evidence.

## Alternatives rejected

- Kill at once, as before. It leaves devices with changed settings.
- A wait with no limit. A check that does not end would stop the cancel for ever.
