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
| Value | `"2.0.0-alpha.1"`, the current pre-release of the open target `2.0.0` |
| Pattern | SemVer `MAJOR.MINOR.PATCH`, with an optional pre-release tag `alpha.N`, for example `"2.0.0-alpha.1"` |

Write the value in quotes. An unquoted value can load as a number: YAML reads an unquoted `2.0` as a float. A number is not a valid `schema_version` (`V-format.versioning-1`; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).

See also [`schema_version` history](../changelog.md#schema_version-history).

### Semantics

- **`schema_version` on a sidecar** names the spec version that the sidecar follows. The open target is `2.0.0`. Until a final release of a program writes `2.0.0`, a sidecar has the current pre-release `"2.0.0-alpha.1"` of `formats.toml`. Each spec change targets the open target until it is released (skellytracker ADR-6GE2; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- **Implemented versions only** — A host loads only the `schema_version` values that it implements. Each skellytracker release lists the versions that it implements in `[tool.skellyspecs]` of its `pyproject.toml` ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). It is not necessary for a release to implement an older version (skellytracker ADR-6GE2). Each sidecar has one reading: the current text of the spec. The spec has no legacy reading of an older `schema_version` (skellytracker ADR-0QKK).
- **Pre-release version** — A pre-release value `X.Y.Z-alpha.N` names the open target and a state of its draft. `N` increases at the first spec change after a program release (a pre-release too) wrote sidecars of `alpha.N`. `tools/format_versions.py bump model-sidecars alpha` increases it, and the changelog records each value. A host lists the pre-release values that it implements. A final host implements no pre-release value. Thus the final `2.0.0` does not load a `"2.0.0-alpha.1"` sidecar ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- **Unknown version** — A host rejects a sidecar with a `schema_version` that it does not implement. The error names the version (skellytracker ADR-6GE2).

### Version-aware compatibility

Removed. The spec has no legacy reading of an older `schema_version` (skellytracker ADR-0QKK).

## Validation rules

- [ ] `V-format.versioning-1` `schema_version` must be a string that is a released version heading of the [changelog](../changelog.md#revisions) or a pre-release of the open target that the changelog records. Until `2.0.0` is released, only the recorded pre-releases of `2.0.0` are valid, for example `"2.0.0-alpha.1"` ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- [ ] `V-format.versioning-2` A host must reject a `schema_version` that it does not implement, with an error that names the version (skellytracker ADR-6GE2).

## Implementer guidance

No exporter evidence yet.

skellytracker (skellytracker ADR-0016):

- The capability check: the catalog lists a sidecar as unavailable, with the reason, when the sidecar uses a spec section that skellytracker does not implement. It also lists a sidecar as unavailable when skellytracker does not implement its `schema_version` (skellytracker ADR-6GE2). An attempt to load an unavailable sidecar is an error. The error names the section or the version. Thus a user sees why a model is not available before a run starts. (skellytracker `skellytracker/core/detectors/catalog.py` (`_read_sidecar`, `load_detector_sidecar`) and `skellytracker/core/model_spec/sections.py` (`unimplemented_sections`); skellytracker ADR-0016)
- A host lists an older spec version only while its current text still reads that version the same way. When a later version changes the meaning of a field, a host stops listing the older version. Do not add a legacy reading for an older `schema_version` (skellytracker ADR-0QKK; skellytracker ADR-6GE2). (implementation stage)
- The capability check uses the functions that normalize a resolved sidecar and match it to spec sections: `normalize`, `matches` and `applies` in `skellytracker/core/model_spec/sidecar_normalize.py`. They are pure functions. `applicable_sections` and `unimplemented_sections` of `sections.py` call `normalize` and `applies`. The trace tool `tools/sidecar_trace.py` loads the lead copy of the module, `model-sidecars/reference/sidecar_normalize.py`. The package module must have the code of the lead copy (`skellytracker/tests/spec/test_sidecar_normalize.py`). Do not write these rules again in the check. (skellytracker `skellytracker/core/model_spec/sidecar_normalize.py` and `skellytracker/core/model_spec/sections.py`; skellytracker ADR-0016)
- Map a catalog entry to detector code by its role and its spec sections. Do not select the code by a hand-chosen registry key. `create_detector` of the generic detectors selects `GenericObjectDetector` or `GenericKeypointDetector` by the `role` of the catalog entry. The capability check refuses a sidecar that uses a spec section that the package does not run. Each old detector module still loads one sidecar from a fixed path at import, and it registers its class under a hand-chosen key, for example `KEYPOINT_DETECTOR_REGISTRY["rtmpose"]`. (skellytracker `skellytracker/core/detectors/generic/session.py` (`create_detector`) and the old module `skellytracker/core/detectors/keypoint_detectors/rtmw/wholebody/rtmw_wholebody_detector.py`; skellytracker ADR-0016)
- The old package detectors, their `detector_type` keys and their sidecars are deleted and replaced by exporter models. They get no alias and no catalog claim. (skellytracker ADR-AMJ8) (implementation stage)
- Take the sizes from the `sizes` of the sidecar. An unknown size name is an error, not a silent fallback. (skellytracker `skellytracker/core/model_spec/model.py` (`SidecarModel.size`) and `skellytracker/core/detectors/catalog.py` (`DetectorEntry.artifact`); skellytracker ADR-0016)

## Authoring guidance

- Do not publish a sidecar to a shared or remote sidecar root until a final skellytracker release loads its `schema_version`. A pre-release does not end this ban. The private Hugging Face test repo of the implementation stage is the one exception. A sidecar with a pre-release value never meets this rule, so the ban ends only for `"2.0.0"` after the release of `2.0.0` (skellytracker ADR-6GE2; skellytracker ADR-0016; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- A sidecar with a pre-release value, for example `"2.0.0-alpha.1"`, is a test sidecar. Put it only in the private test repo and in the spec examples. After the release of its version, export the sidecar again with the released value ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)).
- The OpenMMLab-Exporter draft writers of `rtmdet-person` and RTMO and Roboflow-Exporter write a placeholder `schema_version`, not the string `"2.0.0"`.
  - The OpenMMLab-Exporter rtmw writer follows spec 2.0.0. The pipeline adds `schema_version` with the value `"2.0.0"` to its document. The run never calls a draft writer. (OpenMMLab-Exporter [`pipeline/sidecar.py:50-51`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/pipeline/sidecar.py#L50-L51), [`pipeline/sidecar.py:196`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/pipeline/sidecar.py#L196) and [`pipeline/family.py:34-38`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/pipeline/family.py#L34-L38))
  - The placeholder fails `V-format.versioning-1`. The value `"2.0.0"` of the rtmw writer fails it too, until `2.0.0` is released ([ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). The [re-export request](../decisions/open-work.md#re-export-requests) asks for the change. (OpenMMLab-Exporter [`rtmdet_person/sidecar.py:29-31`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/rtmdet_person/sidecar.py#L29-L31), [`rtmo/sidecar.py:30-32`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/rtmo/sidecar.py#L30-L32), [`rtmdet_person/adapter.py:11-12`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/rtmdet_person/adapter.py#L11-L12) and [`rtmo/adapter.py:17-19`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/rtmo/adapter.py#L17-L19); Roboflow-Exporter [`rf_detr/sidecar.py:30-32`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L30-L32) and [`README.md:561-563`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/README.md#L561-L563))
  - Ultralytics-Exporter writes the release string `v2024.09.1019`. It also fails `V-format.versioning-1`. (Ultralytics-Exporter [`yolo_sidecar.py:19`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/69499e7d292e6f3583ab9429c45a334af3377097/yolo_sidecar.py#L19))
- A validation claim needs a committed check.
  - The message of the Ultralytics-Exporter [commit](https://github.com/domisjustanumber/Ultralytics-Exporter/commit/f52ef687a7a651447ff289d0e40a7856c2b7d50c) says that the sidecars passed `load_sidecar` on a skellytracker branch. The test that repeats the check skips itself through `pytest.importorskip`, because skellytracker is not a dependency of the exporter. (Ultralytics-Exporter commit message and [`tests/test_yolo_sidecar.py:568-579`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/tests/test_yolo_sidecar.py#L568-L579); Ultralytics-Exporter [`pyproject.toml`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/pyproject.toml))
  - The Qualcomm-Exporter README says that the sidecar passed `load_sidecar()`, but no test or script in that repo calls it. (Qualcomm-Exporter [`README.md:108-113`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/README.md#L108-L113))
