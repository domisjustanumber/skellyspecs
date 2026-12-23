# skellyspecs

This repository holds the specs of the freemocap programs
([ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md)). Each spec is in its
own folder, with its own rules and decision log:

| Folder | Spec |
|---|---|
| [`recording-files/`](recording-files/README.md) | The take folder of skellycam, skellysync and freemocap recordings |
| [`tracker-pipelines/`](tracker-pipelines/README.md) | The pipeline spec of skellytracker |
| [`model-sidecars/`](model-sidecars/README.md) | The model sidecar spec of skellytracker |
| [`exporter-guide/`](exporter-guide/README.md) | The guide for model exporters (phases 1 and 2) |
| [`certify-reports/`](certify-reports/README.md) | The certify report format of the freemocap packages |

This repository holds no reader and no writer of a format that a program implements. The programs
pin a commit of this repository and run its tests against their own code. The
[implementer guide](implementer-guide.md) gives the process.

## File format versions (normative)

skellyspecs gives the version of each file format of its specs. A code repository takes the version
from skellyspecs. It does not set a format version
([ADR-YA05](decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

- **Scope.** A file format is in scope when one program writes a file and another program, or a
  later release of the same program, reads it. These are not in scope: development tools,
  experiments, fixtures, external standards, configs that a person writes and that have no version
  field, and network data that is not a file.
- **SemVer.** A format version is SemVer `MAJOR.MINOR.PATCH`. A new major: a reader of an older major
  cannot read the file. A new minor: an added field, value or rule that a reader of an older minor
  can skip. A new patch: the spec text changes and the files do not.
- **One string.** A file records its format version as one SemVer string in its version field.
- **Pre-release.** A format version that no final program release wrote is a pre-release. Its files
  record `X.Y.Z-alpha.N`. `N` starts at 1. The spec of each format says when `N` increases. When the
  spec gives no rule, `N` increases at the first spec change after a program release (a pre-release
  too) wrote files of `alpha.N`.
- **Steps.** A format version increases only when the spec of the format changes. A program release
  with no format change makes no format version. A format version is not the release number of a
  program.
- **Writer.** A writer writes the newest format version that it implements.
- **Reader.** A reader declares the majors that it reads. It reads each version of these majors and
  skips the fields that it does not know. It refuses a file of each other major.
- **Old majors.** A program can stop to read an old major. It drops the oldest major first, and only
  in a new major version of the program ([ADR-5EC2](decisions/entries/5EC2-recording-format-major-follows-the-app-major.md)).
- **Major of the recording files.** The programs of `major_follows` in `formats.toml`, skellycam and
  freemocap, share the major of the format ([ADR-5EC2](decisions/entries/5EC2-recording-format-major-follows-the-app-major.md)):
  - A change that an older reader cannot read waits for a new major version of each of these programs.
  - The format takes the number of that major. When the programs have different majors, the number is
    the next one above the highest, and each program takes it. A format major can skip numbers.
  - So a file of format major N opens in version N or later of each program, until the program drops N.
  - A new major of a program with no such change does not change the format version.
  - A minor and a patch of the format do not follow a program.
  - A change is a break only for the files that a final program release has written. A file that only
    pre-releases wrote can still change.
  - A program that refuses a file of a higher major N tells the user to install version N or later.
- **Registry.** [`formats.toml`](formats.toml) lists each format, its version field, its current
  version and its released versions. For each released version, it records the date and the program
  release that first wrote it. `uv run python tools/format_versions.py show` prints the table.
- **Release of a format version.** Run `uv run python tools/format_versions.py bump <format>
  release --first-written-by "<program> <version>"`. In the same commit, add the changelog heading
  of the version. Tag the commit `<format>/vX.Y.Z`. To start the next version, run `bump <format>
  major`, `minor` or `patch`. A major of the recording files needs `--to N`. `uv run pytest tools/tests` runs `format_versions.py check`. It fails
  when a changelog has no heading for a version, or when a scanned file gives a version that is not
  in `formats.toml`.
- **Rule files.** `rules` of `formats.toml` names the files that hold the rules of a format. When their
  text changes, `format_versions.py check` fails until one of these is done:
  - The format changed: step the version with `bump`, then run `uv run python tools/format_versions.py accept-rules <format>`.
  - The format did not change, or the rule **Pre-release** asks for no new version: run `accept-rules
    <format> --note "<why no new version>"`. The note goes into `formats.toml`, and a reviewer reads it.
- **Changelog.** Each spec has a changelog with one heading for each version. `changelog` of
  `formats.toml` names it. Each field and each rule of a spec gives the version that added it.
- **No version of skellyspecs.** skellyspecs has no version of its own, and it makes no release of
  itself. A tag `<format>/vX.Y.Z` marks the release of one format version
  ([ADR-35EN](decisions/entries/35EN-skellyspecs-has-no-version-of-its-own.md)).
- **Code repositories.** A code repository pins a full commit SHA of skellyspecs, not a tag. A format
  can have its own pin. The repository declares, in `[tool.skellyspecs]` of its `pyproject.toml`, the
  version that it writes and the majors that it reads, for each format. Its tests check the
  declaration against `formats.toml` of the pinned commits ([implementer guide](implementer-guide.md)).
  The pin tells what the repository is tested against. The format version tells which files work
  together. The release CI of freemocap makes the table of what each program of the release
  set writes and reads, and fails when a reader in the set cannot read the major of a writer in the
  set.

## Licenses

Each file of this repository, also the spec text, has the license Apache-2.0 ([LICENSE](LICENSE),
[ADR-YYP7](decisions/entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 6).

## Contribute

To change a spec, follow [CONTRIBUTING.md](CONTRIBUTING.md). To add a model, follow
[Submit your work](model-sidecars/model-addition-workflow/submit-your-work.md).

## Development

Read [AGENTS.md](AGENTS.md). Run `uv sync`, then `uv run pre-commit install`, then `uv run pytest`.
