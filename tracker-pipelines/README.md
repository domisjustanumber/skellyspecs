# Pipeline Specification

## Overview

A **pipeline** is one YAML file that connects models and glue steps into a graph. Each node of the graph is one ONNX model, one MediaPipe Tasks landmarker or one glue node. The edges are the ports. The file names the delivered outputs, the timing spans and the taps. A run takes the file and frames of one or more cameras, and gives the outputs of each camera. The pipeline spec never defines model processing. The preprocessing, the inference and the postprocessing of a model are in the [sidecar spec](../model-sidecars/README.md). A change of model processing is a sidecar proposal (skellytracker ADR-7NY2; skellytracker ADR-3SF2).

This document is the one entry point of the pipeline spec.

Also: [Changelog](changelog.md), [examples](examples/) and the [decision log](decisions/README.md) of this module.

## Status

The pipeline spec is a draft. Each section is `draft`. skellyspecs gives the `schema_version` of a pipeline file in [`formats.toml`](../formats.toml) ([ADR-YA05](../decisions/entries/YA05-skellyspecs-owns-each-file-format-version.md)). It does not follow the skellytracker version. A pipeline file writes `"2.0.0-alpha.3"`. The open target is `2.0.0` ([Changelog](changelog.md#revisions)).

## Reading order

1. [Pipeline file](file.md): the top-level keys, the input forms, the key and the discovery.
2. [Graph](graph.md): the nodes, the ports, the box type, the empty values, the point names and the instance rows.
3. [Outputs](outputs.md): the `outputs` block with its keys `wholebody`, `holistic`, `hands` and `boxes`, the delivered values, the result of each camera and the output schema.
4. The node sections in [`nodes/`](#section-map): the params and the ports of each node type.
5. [Running](running.md): the running modes, the batch, the warnings and the start checks.
6. [Timing](timing.md) and [Taps](taps.md): the instrumentation.
7. The [examples](examples/).
8. [Pipeline contributions](contributions.md): how to send a pipeline file or a node change.

## Conventions

- "must" marks a requirement.
- "must not" marks a prohibition.
- "can" marks a permitted option.
- A rule ID `V-<section-id>-<n>` names one checklist rule. Each rule is in the section of the thing that it constrains (skellytracker ADR-3SF2 item 2).
- The section ID is the `id` in the front matter of a section file.
- The headings Fields, Behaviour and Validation rules of a section are normative. The headings Implementer guidance, Authoring guidance and Examples are informative.
- The CLI and the Python API are not spec sections.

## Section status

The field `status.spec` in the front matter of a section file gives the status of the section: `stable` or `draft`. The front matter is the authority.

1. Each section starts as `draft`. A `draft` section is normative.
2. The first body line of a `draft` section, after its title, is the banner "This section is a draft. ...". A `stable` section has no banner.
3. A `draft` section becomes `stable` when all of these conditions are true:
   - An example uses the section.
   - Vectors or a named test cover each algorithm of the section (skellytracker ADR-3SF2 item 4).
   - A decision entry exists for the section.
   - The user approves the change.
4. The change to `stable` is a content change. It changes `status.spec`, removes the banner and adds a row to the [summary of changes](changelog.md#summary-of-changes).

## Section map

### Pipeline

| Section ID | File | Kind |
|------------|------|------|
| `pipeline.file` | [file.md](file.md) | pipeline |
| `pipeline.graph` | [graph.md](graph.md) | pipeline |
| `pipeline.outputs` | [outputs.md](outputs.md) | pipeline |
| `pipeline.running` | [running.md](running.md) | pipeline |
| `pipeline.timing` | [timing.md](timing.md) | pipeline |
| `pipeline.taps` | [taps.md](taps.md) | pipeline |

### Nodes

The node types are a closed set. A new node type is a spec change (skellytracker ADR-7NY2 item 6).

| Section ID | File | Kind |
|------------|------|------|
| `node.onnx_model` | [nodes/onnx_model.md](nodes/onnx_model.md) | node |
| `node.mediapipe_tasks` | [nodes/mediapipe_tasks.md](nodes/mediapipe_tasks.md) | node |
| `node.boxes_from_points` | [nodes/boxes_from_points.md](nodes/boxes_from_points.md) | node |
| `node.hold_boxes` | [nodes/hold_boxes.md](nodes/hold_boxes.md) | node |
| `node.gate` | [nodes/gate.md](nodes/gate.md) | node |
| `node.first_of` | [nodes/first_of.md](nodes/first_of.md) | node |
| `node.union_boxes` | [nodes/union_boxes.md](nodes/union_boxes.md) | node |
| `node.unique_keypoints` | [nodes/unique_keypoints.md](nodes/unique_keypoints.md) | node |
| `node.assign_keypoints` | [nodes/assign_keypoints.md](nodes/assign_keypoints.md) | node |
| `node.associate` | [nodes/associate.md](nodes/associate.md) | node |
| `node.merge` | [nodes/merge.md](nodes/merge.md) | node |
| `node.flag_when` | [nodes/flag_when.md](nodes/flag_when.md) | node |
| `node.smooth_keypoint_scores` | [nodes/smooth_keypoint_scores.md](nodes/smooth_keypoint_scores.md) | node |
| `node.smooth_keypoints` | [nodes/smooth_keypoints.md](nodes/smooth_keypoints.md) | node |
| `node.smooth_boxes` | [nodes/smooth_boxes.md](nodes/smooth_boxes.md) | node |
| `node.redetect_trigger` | [nodes/redetect_trigger.md](nodes/redetect_trigger.md) | node |

## Generated files

Do not edit these files by hand. `tools/make_pipeline_schema.py` makes them from the reference model [`reference/pipeline_config.py`](reference/pipeline_config.py) (skellytracker ADR-3SF2 item 3):

- `pipeline.schema.json`: the JSON Schema of a pipeline file. It is descriptive. The `V-` rules hold the checks that a schema cannot hold.
- The params table and the ports table of each node section, between the `node-table` markers.

## Terms

| Term | Meaning |
|------|---------|
| node | One step of the graph, with an `id`, a `type`, named `inputs` and `params`. |
| port | A named input or output of a node, with a port type. A reference to an output port is `<node>.<port>`. |
| inference node | A node of the type `onnx_model` or `mediapipe_tasks` (skellytracker ADR-9PDQ item 1). |
| glue node | A node of a type that the pipeline spec defines and that runs no model: `boxes_from_points`, `hold_boxes`, `gate`, `first_of`, `union_boxes`, `unique_keypoints`, `assign_keypoints`, `associate`, `merge`, `flag_when`, `smooth_keypoint_scores`, `smooth_keypoints`, `smooth_boxes` and `redetect_trigger`. |
| box | A region of the source image: `(cx, cy, w, h, rotation)` in source-image pixels, with `rotation` in radians, clockwise, in `[-π, π)`. A detector box has rotation 0. The sidecar crop takes a box as its ROI ([Graph](graph.md#behaviour) item 3). |
| instance row | One row of a `boxes` or `keypoints` value: one instance, present or padding ([Graph](graph.md#behaviour) item 8). |
| instance source | The node that makes the instance rows of a value: an object detector, a one-stage model, a `mediapipe_tasks` node or a `union_boxes` node. For a value of an earlier frame at `I` > 1, it is the id of that node with one `@prev` for each frame back, for example `roi@prev` ([Graph](graph.md#behaviour) item 8). |
| point name | `<group>/<point>`, for example `body/left_wrist` ([Graph](graph.md#behaviour) item 7). |
| group | A named run of points of a `keypoints` port, with the name of its landmark schema ([Graph](graph.md#behaviour) item 7; [Outputs](outputs.md#fields)). |
| crop-only group | A group whose points only place the box of a later model. They are not landmarks of the subject, and no delivered output holds them ([Graph](graph.md#behaviour) item 7; [Outputs](outputs.md#behaviour) item 12). |
| score | The confidence of a point or a box: for a point, the score of the sidecar after its [score map](../model-sidecars/post/keypoint/score-map.md#behaviour) when the sidecar has one, else the decoded score of the sidecar, or the landmark visibility of MediaPipe, or the blended score after a `smooth_keypoint_scores` node; for a box, the decoded score of the sidecar. The `raw_score` of a point is its score before the score map ([Outputs](outputs.md#fields); skellytracker ADR-PX6Z). A threshold on a score is `>= 0` and has no upper bound (skellytracker ADR-88WQ item 6). |
| frame | The reserved source of the graph. Its port `frame.image` is the camera frame of the call, and the only image of the graph. |
| stateful pipeline | A pipeline with an `@prev` input, or with a temporal node upstream of an `onnx_model` node ([Running](running.md#behaviour) item 5). |

The pipeline spec and the sidecar spec use one letter key (skellytracker ADR-88WQ item 5). The sidecar spec defines the letters: [Detection output semantics](../model-sidecars/post/object/outputs.md#detection-output-semantics) and the [shape key](../model-sidecars/post/keypoint/schema.md#shape-key) of the keypoint schema.

| Letter | Meaning |
|--------|---------|
| `B` | The batch. |
| `Q` | The rows of a model output tensor. |
| `I` | The instance rows of a port value. |
| `P` | The points of a keypoint set. |
| `C` | The classes. |

The words `cov` and `noise` name the Kalman covariance and the process noise of [Smooth keypoints](nodes/smooth_keypoints.md#behaviour), so they do not take a letter of the key.

## Validation index

A pipeline file and its run are valid when all of the following rules hold.

- [Pipeline file](file.md#validation-rules): `V-pipeline.file-1` to `V-pipeline.file-6`
- [Graph](graph.md#validation-rules): `V-pipeline.graph-1` to `V-pipeline.graph-12`
- [Outputs](outputs.md#validation-rules): `V-pipeline.outputs-1`, `V-pipeline.outputs-2`, `V-pipeline.outputs-4`, `V-pipeline.outputs-5`. The rule `V-pipeline.outputs-3` is removed, and its ID is not used again.
- [Running](running.md#validation-rules): `V-pipeline.running-1` to `V-pipeline.running-13`
- [Timing](timing.md#validation-rules): `V-pipeline.timing-1`
- [Taps](taps.md#validation-rules): `V-pipeline.taps-1` to `V-pipeline.taps-7`
- [ONNX model node](nodes/onnx_model.md#validation-rules): `V-node.onnx_model-1` to `V-node.onnx_model-8`
- [MediaPipe Tasks node](nodes/mediapipe_tasks.md#validation-rules): `V-node.mediapipe_tasks-1` to `V-node.mediapipe_tasks-3`
- [Boxes from points node](nodes/boxes_from_points.md#validation-rules): `V-node.boxes_from_points-1` to `V-node.boxes_from_points-8`
- [Hold boxes node](nodes/hold_boxes.md#validation-rules): `V-node.hold_boxes-1` to `V-node.hold_boxes-3`
- [Gate node](nodes/gate.md#validation-rules): `V-node.gate-1` to `V-node.gate-5`
- [First-of node](nodes/first_of.md#validation-rules): `V-node.first_of-1`, `V-node.first_of-2`
- [Union-boxes node](nodes/union_boxes.md#validation-rules): `V-node.union_boxes-1`
- [Unique-keypoints node](nodes/unique_keypoints.md#validation-rules): `V-node.unique_keypoints-1`, `V-node.unique_keypoints-2`
- [Assign keypoints node](nodes/assign_keypoints.md#validation-rules): `V-node.assign_keypoints-1` to `V-node.assign_keypoints-5`. They are the rules `V-node.merge-1` to `V-node.merge-5` of the first form, with no change.
- [Associate node](nodes/associate.md#validation-rules): `V-node.associate-1` to `V-node.associate-3`
- [Merge node](nodes/merge.md#validation-rules): `V-node.merge-6` to `V-node.merge-10`. The IDs `V-node.merge-1` to `V-node.merge-5` are not used again.
- [Flag-when node](nodes/flag_when.md#validation-rules): `V-node.flag_when-1`, `V-node.flag_when-2`
- The node type `concat` and its rules `V-node.concat-1` to `V-node.concat-3` are removed. The IDs are not used again.
- [Smooth keypoint scores node](nodes/smooth_keypoint_scores.md#validation-rules): no rule.
- [Smooth keypoints node](nodes/smooth_keypoints.md#validation-rules): `V-node.smooth_keypoints-3` to `V-node.smooth_keypoints-6`. The rules `V-node.smooth_keypoints-1` and `V-node.smooth_keypoints-2` are removed, and their IDs are not used again.
- [Smooth boxes node](nodes/smooth_boxes.md#validation-rules): no rule. The rule `V-node.smooth_boxes-1` is removed, and its ID is not used again.
- [Redetect trigger node](nodes/redetect_trigger.md#validation-rules): `V-node.redetect_trigger-2`. The rule `V-node.redetect_trigger-1` is removed, and its ID is not used again.
