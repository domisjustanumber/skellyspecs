# Changelog of the recording files

This file gives each version of the take-folder format and its changes
([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md),
[ADR-P3HY](decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)). The entry
`recording-files` of [`formats.toml`](../formats.toml) gives the current version and the program
release that first wrote each released version.

## Rules

- Each heading below is one version of the format. The newest version is first.
- The first line under a heading is `- Released: no.` or `- Released: yes.`. Only the newest heading
  can have `- Released: no.`. A released version does not change.
- `- Pre-release X.Y.Z-alpha.N: <date>.` records each pre-release tag that the writers wrote, with
  the date when the spec gave it (SFF-710).
- The other lines give the changes of the version: each added, changed or removed field and rule,
  with its requirement ID. A field or a rule that no line names has the version of its first
  heading.
- A new version starts with `uv run python tools/format_versions.py bump recording-files major`,
  `minor` or `patch`. The commit that releases a version sets `- Released: yes.` and runs
  `bump recording-files release` ([README](../README.md#file-format-versions-normative)).

## Versions

### 2.0.0

- Released: no.
- Pre-release 2.0.0-alpha.2: 2026-12-28. It adds these changes to 2.0.0-alpha.1:
  - H.264 camera files, all-intra or with a key frame each 15 frames (SFF-909 to SFF-916,
    [ADR-J3Y3](decisions/entries/J3Y3-h264-camera-files-one-rule-for-two-forms.md)).
  - The measured rate of each camera in the head of its file (SFF-918, SFF-919,
    [ADR-3YWS](decisions/entries/3YWS-the-measured-rate-is-in-the-head-of-a-camera-file.md)).
  - The normal end of a repaired camera file (SFF-917,
    [ADR-GAZ1](decisions/entries/GAZ1-a-repaired-camera-file-gets-its-index.md)). This rule is provisional.
  - The first table value of an annotated JPEG can be 8 (SFF-850,
    [ADR-MZ9S](decisions/entries/MZ9S-the-first-table-value-of-an-annotated-jpeg-can-be-8.md)).
- Pre-release 2.0.0-alpha.1: 2026-12-11.
- The first version of this format. It replaces the folders of freemocap v1.x, which a reader
  recognises as legacy (SFF-875, [legacy-annex.md](legacy-annex.md)). Each field and each rule of
  [SPEC.md](SPEC.md) has version 2.0.0 (SFF-714).
- The drafts before 2026-12-11 wrote `format_version` `2.0` and `format_prerelease` `1`. No program
  release wrote them, so no reader reads them
  ([ADR-P3HY](decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)).
