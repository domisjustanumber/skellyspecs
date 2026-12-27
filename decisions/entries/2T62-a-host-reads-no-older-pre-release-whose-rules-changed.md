# 2T62 — A host reads no older pre-release whose rules changed

**Status:** accepted, 2026-12-25 (user: items 1 and 2; a session chose the texts of items 3 to 6 and items 7 and 8). On 2026-12-26 the user accepted item 7 (user: "Otherwise yes to R1-6", to the question "R6 - Version and scope details. This covers refusing files from older test versions with a clear error, and which Google file and size the hand models come from (`hand_landmarker.task`, full size, with its own image scaling). Do you accept these?"; the question lists item 7 of this entry; PR: pending).

## Decision

1. The user decided on 2026-12-25: a host refuses a sidecar of `2.0.0-alpha.1` and a pipeline
   file of `2.0.0-alpha.2` or older, with a clear error. Before, a host read such a file with
   the new rules, so some files loaded and some failed.
2. The user confirmed on 2026-12-25 the edit of item 5 of
   [ADR-18SZ](18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md): the new
   `schema_version` in the example sidecars `rtmw-wholebody133` and `yolox-person`.
3. Sidecars, [Schema versioning](../../model-sidecars/format/versioning.md#semantics) and
   `V-format.versioning-2`: a host does not implement a value when a rule or the meaning of a
   field changed after that value. The rule that a host rejects a value that it does not
   implement, with an error that names the version, was there before.
4. Pipeline files, [File](../../tracker-pipelines/file.md#behaviour) item 9 and the new rule
   `V-pipeline.file-6`: the two rules of item 3. The pipeline spec had no rule on the values
   that a host reads. The rules of `pipeline.file` have no vector, and this rule has none.
5. [File format versions](../../README.md#file-format-versions-normative), "Reader": a reader
   reads each released version of its majors. For a pre-release value, the spec of the format
   says what a reader reads.
6. No second increase of a pre-release: no program release wrote `2.0.0-alpha.2` of the
   sidecars or `2.0.0-alpha.3` of the pipeline files, so these rules are part of the one
   change of the branch `dom/more-models`.
7. Spec-forced edit, in place of item 6 of ADR-18SZ: each of the seven example pipeline files
   gets `schema_version: "2.0.0-alpha.3"`. With item 4, a host cannot load an example of an
   older value. The `pipeline_sha256` of each example changes.
8. The conformance test of the pipeline versions requires the released versions and the
   current pre-release of `formats.toml`, not each version of the changelog.

## Reason

- Each file has one reading, the current text. Rows 60 to 77 of the sidecar changelog and rows
  59 to 67 of the pipeline changelog changed rules: for example, `fit.unannotated_points` is
  now required in a sidecar with a score map. A file of the older value thus fails, or it loads
  with another meaning, and the user does not see the cause.
- The guidance of the sidecar spec said that a host stops to list such a value. It was not a
  rule, and the pipeline spec had no text.
- Item 7 is the same kind of edit as the one of item 2: the change gives the value, so the
  edit adds no value of its own.

## Consequences

- skellytracker implements only the two current values, and its errors name the version.
- A user file of an older pre-release must get the new value and obey the current rules.
- `tools/tests/bundle_samples.py` keeps `"2.0.0"` in its pipeline sample: the bundle tool
  checks only the SemVer form.

## Alternatives rejected

- A legacy reading of an older value: the sidecar spec refuses it (skellytracker ADR-0QKK).
- The examples with their old values: no host could load them.

## Open work

[open-work.md](../open-work.md)
