---
id: format.file_layout
title: File layout
kind: format
selectors: []
implemented_by:
  validate: skellytracker/core/model_spec/loader.py::load_sidecar  # partial. Checks V-common.identity-1, -7 and -8 on the path under the sidecar root. No check of the folder of an object detector or of a shared fragment.
  load: skellytracker/core/model_spec/loader.py::load_sidecar  # partial. Takes the sidecar root as an argument and does not follow a symlink. discover_sidecars and scan_sidecar_roots in skellytracker/core/detectors/catalog.py do the discovery in the package root, the user root and other root folders. No Hugging Face pin and no refresh.
external_impl: []
tests:
  - skellytracker/tests/sidecar/test_yolox_sidecar.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/model_spec/test_loader.py
  - skellytracker/tests/detectors/test_catalog.py
vectors: null
status: {spec: stable, validate: partial, load: partial}
---

# File layout

## Behaviour

### File extension and naming

A sidecar uses the `.yaml` extension. The filename is **`{model_id}.yaml`**. The `model_id` field inside the file matches the basename.

| Artifact | Example |
|----------|---------|
| Sidecar (one for each `model_id`) | `yolo26.yaml` |
| ONNX models (any size × precision) | `yolo26-nano_b3_fp16.onnx`, `yolo26-small_b3_fp32.onnx` |

An ONNX filename gives the size, the batch and the precision: `{model_id}-{size}_b{batch}_{precision}.onnx`. `{batch}` is the value of `batching.batch`. For example, `yolo26-nano_b3_fp32.onnx` has the batch `3`. When `batching.batch` is `dynamic`, the filename has no batch segment: `{model_id}-{size}_{precision}.onnx`. For example, `rtmw-wholebody-l-m_fp32.onnx` (skellytracker ADR-JAA4).

### Style conventions

- The file has the document marker `---` at the top.
- Comments use the `#` prefix.
- The file uses YAML mappings and sequences. It has no trailing commas. Bare strings have no quotes.
- The top-level keys are flat. Nested objects use indentation.
- A string value has quotes only when quotes are necessary.

### Storage layout

