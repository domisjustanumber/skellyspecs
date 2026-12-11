# YA05 — skellyspecs owns the version of each file format, in SemVer

**Status:** accepted, 2026-12-11 (user; answers Q1 to Q19 of the task "Move file format versions
into skellyspecs as SemVer").

## Decision

1. **Scope.** A file format is in scope when one program writes a file and another program, or a
   later release of the same program, reads it. These are not in scope: development tools,
   experiments, fixtures, external standards (the Blender extension manifest, GenICam XML,
   VRM), configs that a person writes and that have no version field, and network data that is not
   a file.
2. **Owner.** skellyspecs gives the version of each format in scope. A code repository takes the
   version from skellyspecs. It does not set a format version. A change to a format version starts
   with a change in skellyspecs.
3. **SemVer.** A format version is SemVer `MAJOR.MINOR.PATCH`.
   - A new major: a reader of an older major cannot read the file.
   - A new minor: the change adds a field, a value or a rule that a reader of an older minor can
     skip.
   - A new patch: the spec text changes; the files do not.
4. **One string.** A file records its format version as one SemVer string in its version field. The
   field `format_prerelease` is removed. The format versions in a file do not have a second integer
   version inside them.
5. **Pre-release.** A format version that no final program release wrote is a pre-release. Its
   files record `X.Y.Z-alpha.N`, for example `2.0.0-alpha.1`. `N` starts at 1. The spec of each
   format says when `N` increases. When the module gives no rule, `N` increases at the first spec
   change after a program release (a pre-release too) wrote files of `alpha.N`.
6. **Number steps.** skellyspecs increases the version of a format only when the spec of that
   format changes. A program release that does not change the format makes no format version. The
   format version is not the release number of a program. Each repository keeps its own release
   number (ADR-XV3B of the cross-repository versioning task).
7. **Registry.** The root file `formats.toml` lists each format: its ID, spec folder, version field,
   files, writers, readers, current version and version history. For each released version, it
   records the date, the program release that first wrote it and its changelog heading.
8. **Release of a format version.** One commit, tagged `<format>/vX.Y.Z`, adds the changelog
   heading and the `formats.toml` entry. `tools/format_versions.py` shows, checks and increases the
   versions. Its check fails on a version in the spec text that is not in `formats.toml`.
9. **Changelog.** Each spec folder has a `changelog.md` with one heading for each version. Each
   field and each rule of a spec gives the version that added it.
10. **Writer.** A writer writes the newest format version that it implements. The files of one take
    folder can have different format versions.
11. **Reader.** A reader reads each version of a major that it knows, and skips the fields that it
    does not know. It refuses a file of a major that it does not know.
12. **Names of the fields.** The fields keep their names: `format_version` in the recording files,
    `schema_version` in a sidecar and a pipeline file, `schema` in a certify report.
13. **First versions.**
    - The recording files: the open target is `2.0.0`. The files record `2.0.0-alpha.1`. One version
      applies to all the files of the take folder. The inner integer versions are removed: the
      `schema_version` of the Parquet descriptor, the `schema_version` of the processing info, the
      `version` of the export inventory and the `result_version` of the reader result.
    - The model sidecars and the pipeline files: the open target is `2.0.0`. The files record
      `2.0.0-alpha.1`.
    - The certify report: `1.12.0`, as now.
14. **skellyspecs version.** skellyspecs has its own SemVer version, which the bumpver process of the
    organization increases. A code repository pins an exact tag of skellyspecs, with no range.
15. **Declarations.** Each code repository that writes or reads a format declares, in
    `[tool.skellyspecs]` of its `pyproject.toml`, the version that it writes and the majors that it
    reads. Its tests check the declaration against `formats.toml` of the pinned skellyspecs and run
    the conformance tests. No program reads skellyspecs when it runs.
16. **Release set.** The release CI of freemocap reads the declarations of the release set, makes a
    table of what each program writes and reads for the release notes, and fails when a reader in
    the set cannot read the major of a writer in the set.
17. **ADR-6GE2.** This entry replaces skellytracker ADR-6GE2 for the versions of the sidecar spec
    and the pipeline spec. skellytracker records this in its own log.
18. **Certify report.** The spec of the certify report moves from skellycertify to skellyspecs
    (ADR-6V2R).

## Reason

- The user's rule (2026-12-11): "All file format versions must get their versioning from and
  coordinate changes to that version with skellyspecs and use SemVer. If they're not doing it now,
  nothing has been released with those versions, so must be changed to the new format."
- The user (2026-12-11): a spec version changes only when the spec changes. Thus three releases of
  skellycam that write the same files all write one format version.
- The cross-repository versioning task (a local branch of the project fork of the user, its
  ADR-XV3B) decided that each repository keeps its own SemVer, and that skellycam can release
  before freemocap. Thus the release number of one program cannot be the version of a format that
  more than one program writes (the user, answer Q15).
- With `formats.toml` and the declarations, each release says what it writes and reads, and
  skellyspecs keeps no list that can become old (the user, answers Q16 to Q19).

## Consequences

- No program release wrote the old forms, so no reader needs them.
- The code repositories change in their own tasks ([open-work.md](../open-work.md)).

## Alternatives rejected

- **The release number of the first program that writes the format** (the first answer to Q14).
  More than one program writes the recording files, and each program has its own release number.
  Two programs can then give two numbers to one format.
- **The `major.minor` of freemocap** (recording-files ADR-9DV4, superseded). skellycam can release
  before freemocap.
- **A `format_prerelease` integer beside the version.** SemVer has a pre-release part.

## Open work

[open-work.md](../open-work.md)
