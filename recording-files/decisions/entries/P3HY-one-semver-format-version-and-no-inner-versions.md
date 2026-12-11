# P3HY — One SemVer `format_version` for the take folder, `alpha.N` from the draft counter, no inner versions

**Status:** accepted, 2026-12-11 (user; answers Q2, Q4 and Q15 of the task "Move file format
versions into skellyspecs as SemVer").

## Decision

This entry applies
[ADR-YA05](../../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md) to the
recording files.

1. **Owner.** skellyspecs gives the format version of the take folder, in SemVer. The entry
   `recording-files` of `formats.toml` holds it. It is not the `major.minor` of a freemocap
   release. A freemocap, skellycam or skellysync release that does not change the format does not
   change the format version.
2. **One version.** One format version applies to all the files of the take folder. A writer can
   write an older version that it implements, so the files of one take can have different versions.
3. **One field.** Each file of SFF-707 records `format_version` as the text of a SemVer version,
   for example `2.0.0-alpha.1`. The field `format_prerelease` is removed. `major`, `minor`, `patch`
   and the `N` of `alpha.N` are integers from 0 to 65,535.
4. **Pre-release.** The pre-release tag is `alpha.N`. `N` is the old `format_prerelease`: 1 until
   the draft goes to external review, then 1 more for each revised draft that goes to the reviewers
   ([ADR-2MQE](2MQE-tests-prerelease-serial-and-exports.md) item 8). The current draft writes
   `2.0.0-alpha.1`. A released writer of 2.0.0 writes `2.0.0`.
5. **Warning.** The warning `prerelease` (SFF-891) goes to a file whose `format_version` has a
   pre-release tag. A reader MAY refuse such a file (SFF-711).
6. **No inner versions.** These fields are removed: `schema_version` of the Parquet descriptor,
   `schema_version` of `processed` in the processing info JSON, `version` of the export inventory
   and `result_version` of the reader result. A reader recognises the Parquet of this format by the
   member `format_version` of its descriptor (SFF-875).
7. **Changelog.** [changelog.md](../../changelog.md) gives each version of the format and its
   changes.
8. **Gate.** The text changes went to gate 1, and the user approved them (2026-12-11). At gate 2,
   `tools/goldgen/` writes `2.0.0-alpha.1`, no `format_prerelease` and no inner version. The G10
   cases keep their names: `higher_minor` and `higher_minor_journal` hold `2.1.0-alpha.1`, the two
   `unknown_major` cases hold `3.0.0-alpha.1` and `prerelease_0` holds `2.0.0`.
   `tools/make_golden.py` makes each golden folder again, with new `SHA256SUMS`. The media files
   do not change. This entry is the decision entry of that change. The conformance tests, their
   interface notes and the choices files of the golden folders change with it. The user approved
   gate 2 (2026-12-11).

## Reason

- The user's rule of
  [ADR-YA05](../../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md): each
  file format gets its version from skellyspecs, in SemVer.
- skellycam can release before freemocap (the user, answer Q15). So the `major.minor` of freemocap
  cannot give the version of a file that skellycam writes.
- An inner integer version beside `format_version` is a second version for one file. No program
  release wrote these files, so no reader needs the inner versions.

## Alternatives rejected

- **One version for each kind of file of the folder.** A reader opens the whole folder, and the
  links between the files belong to the folder. One version is simpler for the readers (the user,
  answer Q4).
