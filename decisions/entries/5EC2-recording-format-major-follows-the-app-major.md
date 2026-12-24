# 5EC2 — The major of the recording format follows the major of skellycam and freemocap

**Status:** accepted, 2026-12-23 (user, in the task on the conformance process).

## Decision

1. **The promise.** A recording of format major N opens in version N or later of skellycam and of
   freemocap, until the program drops the major N.
2. **Breaks.** A change of the recording files that an older reader cannot read waits for a new major
   version of the two programs, and takes its number. When their majors differ, the number is the
   next one above the highest, and both programs take it. A format major can skip numbers.
3. **No break.** A new major of a program with no such change does not change the format. A minor and
   a patch of the format do not follow a program.
4. **Dropped majors.** A program can stop to read old majors, for example freemocap 5 can read the
   majors 3 to 5. It drops the oldest first, and only in its own new major version.
5. **Before the first final release.** A change is a break only for files that a final program release
   has written. When skellycam 2.0.0 comes first, the files that only freemocap writes can still change.
6. **Scope.** Only `recording-files` has `major_follows` in `formats.toml`. The sidecars, the pipelines
   and the certify formats keep independent majors.
7. **Owner.** skellyspecs still gives each format version
   ([ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md)). This entry adds to items 3, 6 and
   11 of YA05, and it replaces the promise that a reader reads each released version.
8. **Checks.** `tools/format_declarations.py` holds the check of the declarations. Each repository
   runs it at its pin ([ADR-GWF3](GWF3-one-conformance-process-for-each-implementer.md)).
   `format_versions.py bump` needs `--to N` for a major of a format with `major_follows`.

## Reason

- The user wants a person to know from the number which program opens a recording.
- The user, in words: "We are absolutely going to drop support for older file formats at some point."
- The rule of [ADR-9DV4](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/recording-files/decisions/entries/9DV4-format-version-from-freemocap.md),
  the `major.minor` of freemocap, failed because skellycam can release first and more than one program
  writes the files. Here only a break waits for the programs, and the number is agreed before a release.
- Sidecars and pipelines change with the models. A person does not select a program version to open one.

## Consequences

- Breaking changes collect until the two programs are ready for a new major.
- A file does not tell which program version was the last to read it. A program that drops a major must
  name the last version that reads it.

## Open work

See [open-work.md](../open-work.md).

_Edited 2026-12-23 (this branch): link repair._
