---
id: post.keypoint.landmark_schema
title: Landmark schema
kind: schema
selectors:
  - role=keypoint_detector
implemented_by:
  validate: skellytracker/core/model_spec/landmark_schemas.py::check_landmark_schema
  load: skellytracker/core/model_spec/landmark_schemas.py::load_landmark_schema_registry  # load_sidecar takes the user root as an argument. Stage 1.6 gives it the user root of the catalog.
external_impl: []
tests: [skellytracker/tests/model_spec/test_loader.py]
vectors: null
status: {spec: draft, validate: implemented, load: implemented}
---

# Landmark schema

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A landmark schema names the points of one keypoint convention, in output order, and puts them in groups. One YAML file holds one schema. The registry is the set of these files. Each keypoint sidecar names one registered schema in `keypoint.landmark_schema` ([Keypoint schema](schema.md#fields)). A schema file can also hold the canonical mapping of the convention ([Canonical mapping](canonical-mapping.md#fields)) (skellytracker ADR-23F5).

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `name` | string | yes | The schema name, for example `COCO_WholeBody`. It is the file name without `.yaml`. It matches `^[A-Za-z][A-Za-z0-9_]*$`. |
| `source` | string | yes | The document that defines the convention: a URL with a commit, or a URL and the date that you read it. |
| `groups` | array[Group] | yes | The groups, in output order. |
| `groups[].name` | string | yes | The group name. It matches `^[a-z][a-z0-9_-]*$`, the name form of the pipeline spec. Use a shared group name when it fits: `body`, `feet`, `face`, `left_hand` or `right_hand`. The list is open. A group of face points has the name `face`. |
| `groups[].points` | array[string] | yes | The point names of the group, in output order. |
| `groups[].crop_only` | boolean | no | `true` makes the group a **crop-only group** ([Crop-only groups](#crop-only-groups)). Default: `false`. |
| `canonical_mapping` | object | no | The canonical mapping of the convention ([Canonical mapping](canonical-mapping.md#fields)). A schema of a face has none. A schema with only crop-only groups has none. |

The point names of a schema are the `points` of its groups, in the order of the groups. Group `k` holds the points from the sum of the counts of groups 0 to `k - 1`. The point names follow `V-post.keypoint.landmark_schema-3`. The field has the name `groups` because the overlay uses `parts` for another concept ([Overlay](overlay.md#fields)).

### Crop-only groups

The points of a crop-only group are positions that a pipeline uses to make the box of a later model. They are not landmarks of the subject. Some models give such points with their landmarks, and some models give only such points. Thus the mark is for each group: one schema can have groups of landmarks and crop-only groups, and each group of a schema can be crop-only. Give a crop-only group a name that tells what its crop is for, for example `hand_crop`. The model gives the points of a crop-only group as it gives each other keypoint: the sidecar has them in `keypoint.point_names`, and the host decodes and unprojects them. A sidecar whose schema has only crop-only groups can have an empty `keypoint.skeletons` ([Keypoint schema](schema.md#keypointskeletons)). A host gives no point of a crop-only group in a delivered output or in a drawing. A tap of a pipeline is a record of a port and holds it. The canonical form has no point of such a group ([Canonical mapping](canonical-mapping.md#behaviour) item 5), the overlay does not draw it ([Overlay](overlay.md#fields)), and no delivered output of a pipeline holds it ([Graph](../../../tracker-pipelines/graph.md#behaviour) item 7; [ADR-3DQA](../../decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)).

## Behaviour

1. **Registry folders.** The registry reads each file `*.yaml` in the branch `landmark_schemas/` of two sidecar roots: the package root and the user root of the catalog ([Storage layout](../../format/file-layout.md#storage-layout)). The registry reads no subfolder.
2. **Lookup.** A schema is found by its `name`. When the package root and the user root each have a file for a name, the registry uses the file of the user root. A user adds a file on top of the files of the package ([ADR-D1JC](../../decisions/entries/D1JC-a-user-landmark-schema-wins.md)). The two rules of item 3 then apply to the file of the user root, also for a sidecar of the package. A name that no file of the registry holds is an error. The error names the schema. A file that breaks a rule is an error only for the sidecars that name its schema. The error names the file and the rule. The registry does not use the file of the package in its place.
3. **Sidecar load.** The load of a keypoint sidecar finds the schema that `keypoint.landmark_schema` names, and checks `V-post.keypoint.schema-10` and `V-post.keypoint.schema-11` ([Keypoint schema](schema.md#validation-rules)). Thus the i-th keypoint of the model is in the group that holds the i-th point of the schema. The sidecar keeps `point_names` and `skeletons`.
4. **Canonical mappings.** The registry holds the canonical mappings. A sidecar has no canonical mapping ([Canonical mapping](canonical-mapping.md#behaviour)).
5. **New schemas.** A model with a convention that the registry does not hold brings a new schema file, with its canonical mapping, in its model PR ([Payload](../../model-addition-workflow/hand-over.md#payload)).

## Validation rules

### Schema file

- [ ] `V-post.keypoint.landmark_schema-1` A schema file must have the keys `name`, `source` and `groups`. It can have `canonical_mapping`. It must have no other key and must not repeat a key in a mapping. `name` must match `^[A-Za-z][A-Za-z0-9_]*$` and must equal the file name without `.yaml`. `source` must be a non-empty string.
- [ ] `V-post.keypoint.landmark_schema-2` `groups` must be a non-empty list. Each group must have the keys `name` and `points`. It can have `crop_only`. It must have no other key. Each group name must match `^[a-z][a-z0-9_-]*$` and must be unique in the file. `points` must be a non-empty list of strings.
- [ ] `V-post.keypoint.landmark_schema-3` Each point name must be unique in the file. It must not contain `/` or a whitespace character.
- [ ] `V-post.keypoint.landmark_schema-4` If `crop_only` is present, it must be a boolean. ([ADR-3DQA](../../decisions/entries/3DQA-crop-only-group-of-a-landmark-schema.md)).

See also [Canonical mapping](canonical-mapping.md#validation-rules) and [Keypoint schema](schema.md#validation-rules).

## Implementer guidance

- `model-sidecars/tests/conformance/test_landmark_schemas.py` checks each package file against `V-post.keypoint.landmark_schema-1` to `-4`, `V-post.keypoint.canonical_mapping-1` and `V-post.keypoint.canonical_mapping-2`, and each keypoint example against `V-post.keypoint.schema-10` and `-11`.

## Authoring guidance

- `COCO_WholeBody` follows the keypoint order of RTMW: 0-16 body, 17-22 feet, 23-90 face, 91-111 left hand and 112-132 right hand. Its groups are `body` (17), `feet` (6), `face` (68), `left_hand` (21) and `right_hand` (21), as `keypoints`, `foot_kpts`, `face_kpts`, `lefthand_kpts` and `righthand_kpts` of the COCO-WholeBody data format. The point names (`face-0`, `left_hand_root`, `left_thumb1`) are those of the exporter list, not of the data format. (OpenMMLab-Exporter [`rtmw/keypoints.py:12-146`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/keypoints.py#L12-L146); COCO-WholeBody [`data_format.md`](https://github.com/jin-s13/COCO-WholeBody/blob/adc36dab42cbd52480892ba608df85423324ca57/data_format.md))

## Examples

```yaml
name: COCO_WholeBody
source: https://github.com/jin-s13/COCO-WholeBody/blob/adc36dab42cbd52480892ba608df85423324ca57/data_format.md
groups:
  - name: body
    points: [nose, left_eye, right_eye]   # ... 17 points
  - name: feet
    points: [left_big_toe, left_small_toe, left_heel, right_big_toe, right_small_toe, right_heel]
  # face (68), left_hand (21), right_hand (21)
canonical_mapping:
  body:
    nose: nose
    left_big_toe: left_big_toe
    hips_center: [left_hip, right_hip]
```

The groups of a schema with a group of landmarks and a crop-only group:

```yaml
groups:
  - name: body
    points: [nose, left_eye_inner, left_eye]   # ... the landmarks
  - name: body_crop
    crop_only: true
    points: [crop_center, crop_scale]
```
