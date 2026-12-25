# 18SZ — The state of the sidecars and pipelines branches counts as a program release

**Status:** accepted, 2026-12-25 (user: item 1, and item 5 by a later answer of that day; a session
chose items 2 to 4 and 6 and the sentence on a host of Consequences;
[2T62](2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md) replaces item 6 and gives the rule
that Consequences names as open).

## Decision

1. The user ruled on 2026-12-25: the content of the sidecars and pipelines branches of the
   programs goes to the main line of freemocap and becomes a release. Each change of a file
   format against that state needs a new version of the format.
2. Thus a program release wrote sidecars of `2.0.0-alpha.1` and pipeline files of
   `2.0.0-alpha.2`: the values of `formats.toml` on `main`.
3. The branch `dom/more-models` changes the rules of the two formats. `tools/format_versions.py
   bump` increases each pre-release one time for all changes of the branch: the model sidecars
   to `2.0.0-alpha.2`, and the pipeline files to `2.0.0-alpha.3`.
4. A later change of the same branch does not increase the value again: no program release
   wrote the new value.
5. Spec-forced edit: the example sidecars `rtmw-wholebody133` and `yolox-person` get
   `schema_version: "2.0.0-alpha.2"`. The conformance suite requires the current value in each
   example sidecar (`model-sidecars/tests/conformance/test_sidecar_examples.py`).
6. The example pipeline files keep their `schema_version`. Each value is a recorded
   pre-release (`V-pipeline.file-1`), and no check requires the current value.

## Reason

- [Schema versioning](../../model-sidecars/format/versioning.md#semantics) increases `N` at the
  first spec change after a program release wrote sidecars of `alpha.N`. The pipeline changelog
  has the same rule ([ADR-YA05](YA05-skellyspecs-owns-each-file-format-version.md)).
- The notes of `formats.toml` said that no program release wrote the two values. The ruling
  makes this reason false.
- Item 5: the change gives the value, so the edit adds no value of its own
  ([Reference examples](../../model-sidecars/model-addition-workflow/reference-examples.md#when-a-spec-change-makes-an-example-invalid)
  step 3). The list of step 2 does not name this edit: the user confirms it or asks for a new
  export copy.
- Item 6: the example pipeline files of the earlier increase kept their value when they did not
  use the change.

## Consequences

- A writer of this commit writes the new values. A host adds them to the values that it
  implements.
- `pipeline_sha256` hashes `schema_version`. A pipeline file that changes its value gets a new
  `pipeline_sha256`.
- The two example sidecars are no byte copies of an export until the next export copy.
- Open, for the user: the pipeline spec has no rule on the older pre-release values that a host
  reads.