A sidecar and its ONNX files are under a sidecar root (`{sidecar_root}`, see [Sidecar roots](#sidecar-roots)). The package root is `skellytracker/core/model_zoo` (skellytracker ADR-AMJ8). The layout follows the detector taxonomy:

```text
{sidecar_root}/
  landmark_schemas/                 # landmark schema files (package root and user root only)
    {name}.yaml
  detectors/
    calibration_detectors/          # calibration targets (e.g. Charuco boards) — hard-coded, not sidecar-defined
    object_detectors/
      {family}/                     # role: [object_detector]
        {model_id}.yaml
        {model_id}-{size}_b{batch}_{precision}.onnx
    keypoint_detectors/
      {family}/                     # role includes keypoint_detector
        hand/
          {model_id}.yaml
          {model_id}-{size}_b{batch}_{precision}.onnx
        face/
          {model_id}.yaml
          ...
        body/
          {model_id}.yaml
          ...
        wholebody/
          {model_id}.yaml
          {model_id}-{size}_b{batch}_{precision}.onnx
        {keypoint set}/   # for example wholebody133, coco17
    shared/                         # optional $ref fragments (no schema_version)
      skeletons/                    # point-name lists and skeletons
      classes/                      # object.classes fragments
```

| Branch | Role | Contents |
|--------|------|----------|
| `landmark_schemas/` | — | The [landmark schema](../post/keypoint/landmark-schema.md#behaviour) files, `{name}.yaml`. Only the package root and the user root have this branch. The registry does not read it in another sidecar root (skellytracker ADR-23F5). |
| `detectors/calibration_detectors/` | calibration | Calibration detectors, for example Charuco boards. They are hard-coded in skellytracker. Sidecars do **not** specify them. |
| `detectors/object_detectors/{family}/` | `[object_detector]` | One sidecar for each family, for example `yolo26/`. |
| `detectors/keypoint_detectors/{family}/{group}/` | includes `keypoint_detector` | Keypoint models, also a one-stage model that gives boxes and keypoints. `{group}` is a body region (`hand`, `face`, `body`, `wholebody`) or a keypoint set with its keypoint count (for example `wholebody133`). Each sidecar in the folder has the `model_id` `{family}-{group}` or `{family}-{group}-{variant}` ([Keypoint detector id](../common/identity.md#keypoint-detector-id) in [Identity](../common/identity.md)). |
| `detectors/shared/` | — | Shared `$ref` fragments. This branch is optional. The fragments carry no `schema_version`. |

The `role` of a sidecar gives its branch ([ADR-708M](../decisions/entries/708M-home-of-a-sidecar-with-both-roles.md)). A sidecar whose path under its sidecar root starts with `detectors/` must be in `detectors/keypoint_detectors/{family}/{group}/` when its `role` includes `keypoint_detector`, also when its `role` includes `object_detector`. Otherwise it must be in `detectors/object_detectors/{family}/` (`V-common.identity-9`). The rule does not check a sidecar whose path under its sidecar root does not start with `detectors/`, for example one sidecar file at the top of a folder that a user adds. `{family}` is the model line, for example `yolo26`. A model line can have a sidecar in each branch. The [family invariant](../common/sizes-and-artifacts.md#sizes) applies to the sizes of one sidecar.

```text
detectors/object_detectors/yolo26/
  yolo26.yaml
  yolo26-nano_b3_fp32.onnx
  yolo26-nano_b3_fp16.onnx
  yolo26-small_b3_fp32.onnx

detectors/keypoint_detectors/rtmw/wholebody/
  rtmw-wholebody.yaml
  rtmw-wholebody-l-m_fp32.onnx
  rtmw-wholebody-x-l_fp32.onnx

detectors/keypoint_detectors/yolo26/coco17/   # both roles
  yolo26-coco17.yaml
  yolo26-coco17-nano_b3_fp32.onnx
```

### File pairing rules

- A sidecar and its ONNX files are together in the leaf model directory (see [Storage layout](#storage-layout)).
- **Fragment files** are shared sections that a `$ref` pulls in. A fragment file is a plain YAML value: a mapping, a sequence or a scalar. It carries **no** `schema_version`. By convention, keep fragment files under `detectors/shared/`.

### Sidecar roots

A sidecar root (`{sidecar_root}`) is a folder that holds sidecars, their ONNX files and their fragments. Each sidecar root must follow the [Storage layout](#storage-layout). These folders are sidecar roots:

- the package root, `skellytracker/core/model_zoo`;
- each local folder that a user adds;
- each Hugging Face repo snapshot. The top folder of the snapshot is `{sidecar_root}`.

A sidecar root has no index file. The [discovery rule](#discovery) finds the sidecars in a root. A folder in which a host keeps the downloaded `url` artifacts is not a sidecar root.

Each sidecar root has a channel. The place of the root gives the channel. A sidecar has no channel field ([ADR-5HS0](../../decisions/entries/5HS0-channels-and-sidecar-selection.md); skellytracker ADR-T0C1 item 5).

| Channel | Sidecar root |
|---|---|
| `builtin` | The package root. |
| `prod` | The snapshot of the `prod` Hugging Face repository that `skellytracker/core/model_zoo/model_sources.yaml` names. |
| `experimental` | The snapshot of the `experimental` Hugging Face repository that `skellytracker/core/model_zoo/model_sources.yaml` names. |
| `user` | The user root, and each local folder and each Hugging Face repository that a user adds. |

A `$ref` target stays inside the root of the file that refers to it (`V-format.composition-4`). The resolver reads each target from that same root (see [File composition](composition.md#ref--reference-another-file-for-any-value)).

### Discovery

In each sidecar root, a `.yaml` file is a sidecar when its top level has both of these keys:

- `schema_version`;
- `model_id`, with a value that is equal to the file name without `.yaml`.

Every other YAML file is not a sidecar. Such a file is a fragment, or it is not part of the format. Examples are skeleton fragments, landmark schema files, canonical mappings and MediaPipe point lists. A fragment has no `schema_version` (see [File pairing rules](#file-pairing-rules)), so the discovery rule never finds a fragment.

### Selection

The catalog key of a sidecar is `<model_id>@<source.name>` ([Identity](../common/identity.md#implementer-guidance)). A reference to a sidecar can pin a version: `<key>==<version>`. A host selects one sidecar for a reference in this order ([ADR-5HS0](../../decisions/entries/5HS0-channels-and-sidecar-selection.md); skellytracker ADR-T0C1 items 6 and 7):

1. **Hash.** When the reference gives a SHA-256 hash, for example the `sidecar_sha256` of a pipeline node, the host uses the sidecar of the key whose file bytes have that hash. The host searches each version in each sidecar root. A version pin limits the search to that version. When no sidecar of the key has the hash, the load fails. The error names the hash and each version of the key that the host found.
2. **Version pin.** Else, when the reference pins a version, the host uses the sidecar of the key with that `source.version`, in each channel. When the key has no sidecar of that version, the load fails.
3. **No version.** Else, the host uses the sidecar of the key with the newest `source.version` in the channels `builtin` and `prod`, in PEP 440 order. A sidecar in the channel `experimental` or `user` is not a candidate. When the key has no sidecar in `builtin` or `prod`, the load fails. The error lists each version of the key and its channel.

## Validation rules

See [Identity](../common/identity.md#validation-rules) (`V-common.identity-7` and `V-common.identity-8` check the folder of a sidecar in `detectors/keypoint_detectors/`, and `V-common.identity-9` checks the branch of each sidecar under `detectors/` against its `role`) and [File composition](composition.md#validation-rules).

## Implementer guidance

- The spec loader names the sidecar root `sidecar_root`. Examples are the `sidecar_root` argument of `load_sidecar` and of `resolve_sidecar_composition`. The old loader still names it `cache_dir`. (skellytracker `skellytracker/core/model_spec/loader.py` (`load_sidecar`) and `skellytracker/core/model_spec/resolution.py` (`resolve_sidecar_composition`); the old loader `skellytracker/core/sidecar/loader.py` (`load_sidecar`, `_default_cache_dir`))
- A reader must resolve YAML anchors and aliases.
  - `yaml.safe_dump` writes a repeated value as an anchor and an alias. The generated YOLO26 pose sidecar has `shape: &id001 [1, 300, 57]` at line 16 and `shape: *id001` at line 22. `yaml.safe_load` resolves both. (Ultralytics-Exporter local export `exports/detectors/keypoint_detectors/yolo26/body/yolo26-body.yaml:16, 22`, not in git, HEAD 2e0280e050fb2bb16bf7f9a1ba89af5f18db67d4; Ultralytics-Exporter [`yolo_sidecar.py:605`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L605))
  - Qualcomm-Exporter turns aliases off in its dumper (`ignore_aliases` returns `True`). It writes the shared dtype map in full under `input` and under `outputs`. (Qualcomm-Exporter [`qai_sidecar.py:19-21`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L19-L21), [`qai_sidecar.py:62-71`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L62-L71))
- The catalog scans these sidecar roots: the package root `skellytracker/core/model_zoo` and the user root. `scan_sidecar_roots` also scans each folder of its argument `other_roots`, for example the top folder of a Hugging Face snapshot. No code reads a Hugging Face repo from a config yet. The user root is the argument `user_root`, else `SKELLYTRACKER_USER_ROOT`, else `platformdirs.user_data_dir("skellytracker", appauthor=False)` + `/models`. Hugging Face snapshots stay in the Hugging Face cache. (skellytracker `skellytracker/core/detectors/catalog.py` (`scan_sidecar_roots`, `resolve_user_root`); skellytracker ADR-0016; skellytracker ADR-0XW9) (implementation stage)
- A Hugging Face root is a Hugging Face model repo. The catalog lists the files of the repo through the Hugging Face API. The config gives the repo id and a commit revision. This revision is the pin. An explicit refresh command moves the pin to the head of the default branch. The refresh downloads only the YAML files (`allow_patterns=["*.yaml"]`). At startup, skellytracker reads only the Hugging Face cache. Thus offline use works. The catalog lists a configured repo that has no refresh yet as "not fetched". When a run uses an ONNX file for the first time, the host downloads the file at the pinned revision. Then the host checks the file against its `sha256`. (skellytracker ADR-0016) (implementation stage)
- In the Hugging Face cache, each file under `snapshots/<rev>/` is a symlink to a file in `blobs/`. Do not call `Path.resolve()` on a path in a snapshot. The resolved file is `blobs/<hash>`. Then the root check, the `$ref` resolution and the file name check fail. `load_sidecar` and `resolve_sidecar_composition` use `lexical_path`. It makes a path absolute and does not follow a symlink. As an alternative, download the snapshot to a plain folder (`snapshot_download(local_dir=...)`). Do not test this only on Windows without developer mode. There Hugging Face copies the files and makes no symlinks, so the fault does not show. (skellytracker `skellytracker/core/model_spec/resolution.py` (`lexical_path`, `resolve_sidecar_composition`) and `skellytracker/core/model_spec/loader.py` (`load_sidecar`); skellytracker ADR-0016)
- A user model is a local folder of sidecars. The user adds the folder, and the catalog scans it as a root. A user can also give one sidecar and its ONNX files in one folder. The catalog scans that folder as a root that holds one sidecar. The ONNX files are next to their sidecar, with the names that `filename` gives. (skellytracker ADR-0016) (implementation stage)

## Authoring guidance

- The export root of each exporter has the role of `{sidecar_root}`.
  - Roboflow-Exporter writes `<exports>/detectors/object_detectors/rfdetr/rfdetr.yaml` and the ONNX files beside it. It writes the class-id fragment to `<exports>/detectors/shared/class_ids/coco91.yaml`. (Roboflow-Exporter [`rf_detr/sidecar.py:34-37`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L34-L37), [`rf_detr/sidecar.py:79-86`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L79-L86) and [`rf_detr/identity.py:98`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/identity.py#L98))
  - OpenMMLab-Exporter writes `detectors/keypoint_detectors/rtmw/wholebody133/` and `detectors/object_detectors/rtmdet-person/`. (OpenMMLab-Exporter [`tests/test_rtmw.py:78`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/tests/test_rtmw.py#L78); OpenMMLab-Exporter [`rtmdet_person/identity.py:26`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmdet_person/identity.py#L26))
  - Ultralytics-Exporter writes `object_detectors/yolo26/yolo26.yaml` and `keypoint_detectors/yolo26/body/yolo26-body.yaml`. For the id of YOLO26 pose, see [Identity](../common/identity.md#authoring-guidance). (Ultralytics-Exporter [`yolo_sidecar.py:103-107`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L103-L107))
  - Qualcomm-Exporter writes `object_detectors/mediapipe-person-detector/`. (Qualcomm-Exporter [`qai_catalog.py:35-42`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L35-L42))
- Name each ONNX file `{model_id}-{size}_b{batch}_{precision}.onnx`. For the batch `dynamic`, leave out the batch segment (skellytracker ADR-JAA4).
  - Examples: `rtmw-wholebody133-m_b3_fp32` and `rtmw-wholebody133-x-384_b1_fp16`. (OpenMMLab-Exporter [`tests/test_rtmw.py:79-80`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d9704753a22792c32a1d3018a0c9e9ea2d279d71/tests/test_rtmw.py#L79-L80))
  - Qualcomm-Exporter uses the size name `default` for its one-size family. (Qualcomm-Exporter [`qai_catalog.py:38-39`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_catalog.py#L38-L39))
- Each exporter finds its artifacts with a file name pattern, and it skips other files without an error.
  - Roboflow-Exporter matches `rfdetr-(nano|small|medium|large)_b[1-9][0-9]*_(fp32|fp16).onnx`. (Roboflow-Exporter [`pipeline/sidecar.py:38-41`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/pipeline/sidecar.py#L38-L41), [`pipeline/sidecar.py:86-92`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/pipeline/sidecar.py#L86-L92))
  - Qualcomm-Exporter matches `^<model_id>-default_b<N>_(fp32|fp16).onnx$`. (Qualcomm-Exporter [`qai_sidecar.py:38-59`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L38-L59))
  - Ultralytics-Exporter matches `{family}-{size}_b{batch}_{precision}.onnx`. (Ultralytics-Exporter [`yolo_sidecar.py:206-211`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L206-L211), [`yolo_sidecar.py:255-277`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L255-L277))
  - Each pattern needs a `_b` segment. Thus none of these exporters can list a `dynamic` batch file. (the sources above)
  - Roboflow-Exporter also rejects a graph whose file name differs from the name that it builds from the identity, the batch and the precision. (Roboflow-Exporter [`rf_detr/sidecar.py:125-132`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/rf_detr/sidecar.py#L125-L132))
- The YAML emitters differ.
  - OpenMMLab-Exporter calls `yaml.safe_dump` with `explicit_start=True` (a leading `---`), `sort_keys=False` and `width=120`. (OpenMMLab-Exporter [`pipeline/sidecar.py:80-82`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/0c7ec77068754d98a9583fa55e957134cb489aed/pipeline/sidecar.py#L80-L82))
  - Qualcomm-Exporter calls `yaml.dump` with a `SafeDumper` subclass and the same three settings. It adds `default_flow_style=None`, so a leaf mapping comes out as `{fp16: float32, fp32: float32}`. (Qualcomm-Exporter [`qai_sidecar.py:62-71`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L62-L71))
  - Roboflow-Exporter uses its own dumper. It writes block style for nested values and flow style for a list or a mapping of scalars. (Roboflow-Exporter [`rf_detr/sidecar.py:289-328`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L289-L328))
  - Write the value, for example `"2.0.0-alpha.1"`, in quotes. An unquoted value can load as a number, for example `2.0` loads as a float. `V-format.versioning-1` rejects a number ([Schema versioning](versioning.md#behaviour); [ADR-YA05](../../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). The OpenMMLab-Exporter rtmw writer writes the value in double quotes. (OpenMMLab-Exporter [`pipeline/sidecar.py:451-473`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/pipeline/sidecar.py#L451-L473); [`rtmw-wholebody133.yaml:2`](../examples/detectors/keypoint_detectors/rtmw/wholebody133/rtmw-wholebody133.yaml))
- Write a sidecar with both roles under `keypoint_detectors/` ([Storage layout](#storage-layout); `V-common.identity-9`).
  - A sidecar with both roles has the `keypoint` block ([Keypoint schema](../post/keypoint/schema.md#fields)). Thus it names a landmark schema of the registry (`V-post.keypoint.schema-10`), also when its keypoints are only a few points of an object. The row `landmark_schemas/` of the [Storage layout](#storage-layout) table gives the sidecar roots in which the registry reads a schema file. A detector that does not declare its points has the `role` `[object_detector]` and needs no landmark schema ([Identity](../common/identity.md#fields)).
  - The two one-stage pose exporters do this. Ultralytics-Exporter writes the YOLO26 pose sidecar (both roles) to `keypoint_detectors/yolo26/body/`. OpenMMLab-Exporter writes RTMO (both roles) under `keypoint_detectors/rtmo/`. (Ultralytics-Exporter [`yolo_sidecar.py:24-25`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L24-L25), [`yolo_sidecar.py:103-107`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L103-L107); OpenMMLab-Exporter [`rtmo/identity.py:26-27`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmo/identity.py#L26-L27))
- Write LF line endings. skellytracker ADR-0016 requires LF, and the [model addition workflow](../model-addition-workflow/validation-and-publishing.md#source-and-hashes) says that a CRLF file fails.
  - Ultralytics-Exporter and Qualcomm-Exporter write the sidecar with `Path.write_text`, which writes CRLF on Windows. Their generated sidecars have a CRLF at the end of every line. (Ultralytics-Exporter [`yolo_sidecar.py:632`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L632); Qualcomm-Exporter [`qai_sidecar.py:31-35`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L31-L35); local exports `yolo26.yaml` and `mediapipe-person-detector.yaml`, not in git)
  - OpenMMLab-Exporter and Roboflow-Exporter write through `atomic_write_text` with `newline="\n"`. (OpenMMLab-Exporter [`report_core/io.py:31`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/cce619dcfb8acae4ed66c59db935ac8cc0aa5b5b/report_core/io.py#L31); Roboflow-Exporter [`report_core/io.py:29`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/c64fd2a32a51e29cdbf9b1b31473c8e441839d07/report_core/io.py#L29))
