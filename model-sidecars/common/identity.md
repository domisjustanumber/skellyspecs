---
id: common.identity
title: Identity
kind: common
selectors: []
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar  # load_sidecar gives it the path under the sidecar root for V-common.identity-1, -7 and -8.
  load: skellytracker/core/model_spec/model.py::SidecarModel
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/sidecar/test_yolox_sidecar.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/model_spec/test_loader.py
vectors: vectors/common.identity.yaml
status: {spec: stable, validate: implemented, load: implemented}
---

# Identity

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `schema_version` | string | yes | The spec version that the sidecar follows: a SemVer version of `formats.toml` in quotes, for example `"2.0.0-alpha.2"`. [Schema versioning](../format/versioning.md) gives the valid values (`V-format.versioning-1`; [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). |
| `source` | object | yes | The library that wrote the sidecar. The mapping has exactly two fields: `name` and `version`. `source` has no default (skellytracker ADR-0QKK). |
| `source.name` | string | yes | The package name of the library that wrote the sidecar. Examples: `openmmlab-exporter` and `skellytracker`. The pattern is `^[a-z0-9]+(-[a-z0-9]+)*$`. |
| `source.version` | string | yes | The released version of that library, for example `0.1.0`. |
| `model_id` | string | yes | The model identifier. It matches the sidecar basename. For a sidecar whose `role` is `[object_detector]`, it is the family, for example `yolo26`. For a sidecar whose `role` includes `keypoint_detector`, it is `{family}-{group}` or `{family}-{group}-{variant}`, for example `rtmw-wholebody`, `rtmw-wholebody133` or `rtmo-coco17-body7` (see [Keypoint detector id](#keypoint-detector-id)). |
| `display_name` | string | yes | A name that a person can read. |
| `role` | array[enum] | yes | One or both of `object_detector` and `keypoint_detector`. Examples: `[object_detector]`, `[keypoint_detector]` and `[object_detector, keypoint_detector]`. The last example is for a one-stage model such as RTMO or YOLO26-pose. A sidecar has both roles only when it declares the keypoints of each object: a `packed_keypoints` object or an `instance_keypoints` output ([Bottom-up keypoints](../post/keypoint/bottom-up.md#fields)). A detector that gives points with each box and does not declare them has the `role` `[object_detector]`: the author names the columns of the points in `fields` ([ADR-708M](../decisions/entries/708M-home-of-a-sidecar-with-both-roles.md)). |
| `sizes` | object | yes | A map of size name → size definition (see [Sizes](sizes-and-artifacts.md#sizes)). The map must have at least one size. |

## Keypoint detector id

```text
model_id  = {family}-{group}
          | {family}-{group}-{variant}
{family}  = ^[a-z0-9]+(-[a-z0-9]+)*$        the family id, for example rtmw, rtmo or yolo26
{group}   = hand | face | body | wholebody  a body region
          | ^[a-z]+[1-9][0-9]*$             a keypoint set: a set name and its keypoint count,
                                            for example wholebody133, coco17, halpe26 or hand21
{variant} = ^[a-z0-9]+(-[a-z0-9]+)*$        one or more tokens, with one - between two tokens
```

- This heading applies to each sidecar whose `role` includes `keypoint_detector`, also when its
  `role` includes `object_detector`.
- Such a sidecar is `detectors/keypoint_detectors/{family}/{group}/{model_id}.yaml`
  (see [Storage layout](../format/file-layout.md#storage-layout)). The folder gives `{family}` and
  `{group}`. The `model_id` starts with `{family}-{group}`.
- The number of a keypoint set is the point count `P` of the model: `len(keypoint.point_names)`.
- `{variant}` separates two models of one family with the same group. Examples are a training set
  (`body7`) and a stage of a pipeline (`landmark`). The sidecar basename separates the two sidecars
  in one folder (`V-common.identity-1`).
- A family id can contain `-`, so the `model_id` alone does not give its tokens. The folder gives
  them.
- The ONNX file names, the catalog key `<model_id>@<source.name>` and the discovery rule do not
  change.
- The [Storage layout](../format/file-layout.md#storage-layout) gives the branch of a sidecar from
  its `role` (`V-common.identity-9`).

## Validation rules

- [ ] `V-common.identity-1` `model_id` must match the sidecar basename (`{model_id}.yaml`).
- [ ] `V-common.identity-2` `role` must be a non-empty subset of `object_detector`/`keypoint_detector`.
- [ ] `V-common.identity-3` The sidecar must have `display_name`, `input` (with `name`) and a non-empty `outputs` array. Each entry of the array must have `name`.
- [ ] `V-common.identity-4` The sidecar must have a top-level `source` mapping. The mapping must have exactly the keys `name` and `version`.
- [ ] `V-common.identity-5` `source.name` must be a non-empty string. `source.version` must be a non-empty string.
- [ ] `V-common.identity-6` `source.name` must match the pattern `^[a-z0-9]+(-[a-z0-9]+)*$`.
- [ ] `V-common.identity-7` A sidecar in `detectors/keypoint_detectors/{family}/{group}/` must have the `model_id` `{family}-{group}`, or `{family}-{group}-{variant}`. `{family}` and `{variant}` must match `^[a-z0-9]+(-[a-z0-9]+)*$`.
- [ ] `V-common.identity-8` The `{group}` folder of a sidecar in `detectors/keypoint_detectors/` must be `hand`, `face`, `body` or `wholebody`, or match `^[a-z]+[1-9][0-9]*$`. The number of such a group must equal `len(keypoint.point_names)`.
- [ ] `V-common.identity-9` A sidecar whose path under its sidecar root starts with `detectors/` must be in `detectors/keypoint_detectors/{family}/{group}/` when its `role` includes `keypoint_detector`. Otherwise it must be in `detectors/object_detectors/{family}/`. `V-common.identity-7`, `V-common.identity-8` and `V-common.identity-9` do not check a sidecar whose path under its sidecar root does not start with `detectors/`. They also do not check a sidecar that a validator gets with no path under a sidecar root. The folder that holds the file must be the `{group}` folder or the `{family}` folder of that path: a sidecar in a folder above or below it fails `V-common.identity-9`. `V-common.identity-7` and `V-common.identity-8` check only a sidecar whose `role` includes `keypoint_detector` and whose file a `{family}/{group}/` folder of `detectors/keypoint_detectors/` holds. For each other sidecar under `detectors/keypoint_detectors/`, only `V-common.identity-9` fails ([ADR-708M](../decisions/entries/708M-home-of-a-sidecar-with-both-roles.md)).

See also [Outputs](outputs.md#validation-rules).

## Implementer guidance

No exporter evidence yet.

- `load_sidecar` knows the path of the sidecar and its root. It gives the path under the root to `check_sidecar` as `relative_path`. `check_sidecar` checks `V-common.identity-1` on the basename. It checks `V-common.identity-7` and `V-common.identity-8` when the path under the root starts with `detectors/keypoint_detectors/`. `SidecarModel` does not know the path. `V-common.identity-8` needs the resolved `keypoint.point_names`, so these checks run after `resolve_sidecar_composition`. The package sidecar `rtmw-wholebody133` is in the keypoint set group `rtmw/wholebody133/`. (skellytracker `skellytracker/core/model_spec/loader.py` (`load_sidecar`) and `skellytracker/core/model_spec/rules.py` (`check_sidecar`); part 6 of the [model-id-suffix proposal](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/model-sidecars/proposals/model-id-suffix/proposal.md); [ADR-52NQ](../decisions/entries/52NQ-model-id-suffix.md))

skellytracker (skellytracker ADR-0016):

- The catalog key of a sidecar is `<model_id>@<source.name>`, for example `rtmw-wholebody133@openmmlab-exporter`. Do not use `model_id` alone as the key. Two sources can write the same `model_id`. (skellytracker `skellytracker/core/detectors/catalog.py` (`_read_sidecar`); skellytracker ADR-0016)
- The catalog can find more than one version of one key. [Selection](../format/file-layout.md#selection) gives the sidecar that a reference uses. The catalog lists the other versions as superseded. (skellytracker `skellytracker/core/detectors/catalog.py` (`scan_sidecar_roots`, `_version_order`); skellytracker ADR-0016; [ADR-5HS0](../../decisions/entries/5HS0-channels-and-sidecar-selection.md))
- A config can pin a version with `<key>==<version>`. The package code has no channels yet: without a pin, it takes the newest version of all sidecar roots. Stage 2.6 of the skellytracker implementation plan adds the channels. (skellytracker `skellytracker/core/detectors/catalog.py` (`split_key`, `_select`); skellytracker ADR-0016; skellytracker ADR-T0C1)
- Two sidecars can have the same key and the same `source.version`, but different file bytes. Then that catalog entry is unavailable. The reason names the paths of the two files. (skellytracker `skellytracker/core/detectors/catalog.py` (`scan_sidecar_roots`); skellytracker ADR-0016)
- The name `skellytracker` is reserved for the package root. In a different root, a sidecar with `source.name: skellytracker` is unavailable. Thus a user folder cannot silently replace a model that skellytracker ships. (skellytracker `skellytracker/core/detectors/catalog.py` (`RESERVED_SOURCE`, `_read_sidecar`); skellytracker ADR-0016)
- One key can be in more than one root. Then the catalog logs the path of the sidecar that it uses. (skellytracker `skellytracker/core/detectors/catalog.py` (`scan_sidecar_roots`); skellytracker ADR-0016)
- Each run records three values in its output metadata: the chosen key, its `source.version` and the SHA-256 of the sidecar file. Thus a result names exactly the sidecar that made it. (skellytracker `skellytracker/core/pipelines/run.py` (`PipelineRun.models`); skellytracker ADR-0016)

## Authoring guidance

- Write the family id as the `model_id` of a sidecar whose `role` is `[object_detector]`. For a sidecar whose `role` includes `keypoint_detector`, write `{family}-{group}` or `{family}-{group}-{variant}` ([Keypoint detector id](#keypoint-detector-id)). The file basename is the same id. The values in use are `rtmdet-person`, `rtmw-wholebody133`, `rtmo-coco17-body7`, `rfdetr`, `yolo26` and `mediapipe-person-detector`. Ultralytics-Exporter writes `yolo26-body` for YOLO26 pose (see the next item). (OpenMMLab-Exporter [`rtmdet_person/identity.py:23-26`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L23-L26), [`rtmw/identity.py:33-36`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/rtmw/identity.py#L33-L36) and [`rtmo/identity.py:39-42`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/rtmo/identity.py#L39-L42); Roboflow-Exporter [`rf_detr/identity.py:10`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/identity.py#L10); Ultralytics-Exporter [`yolo_sidecar.py:22-25`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L22-L25); Qualcomm-Exporter [`qai_catalog.py:49-62`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L49-L62)) The reference example `rtmw-wholebody` has an older OpenMMLab-Exporter id. The re-export request rebuilds it.
- Write the keypoint set as `{group}` in each new sidecar. Use the set name of the other sidecars of that landmark schema, for example `wholebody133` (`rtmw-wholebody133`) and `coco17` (`rtmo-coco17-body7`). For YOLO26 pose, write `yolo26-coco17` in `yolo26/coco17/`; `yolo26-body` in `yolo26/body/` also obeys the rules. A body region stays a valid group. With a keypoint set, `V-common.identity-8` checks the keypoint count, and two keypoint sets of one body region give two ids in one family, for example `rtmpose-coco17-body7` and `rtmpose-halpe26`. ([ADR-708M](../decisions/entries/708M-home-of-a-sidecar-with-both-roles.md); [ADR-52NQ](../decisions/entries/52NQ-model-id-suffix.md); the bundles `handover/model-rtmpose-coco17-body7@openmmlab-exporter/` and `handover/model-rtmpose-halpe26@openmmlab-exporter/` of OpenMMLab-Exporter, at commit `839a3fb9cf2179b8645a05ae1111d89b05411827` of its branch `dom/more-models` (secondary))
- Do not put a size in the sidecar `model_id`. OpenMMLab-Exporter has a `model_id` for each size, for example `rtmdet-person-nano`. That id names the artifacts and the reports. It does not go into the sidecar. (OpenMMLab-Exporter [`rtmdet_person/identity.py:117`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L117), [`rtmdet_person/identity.py:129`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L129), [`rtmdet_person/identity.py:146-147`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L146-L147) and [`rtmdet_person/sidecar.py:188-199`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/sidecar.py#L188-L199))
- Write a `display_name` with no size, batch or precision. The values in use are `RTMDet Person`, `RTMW WholeBody`, `RTMO Body7`, `RF-DETR`, `YOLO26`, `YOLO26 Pose` and `MediaPipe Person Detector`. (OpenMMLab-Exporter [`rtmdet_person/identity.py:24`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L24), [`rtmw/identity.py:26`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/identity.py#L26) and [`rtmo/identity.py:25`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/identity.py#L25); Roboflow-Exporter [`rf_detr/sidecar.py:33`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L33); Ultralytics-Exporter [`yolo_sidecar.py:98-101`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L98-L101); Qualcomm-Exporter [`qai_catalog.py:54`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L54))
- Take `role` from a constant of the family, not from the graph. YOLO26 pose and RTMO have `[object_detector, keypoint_detector]`, because one pass gives boxes and keypoints, and the sidecar declares the keypoints ([Fields](#fields)). Such a sidecar is under `detectors/keypoint_detectors/` (`V-common.identity-9`). (Ultralytics-Exporter [`yolo_sidecar.py:589-593`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L589-L593); OpenMMLab-Exporter [`rtmo/sidecar.py:33`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/sidecar.py#L33), [`rtmo/sidecar.py:234`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/sidecar.py#L234))
- OpenMMLab-Exporter writes `rtmw-wholebody133` in `rtmw/wholebody133/` and `rtmo-coco17-body7` in `rtmo/coco17/`. The group is a keypoint set. `body7` is the variant: the training set of the second RTMO COCO-17 model line. `body7` is not a group: it is not a part, and 7 is not the keypoint count 17 (`V-common.identity-8`). The MediaPipe-Exporter plan names `mediapipe-hand-landmark` and `mediapipe-hand-recrop`: the group `hand` with the variants `landmark` and `recrop`. These ids obey the rules. That plan is older than the item on the keypoint set. (OpenMMLab-Exporter [`rtmw/identity.py:33-36`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/rtmw/identity.py#L33-L36) and [`rtmo/identity.py:39-42`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/rtmo/identity.py#L39-L42); the untracked hand pipeline plan of MediaPipe-Exporter (secondary))
- Give the MediaPipe hand re-crop model `role: [keypoint_detector]`. Put its two points, `crop_center` and `crop_scale`, in a crop-only group of its landmark schema ([Crop-only groups](../post/keypoint/landmark-schema.md#crop-only-groups); [ADR-3DQA](../decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)). The plans of MediaPipe-Exporter and Qualcomm-Exporter describe it with this role and these two points. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary); the untracked hand pose plan of Qualcomm-Exporter (secondary))
- Qualcomm-Exporter names the component `person_detector`. The upstream class is `PoseDetector` in `qai_hub_models` 0.64.0. (Qualcomm-Exporter [`qai_catalog.py:49-62`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L49-L62); `qai_hub_models/models/mediapipe_pose/model.py:96`, installed 0.64.0, not in git)
- Write the package name of the library that writes the sidecar as `source.name`. Write the released version of that library as `source.version`. For OpenMMLab-Exporter, the values are `openmmlab-exporter` and `0.1.0`. (skellytracker ADR-0016; OpenMMLab-Exporter [`pyproject.toml:2-3`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/cce619dcfb8acae4ed66c59db935ac8cc0aa5b5b/pyproject.toml#L2-L3))
- A sidecar that a person writes by hand has no writer library. For such a sidecar, write the author's own name as `source.name`, in the pattern of `V-common.identity-6`. Write a version that the author chooses as `source.version`.
- The pattern of `source.name` is the normalized form of a Python package name (PEP 503): lowercase letters and digits, with one `-` between two parts. Thus each package has one spelling. Write this form also when the package metadata has capital letters, `_` or `.`. The package names in use match the pattern: `openmmlab-exporter`, `roboflow-exporter`, `ultralytics-exporter`, `qualcomm-exporter` and `skellytracker`. (OpenMMLab-Exporter [`pyproject.toml:2`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/cce619dcfb8acae4ed66c59db935ac8cc0aa5b5b/pyproject.toml#L2); Roboflow-Exporter [`pyproject.toml:2`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/c64fd2a32a51e29cdbf9b1b31473c8e441839d07/pyproject.toml#L2); Ultralytics-Exporter [`pyproject.toml:2`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/2e0280e050fb2bb16bf7f9a1ba89af5f18db67d4/pyproject.toml#L2); Qualcomm-Exporter [`pyproject.toml:2`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/pyproject.toml#L2); skellytracker `pyproject.toml:9`)
- The version of each of these exporter packages is `0.1.0`. YAML reads `0.1.0` as a string. YAML reads `1.0` as a number, so write such a version in quotes (`"1.0"`). The `--source` option of `tools/sidecar_refs.py` writes the quotes when YAML needs them. (OpenMMLab-Exporter [`pyproject.toml:3`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/cce619dcfb8acae4ed66c59db935ac8cc0aa5b5b/pyproject.toml#L3), Roboflow-Exporter [`pyproject.toml:3`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/c64fd2a32a51e29cdbf9b1b31473c8e441839d07/pyproject.toml#L3), Ultralytics-Exporter [`pyproject.toml:3`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/2e0280e050fb2bb16bf7f9a1ba89af5f18db67d4/pyproject.toml#L3), Qualcomm-Exporter [`pyproject.toml:3`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/pyproject.toml#L3); `tools/sidecar_refs.py` (`_yaml_scalar`))
