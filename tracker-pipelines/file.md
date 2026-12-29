---
id: pipeline.file
title: Pipeline file
kind: pipeline
vectors: null
status: {spec: draft}
---

# Pipeline file

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A pipeline file is one YAML file that gives one pipeline config. It names the nodes of the graph, the public outputs and the instrumentation. It refers to sidecars and never copies them. This section gives the top-level keys, the input forms, the key of a pipeline and the discovery of pipeline files (skellytracker ADR-7NY2 items 1 to 3; skellytracker ADR-V7GZ item 2).

## Fields

A **name** is a string that matches `^[a-z][a-z0-9_-]*$`.

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `schema_version` | string | yes | The pipeline spec version, in SemVer, in quotes, for example `"2.0.0-alpha.3"`. skellyspecs gives the version in [`formats.toml`](../formats.toml) ([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). The [changelog](changelog.md#revisions) gives the versions. |
| `pipeline_id` | name | yes | The id of the pipeline. The file name is `<pipeline_id>.pipeline.yaml`. |
| `name` | string | no | The name of the pipeline for people, on one line, for example `RF-DETR+RTMW`. A host shows it in a list of pipelines, and shows `pipeline_id` when it is empty. It is not a part of the key. Default: empty. |
| `source` | mapping | yes | Who made the file, as the sidecar [`source`](../model-sidecars/common/identity.md#fields): `{name, version}`, for example `{name: skellytracker, version: "2.0.0"}`. The key of the pipeline is `<pipeline_id>@<source.name>`. |
| `source.name` | string | yes | The name of the source. It matches `^[a-z0-9]+(-[a-z0-9]+)*$`, as `source.name` of a sidecar. |
| `source.version` | string | yes | The version of the file. The catalog compares versions in PEP 440 order. |
| `description` | string | no | Text for people about the pipeline. It can have more than one line. Default: empty (skellytracker ADR-2RWC). |
| `nodes` | array | yes | The nodes of the graph, in any order. [Graph](graph.md) gives the node fields. |
| `outputs` | mapping | yes | The delivered outputs: one key or more of `wholebody`, `holistic`, `hands` and `boxes`, each to a port. [Outputs](outputs.md) gives the fields (skellytracker ADR-9HTX item 14). |
| `instrumentation` | mapping | no | The keys `timing_spans` ([Timing](timing.md); skellytracker ADR-9PDQ item 3) and `taps` ([Taps](taps.md)). Default: no timing span and no tap. |

## Behaviour

1. **Fixed at start.** A pipeline is fixed when its run starts. A run takes no overrides of the config. To change a pipeline, load the config, change it and give the changed config to the run. During a run, `PipelineRun.set_params` can change only the params marked `yes` in the column "Set during run" ([Running](running.md#behaviour) item 11; skellytracker ADR-7NY2 item 1; skellytracker ADR-N5BM).
2. **Input forms.** A host accepts a YAML file, a JSON file or a mapping that holds the same keys. A YAML loader must use a safe load (`yaml.safe_load` or an equivalent loader that makes only plain data). It must refuse a duplicate key, as the sidecar loader does (skellytracker ADR-7NY2 item 2; skellytracker ADR-88WQ item 6).
3. **Strict.** An unknown key is an error at each level of the config, also in `params` (skellytracker ADR-7NY2 items 2 and 11).
4. **No code.** A pipeline file runs no user code. The node types are a closed set. A new node type is a spec change (skellytracker ADR-7NY2 item 6; skellytracker ADR-AD33).
5. **Sidecar references.** An `onnx_model` node refers to its model by `key` and `sidecar_sha256`. A config never copies the content of a sidecar (skellytracker ADR-7NY2 item 3). The [`onnx_model` node](nodes/onnx_model.md) section gives these params.
6. **Key.** The key of a pipeline is `<pipeline_id>@<source.name>`. The catalog key rules of the sidecar spec apply ([Identity](../model-sidecars/common/identity.md#implementer-guidance); skellytracker ADR-88WQ item 7):
   - A pipeline file has the channel of its root ([Sidecar roots](../model-sidecars/format/file-layout.md#sidecar-roots)). Steps 2 and 3 of [Selection](../model-sidecars/format/file-layout.md#selection) select one file for a key: a pin `<pipeline_id>@<source.name>==<version>` selects that version in each channel; without a pin, the newest `source.version` of the channels `builtin` and `prod` wins, in PEP 440 order ([ADR-5HS0](../decisions/entries/5HS0-channels-and-sidecar-selection.md); skellytracker ADR-T0C1 items 6 and 8).
   - The name `skellytracker` is reserved for the package root. In another root, a pipeline file with `source.name: skellytracker` is unavailable.
   - When the same key and the same version are in two files, a list of the pipelines shows both files. A load by that key is then an error that names both paths (skellytracker ADR-V7GZ item 2).
   - A load by path always works.
7. **Discovery.** A host finds the pipeline files that match `*.pipeline.yaml` in these roots (skellytracker ADR-7NY2 item 2):
   - the package root `core/model_zoo/pipelines/`;
   - `<user root>/pipelines/`. The user root is the user root of the sidecar catalog ([File layout](../model-sidecars/format/file-layout.md#implementer-guidance); skellytracker ADR-0XW9 item 6);
   - `pipelines/` of each other sidecar root ([Sidecar roots](../model-sidecars/format/file-layout.md#sidecar-roots); skellytracker ADR-T0C1 item 8).

   In each root, the folder `pipelines/` is beside the folder `detectors/` of the sidecar [storage layout](../model-sidecars/format/file-layout.md#storage-layout). The sidecar discovery never takes a pipeline file, because a pipeline file has no `model_id` ([Discovery](../model-sidecars/format/file-layout.md#discovery)).
8. **Export.** An export writes the config in one of two forms (skellytracker ADR-7NY2 item 3):
   - as written: only the keys and the params that the config gives;
   - resolved: each param of each node, with its default when the config does not give it. A param that does not apply is absent, for example `size` of a `mediapipe_tasks` node with the variant `hand`. The param `keypoint_decode` of an `onnx_model` node is absent when it is empty, and the param `side_from_class` of that node is absent when the config does not give it. The param `count` of a `flag_when` node is absent when the mode is not `count_below`. The params `filter.derivative_from`, `filter.speed_unit` and `filter_z` of a `smooth_keypoints` node are absent when they have their defaults `estimate`, `px` and `false`. Thus the `pipeline_sha256` and the `upstream_sha256` of a pipeline that gives none of these params are those of the same pipeline before the params ([Timing](timing.md#behaviour) item 5; [ADR-S1BF](decisions/entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md); [ADR-7HRC](decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md); [ADR-1T1X](decisions/entries/1T1X-flag-when-count-below.md); [ADR-Z1QA](decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).

   A host loads each form. The resolved form of a config that was loaded from a resolved form is that same form ([ADR-1YZ5](decisions/entries/1YZ5-the-resolved-export-of-a-pipeline-loads-again.md)).
9. **Versions.** A host loads only the `schema_version` values that it implements, and it rejects a pipeline file with another value. The error names the version. Each pipeline file has one reading: the current text of this spec. A host does not implement a value when a rule or the meaning of a field changed after that value. These are the rules of a sidecar ([Schema versioning](../model-sidecars/format/versioning.md#semantics); [ADR-2T62](../decisions/entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md)).

## Validation rules

- [ ] `V-pipeline.file-1` `schema_version` must be a SemVer string. It must be a version heading of [`changelog.md`](changelog.md#revisions) or a pre-release that the changelog records. Until 2.0.0 is released, only the recorded pre-releases of 2.0.0 are valid.
- [ ] `V-pipeline.file-2` `pipeline_id` must be a name. `source` must have exactly the keys `name` and `version`. `source.name` must match `^[a-z0-9]+(-[a-z0-9]+)*$`, and `source.version` must be a non-empty string. The name of a pipeline file must be `<pipeline_id>.pipeline.yaml`.
- [ ] `V-pipeline.file-3` The config must have no unknown key at any level.
- [ ] `V-pipeline.file-4` The config must have `schema_version`, `pipeline_id`, `source`, `nodes` with at least one node, and `outputs` with at least one entry.
- [ ] `V-pipeline.file-5` A YAML pipeline file must have no duplicate key in a mapping.
- [ ] `V-pipeline.file-6` A host must reject a pipeline file with a `schema_version` that it does not implement, with an error that names the version. A host must not implement a value when a rule or the meaning of a field changed after that value ([ADR-2T62](../decisions/entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md)).

## Implementer guidance

- The reference model `PipelineConfig` in [`reference/pipeline_config.py`](reference/pipeline_config.py) checks the SemVer form of `V-pipeline.file-1`, the patterns and the keys of `V-pipeline.file-2`, `V-pipeline.file-3` (`extra="forbid"`) and `V-pipeline.file-4`. It does not check the changelog versions, the file name or duplicate keys. The host does these checks at load. (skellytracker `tracker-pipelines/reference/pipeline_config.py`)
- `tools/make_pipeline_schema.py` makes `pipeline.schema.json` from `PipelineConfig` (skellytracker ADR-3SF2 item 3).

## Authoring guidance

- Write only the params that you change. The defaults of an `onnx_model` node come from the `object.decode` fields of its sidecar. The node sections give the defaults of the other node types (skellytracker ADR-7NY2 item 11).
- A shipped or an exported file must give `sidecar_sha256` for each `onnx_model` node (skellytracker ADR-7NY2 item 10). The hand-written [examples](examples/) do not give it.
- Give a short `name`: the models of the pipeline, for example `YOLOX+RTMW`. Do not put the source, the version or the word "experimental" in it. A host shows these facts from the file and its channel.
- Write the text for people in the `description` of the pipeline and of each node, not in a YAML comment. An editor that saves the file drops the comments. The built-ins and the examples have no comment (skellytracker ADR-2RWC).

## Examples

```yaml
schema_version: "2.0.0-alpha.3"
pipeline_id: mediapipe-holistic-tasks
name: MediaPipe Holistic
source: {name: skellytracker, version: "2.0.0"}
description: MediaPipe Holistic, one Tasks landmarker on the full frame.
nodes:
  - id: holistic
    type: mediapipe_tasks
    inputs: {image: frame.image}
    params: {variant: holistic}
outputs:
  holistic: holistic.keypoints
```

The [examples](examples/) folder holds the full examples.
