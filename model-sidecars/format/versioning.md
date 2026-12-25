---
id: format.versioning
title: Schema versioning
kind: format
selectors: []
implemented_by:
  validate: skellytracker/core/model_spec/versioning.py::check_schema_version
  load: skellytracker/core/model_spec/loader.py::load_sidecar
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/model_spec/test_loader.py
  - skellytracker/tests/detectors/test_catalog.py
vectors: null
status: {spec: stable, validate: implemented, load: implemented}
---

# Schema versioning

## Behaviour

`schema_version` is a **string**. The spec version is the SemVer version that skellyspecs gives to the sidecar spec: the entry `model-sidecars` of [`formats.toml`](../../formats.toml). It increases only when the spec changes. A skellytracker release with no spec change makes no spec version. The spec version is not the release number of skellytracker ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

| Aspect | Rule |
|--------|------|
| Field | `schema_version` |
| Type | string |
| Value | `"2.0.0-alpha.2"`, the current pre-release of the open target `2.0.0` |
| Pattern | SemVer `MAJOR.MINOR.PATCH`, with an optional pre-release tag `alpha.N`, for example `"2.0.0-alpha.2"` |

Write the value in quotes. An unquoted value can load as a number: YAML reads an unquoted `2.0` as a float. A number is not a valid `schema_version` (`V-format.versioning-1`; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

See also [`schema_version` history](../changelog.md#schema_version-history).

### Semantics

- **`schema_version` on a sidecar** names the spec version that the sidecar follows. The open target is `2.0.0`. Until a final release of a program writes `2.0.0`, a sidecar has the current pre-release `"2.0.0-alpha.2"` of `formats.toml`. Each spec change targets the open target until it is released (skellytracker ADR-6GE2; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- **Implemented versions only** — A host loads only the `schema_version` values that it implements. Each skellytracker release lists the versions that it implements in `[tool.skellyspecs]` of its `pyproject.toml` ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). It is not necessary for a release to implement an older version (skellytracker ADR-6GE2). Each sidecar has one reading: the current text of the spec. The spec has no legacy reading of an older `schema_version` (skellytracker ADR-0QKK). A host does not implement a value when a rule or the meaning of a field changed after that value: with the one reading, a sidecar of that value can fail, or it can load with another meaning ([ADR-2T62](../../decisions/entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md)).
- **Pre-release version** — A pre-release value `X.Y.Z-alpha.N` names the open target and a state of its draft. `N` increases at the first spec change after a program release (a pre-release too) wrote sidecars of `alpha.N`. `tools/format_versions.py bump model-sidecars alpha` increases it, and the changelog records each value. A host lists the pre-release values that it implements. A final host implements no pre-release value. Thus the final `2.0.0` does not load a `"2.0.0-alpha.2"` sidecar ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- **Unknown version** — A host rejects a sidecar with a `schema_version` that it does not implement. The error names the version (skellytracker ADR-6GE2).

### Version-aware compatibility

Removed. The spec has no legacy reading of an older `schema_version` (skellytracker ADR-0QKK).

## Validation rules

- [ ] `V-format.versioning-1` `schema_version` must be a string that is a released version heading of the [changelog](../changelog.md#revisions) or a pre-release of the open target that the changelog records. Until `2.0.0` is released, only the recorded pre-releases of `2.0.0` are valid, for example `"2.0.0-alpha.2"` ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- [ ] `V-format.versioning-2` A host must reject a `schema_version` that it does not implement, with an error that names the version (skellytracker ADR-6GE2). A host must not implement a value when a rule or the meaning of a field changed after that value ([ADR-2T62](../../decisions/entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md)).

## Implementer guidance

No exporter evidence yet.

skellytracker (skellytracker ADR-0016):

- The capability check: the catalog lists a sidecar as unavailable, with the reason, when the sidecar uses a spec section that skellytracker does not implement. It also lists a sidecar as unavailable when skellytracker does not implement its `schema_version` (skellytracker ADR-6GE2). An attempt to load an unavailable sidecar is an error. The error names the section or the version. Thus a user sees why a model is not available before a run starts. (skellytracker `skellytracker/core/detectors/catalog.py` (`_read_sidecar`, `load_detector_sidecar`) and `skellytracker/core/model_spec/sections.py` (`unimplemented_sections`); skellytracker ADR-0016)
- A host lists an older spec version only while its current text still reads that version the same way. When a later version changes the meaning of a field, a host stops listing the older version. Do not add a legacy reading for an older `schema_version` (skellytracker ADR-0QKK; skellytracker ADR-6GE2). (implementation stage)
- The capability check gives the sections that a resolved sidecar uses and that the host does not run. The `selectors` in the front matter of a section file give the condition. A host can write one condition for each section that it does not run, as `unimplemented_sections` of skellytracker does. The trace tool `tools/sidecar_trace.py` matches the selectors with `model-sidecars/reference/sidecar_normalize.py`. A host needs no copy of that module ([ADR-1P7G](../../decisions/entries/1P7G-no-host-copy-of-the-sidecar-normalizer.md)). (skellytracker `skellytracker/core/model_spec/sections.py`; skellytracker ADR-0016)
- Map a catalog entry to detector code by its role and its spec sections. Do not select the code by a hand-chosen registry key. `create_detector` of the generic detectors selects `GenericObjectDetector` or `GenericKeypointDetector` by the `role` of the catalog entry. The capability check refuses a sidecar that uses a spec section that the package does not run. Each old detector module still loads one sidecar from a fixed path at import, and it registers its class under a hand-chosen key, for example `KEYPOINT_DETECTOR_REGISTRY["rtmpose"]`. (skellytracker `skellytracker/core/detectors/generic/session.py` (`create_detector`) and the old module `skellytracker/core/detectors/keypoint_detectors/rtmw/wholebody/rtmw_wholebody_detector.py`; skellytracker ADR-0016)
- The old package detectors, their `detector_type` keys and their sidecars are deleted and replaced by exporter models. They get no alias and no catalog claim. (skellytracker ADR-AMJ8) (implementation stage)
- Take the sizes from the `sizes` of the sidecar. An unknown size name is an error, not a silent fallback. (skellytracker `skellytracker/core/model_spec/model.py` (`SidecarModel.size`) and `skellytracker/core/detectors/catalog.py` (`DetectorEntry.artifact`); skellytracker ADR-0016)

## Authoring guidance

- Do not publish a sidecar to a shared or remote sidecar root until a final skellytracker release loads its `schema_version`. A pre-release does not end this ban. The private Hugging Face test repo of the implementation stage is the one exception. A sidecar with a pre-release value never meets this rule, so the ban ends only for `"2.0.0"` after the release of `2.0.0` (skellytracker ADR-6GE2; skellytracker ADR-0016; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- A sidecar with a pre-release value, for example `"2.0.0-alpha.2"`, is a test sidecar. Put it only in the private test repo and in the spec examples. After the release of its version, export the sidecar again with the released value ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- An exporter writes the current value as a constant of its writer, and declares it in `[tool.skellyspecs]` of its `pyproject.toml` ([implementer guide](../../implementer-guide.md)). A placeholder fails `V-format.versioning-1`. The value `"2.0.0"` fails it too, until `2.0.0` is released ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). (OpenMMLab-Exporter [`openmmlab_exporter/sidecar/writer.py:26`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/64d500e0a1dc2823a138df36b54f75f6b238d427/openmmlab_exporter/sidecar/writer.py#L26))
  - Ultralytics-Exporter writes the release string `v2024.09.1019`. It also fails `V-format.versioning-1`. (Ultralytics-Exporter [`yolo_sidecar.py:19`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/69499e7d292e6f3583ab9429c45a334af3377097/yolo_sidecar.py#L19))
- A validation claim needs a committed check.
  - The message of the Ultralytics-Exporter [commit](https://github.com/domisjustanumber/Ultralytics-Exporter/commit/f52ef687a7a651447ff289d0e40a7856c2b7d50c) says that the sidecars passed `load_sidecar` on a skellytracker branch. The test that repeats the check skips itself through `pytest.importorskip`, because skellytracker is not a dependency of the exporter. (Ultralytics-Exporter commit message and [`tests/test_yolo_sidecar.py:568-579`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/tests/test_yolo_sidecar.py#L568-L579); Ultralytics-Exporter [`pyproject.toml`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/pyproject.toml))
  - The Qualcomm-Exporter README says that the sidecar passed `load_sidecar()`, but no test or script in that repo calls it. (Qualcomm-Exporter [`README.md:108-113`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/README.md#L108-L113))
