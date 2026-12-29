# The skellyspecs recording format

The skellyspecs recording format defines the take folder of skellycam, skellysync and freemocap recordings: JPEG,
all-intra H.264 or 15-frame H.264 video in MKV, and Opus audio in fragmented MP4, each with a CSV timing sidecar, and every folder file
that the programs add, such as the manifest, the info JSONs, the calibration TOML and the tracking
Parquet ([ADR-2C9V](../decisions/entries/2C9V-whole-take-folder-scope-and-package.md)). The
[specification](SPEC.md) gives the names, the layouts, the meaning of each field, the clocks, the
writing and recovery rules, and how a reader opens a folder, so that other programs can make a
compatible folder or read the output of freemocap from the spec alone.

**Status: draft.** No format version is released yet. The spec and its conformance tests are written
first and reviewed ([AGENTS.md section 3](AGENTS.md#3-project-rules)). This repository holds no
reader and no writer: each program implements the format ([Implementations](#implementations),
[ADR-YBT1](../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md)).

The sections marked "normative" are rules. A change to them needs a decision entry
([decisions/](../decisions/README.md)).

## Scope (normative)

The format describes one take folder: the files of one synchronised capture and every file that the
programs add to it later ([ADR-2C9V](../decisions/entries/2C9V-whole-take-folder-scope-and-package.md),
[ADR-5XNA](decisions/entries/5XNA-folder-layout-names-and-manifest.md)). It covers these files:

- each camera file: an MKV file with one video track and index timestamps, with its CSV timing
  sidecar. The track is JPEG, all-intra H.264 or H.264 with a key frame at least every 15 frames
  ([ADR-6RSB](decisions/entries/6RSB-camera-files-mjpeg-mkv-and-csv-timing.md),
  [ADR-J3Y3](decisions/entries/J3Y3-h264-camera-files-one-rule-for-two-forms.md));
- the audio file: Opus in fragmented MP4, with its CSV timing sidecar
  ([ADR-92TM](decisions/entries/92TM-opus-audio-in-fragmented-mp4.md));
- the recording manifest, the capture info JSON, the processing info JSON and the calibration TOML
  ([ADR-N6HS](decisions/entries/N6HS-info-jsons-and-calibration.md));
- the tracking Parquet and the realtime journal
  ([ADR-P76Y](decisions/entries/P76Y-tracking-parquet.md),
  [ADR-Q9X2](decisions/entries/Q9X2-realtime-tracking-journal.md));
- the Blender outputs, the annotated videos, the exports and the logs, by name, container and content
  mapping ([ADR-QS7B](decisions/entries/QS7B-blender-outputs-and-exports.md)).

It also covers the folder as a whole: the fixed names, the links between the files, the clock that
the files share, the writing rules, how a reader opens a folder (also when it is crashed or
incomplete), and how a reader recognises a legacy folder of freemocap v1.x
([ADR-CZQ9](decisions/entries/CZQ9-read-old-write-new-and-legacy-recognition.md)). It also gives the
rules to read the camera files and the time files of a v1 folder: the frame table, the time map and
the folders that a reader refuses (SPEC.md SFF-899 to SFF-906, gate 1 approved on 2026-11-25,
draft form until gate 2,
[ADR-3XYN](decisions/entries/3XYN-v1-camera-file-rules-move-to-recording-files.md),
[ADR-X7QP](decisions/entries/X7QP-gate-1-approval-of-the-v1-camera-file-rules.md),
[ADR-9SJA](../decisions/entries/9SJA-answer-q918-gate-1-wording-skellysync-reads-old-formats-lf-rule-place.md)). The code that
reads legacy folders stays in skellycam, skellysync and freemocap ([ADR-SY2H](decisions/entries/SY2H-answers-q858-to-q861-converter-cases-and-legacy-readers.md)).

## Compatibility promise (normative)

- A file of format major N opens in version N or later of skellycam and of freemocap, until that
  program drops the major N ([File format versions](../README.md#file-format-versions-normative),
  [ADR-5EC2](../decisions/entries/5EC2-recording-format-major-follows-the-app-major.md)).
- A conforming reader must read every released format version of each major that it declares.
- A released format version is one with no pre-release tag in its `format_version`, for example
  `2.0.0` ([Versioning](#versioning-normative)).
- A file whose `format_version` has a pre-release tag, for example `2.0.0-alpha.2`, has no
  compatibility promise. A later reader can refuse it.
- A writer writes the newest format version that it implements ([ADR-P3HY](decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)).
- A rule of the programs, not of the format (as in
  [legacy-annex.md section 8](legacy-annex.md#8-old-recordings-in-skellycam-and-freemocap)):
  new skellycam, skellysync and freemocap write only this format. They write no legacy timestamp
  CSV, no FLAC, WAV or MCAP audio and no burned-in overlay
  ([ADR-CZQ9](decisions/entries/CZQ9-read-old-write-new-and-legacy-recognition.md) item 2,
  [ADR-92TM](decisions/entries/92TM-opus-audio-in-fragmented-mp4.md) item 1).

## Versioning (normative)

- **Format version.** skellyspecs gives the format version of the take folder, in SemVer. The
  entry `recording-files` of [`formats.toml`](../formats.toml) holds the current version.
  [changelog.md](changelog.md) gives the changes of each version ([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md),
  [ADR-P3HY](decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)).
  - A change that an older reader cannot read needs a new major version, and a new major version of
    skellycam and of freemocap with the same number.
  - An added field needs a new minor version, or a new major version.
  - A change of the text with no change of the files needs a new patch version.
  - A release of skellycam, skellysync or freemocap that does not change the format does not change
    the format version. Each program keeps its own release number.
- **Version field.** Each file that the spec names in SFF-707 records the format version under which
  it was written: `format_version`, the text of a SemVer version. `major`, `minor`, `patch` and the
  `N` of the pre-release tag `alpha.N` are integers from 0 to 65,535. The spec gives the place of the
  field in each of these files. A camera file and an audio file are standard media files with no
  added field: the timing sidecar holds the field for its media file
  ([ADR-E45D](decisions/entries/E45D-spec-draft-v2-corrections-after-review.md)).
  - A released format version has no pre-release tag. Before a final program release writes a
    version, the files hold the pre-release `X.Y.Z-alpha.N`. The spec gives `N` (SFF-710). Each
    published draft that changes a rule of the files adds 1
    ([ADR-3T7M](decisions/entries/3T7M-a-published-change-of-the-draft-gets-a-new-number.md)). A reader treats each pre-release in the same way. The readers of skellycam,
    skellysync, freemocap and the Blender addon give the warning `prerelease`
    ([ADR-2MQE](decisions/entries/2MQE-tests-prerelease-serial-and-exports.md) item 8,
    [ADR-YBT1](../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md), [ADR-P3HY](decisions/entries/P3HY-one-semver-format-version-and-no-inner-versions.md)).
  - A reader must refuse a file with a `major` that it does not know or no longer reads.
  - A reader must read a file with a higher `minor` or `patch` of a `major` that it knows, and skip
    the fields that it does not know.
- **Container versions.** The version of a container (Matroska, MP4, Parquet) is not the format
  version.
- **Writer string.** Each of these files also holds a writer string, for example `skellycam 2.1.0`. It is for
  diagnostics only. A reader must not change its behaviour because of it. skellysync writes the
  format version that this spec gives, not its own version.
- **No package version.** There is no package of this format, so no package version follows the
  format version ([ADR-YBT1](../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md) item 1).

## Conformance (normative)

- A conforming writer writes files that obey each writer requirement of [SPEC.md](SPEC.md),
  and it passes each writer test of [conformance.md](conformance.md).
- A conforming reader obeys each reader requirement of SPEC.md, passes each reader test of
  conformance.md, and reads each golden folder in `recording-files/golden/` to the expected result.
- Each requirement has an ID `SFF-NNN`. Each test has an ID `SFT-NNN` and names the requirements
  that it checks.

## Implementations

This repository is a spec. It holds the spec, the conformance test list, the golden folders and the
runnable conformance tests. It holds no reader, writer, converter, repair tool or JavaScript reader,
and there is no package `skellyspecs` or `skellyspecs[write]` ([ADR-YBT1](../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md) items 1 and 2).

- skellycam, freemocap, skellysync and the Blender addon each implement their own reading and
  writing. skellycam owns its Python writer (the camera files, the CSV sidecars, the Opus fMP4
  audio, the manifest and the capture info JSON), the crash repair, the opening of a folder with
  the recognition of old formats and a JavaScript reader in skellycam-ui. skellycam has no "upgrade
  recording" converter: it plays old recordings as they are ([ADR-46NQ](../decisions/entries/46NQ-old-recordings-play-as-they-are-no-upgrade-converter.md)).
  skellysync is the only converter of old recordings. skellycam converts no recording
  ([ADR-A8Y2](../decisions/entries/A8Y2-skellysync-is-the-only-converter-of-old-recordings.md)).
- A reader gives the scope `full` or `player` of SFF-892. A JavaScript reader gives only `player`.
- A writer encodes Opus with libopus (SFF-762, SFF-763)
  ([ADR-92TM](decisions/entries/92TM-opus-audio-in-fragmented-mp4.md) item 2). The library that
  calls libopus is the choice of each writer ([ADR-YBT1](../decisions/entries/YBT1-spec-only-test-adapter-and-labels.md) item 1).
- Each implementing repository writes a thin test adapter and runs the tests of
  `recording-files/tests/conformance/` at a pinned commit of this repository against its own code
  ([conformance.md, "The test adapter"](conformance.md#the-test-adapter)).

