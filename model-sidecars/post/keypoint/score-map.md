---
id: post.keypoint.score_map
title: Keypoint score map
kind: postprocessor
selectors:
  - keypoint.decode.method=simcc
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  decode: skellytracker/core/detectors/processing/post/keypoint_score_map.py::map_scores
external_impl: []
tests:
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_postprocess.py
  - skellytracker/tests/detectors/test_generic_detectors.py
vectors: vectors/post.keypoint.score_map.yaml
status: {spec: draft, validate: implemented, decode: implemented}
---

# Keypoint score map

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The score map changes the raw score of a SimCC keypoint to a normalised score in `[0, 1]`. The raw score has no fixed range, and its scale changes with the size of one family ([SimCC decode](decode-simcc.md#behaviour)). The map is a calibration of the weights of one size. Thus each size has its own map ([ADR-F067](../../decisions/entries/F067-simcc-score-map.md)).

## Fields

#### `sizes.<size>.score_map`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `sizes.<size>.score_map` | object | yes, in each size, when `keypoint.decode.method` is `simcc` (`V-post.keypoint.score_map-1`); not allowed otherwise (`V-post.keypoint.score_map-6`) | The map of the raw keypoint score of this size to `[0, 1]`. |
| `sizes.<size>.score_map.method` | enum | yes | `logistic`. |
| `sizes.<size>.score_map.a` | number | yes | The slope. A finite number `> 0`. |
| `sizes.<size>.score_map.b` | number | yes | The offset. A finite number. |
| `sizes.<size>.score_map.groups` | object | no | A pair for some groups of the landmark schema: `groups.<group>: {a, b}`. Each key is a group name of the schema that `keypoint.landmark_schema` names ([Landmark schema](landmark-schema.md#fields)). A keypoint of a group that is not in `groups` uses `a` and `b` of the size. |
| `sizes.<size>.score_map.fit` | object | yes | The record of the fit of the numbers: `dataset`, `split`, `recipe` and `unannotated_points` (`V-post.keypoint.score_map-5`). The host does not read it for the decode. A validator reads it ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)). |
| `sizes.<size>.score_map.fit.dataset` | string | yes | The labelled dataset of the fit, a non-empty string. For a mapped dataset, the value also names the landmark schema of the model, for example `COCO-WholeBody v1.0 mapped to Halpe26` ("Fit procedure", step 11). |
| `sizes.<size>.score_map.fit.split` | string | yes | The split of the dataset, a non-empty string. |
| `sizes.<size>.score_map.fit.recipe` | string | yes | The version of the fit procedure, a non-empty string, for example `score-map-fit-v1`. |
| `sizes.<size>.score_map.fit.unannotated_points` | array[string] | yes | The unannotated points of the labelled set ("Fit procedure", step 1). Each item is a point name of the landmark schema that `keypoint.landmark_schema` names. Each name is in the list one time. The list is empty when the set annotates each point of the schema (`V-post.keypoint.score_map-7`). |

Example (YAML excerpt of one size):

```yaml
sizes:
  m:
    input: {...}
    onnx: {...}
    score_map:
      method: logistic
      a: 8.1176
      b: -4.1208
      groups:
        face: {a: 11.74, b: -7.617}
      fit: {dataset: COCO-WholeBody v1.0, split: val, recipe: score-map-fit-v1, unannotated_points: []}
```

## Behaviour

```text
For each crop n and each keypoint k of a size with a score_map:
  raw    = the decode score of k (post.keypoint.decode.simcc), as float32
  g      = the landmark-schema group of k
  (a, b) = score_map.groups[g]          when groups has the key g
           (score_map.a, score_map.b)   otherwise
  missing = raw is NaN or raw <= 0      (the score conditions of "Decoded keypoints" in post.keypoint.schema)
  score  = 0                            when missing
           1 / (1 + exp(-(a * raw + b)))  otherwise, in float64, then stored as float32
```

- The map is the last step of the keypoint decode. It runs after the unprojection and after the missing rule. It does not change which keypoints are missing, and it does not change a position.
- The host keeps the raw score of each keypoint with the mapped score.
- The map is monotonic: `a > 0`, so a higher raw score gives a mapped score that is higher or equal.
- Range: the mapped score is in the closed range `[0, 1]`. The logistic function gives this range, so the host applies no clamp. In float32 a score can round to exactly `0.0` or `1.0`. Both values are valid.
- A missing keypoint has the score `0.0` exactly. The map does not run on it. This is the rule of [Decoded keypoints](schema.md#decoded-keypoints): a missing keypoint gets the score `0`. The rule does not change. The host gives the map the scores after the missing rule. Thus a keypoint that is missing for a coordinate that is not finite has the raw score `0` here, and it stays missing ([ADR-3H63](../../decisions/entries/3H63-score-of-a-keypoint-with-no-score-source.md)).
- NaN: a NaN raw score is missing, so its score is `0`. inf: `raw = +inf` gives `1`. `raw = -inf` is `<= 0`, so it is missing. Overflow: the host must compute the map without overflow, for example as `0.5 * (1 + tanh(z / 2))`, or with `z` limited before `exp`. A very large `z = a * raw + b` gives `1.0` and a very small `z` gives `0.0`, never NaN or inf, and never a value that depends on a floating-point warning. Tie: out of scope (the map has no comparison except `raw <= 0`). Empty input: a crop count of 0 gives an empty result.
- The score map of a size applies to each precision of that size. A writer must check that the pair of the fp32 artifact also serves the fp16 artifact ("Fit procedure", step 9).
- The mapped score estimates the probability that the keypoint is within the "correct" radius of the fit procedure (an OKS term `>= 0.5`). Two sidecars that use the same recipe give comparable scores.
- A threshold in a sidecar that reads a keypoint score reads the mapped score ([ADR-F067](../../decisions/entries/F067-simcc-score-map.md)).

### Fit procedure

A writer must make the numbers with this procedure. `fit.recipe` names its version. This text is version `score-map-fit-v1`. The procedure applies to each landmark schema ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)).

1. Data. Use a labelled validation set that the weights did not train on. A person is one annotation record with one box and one `area`. A record that gives two or more instances of the landmark schema is a gap. `v` is the visibility field of a point in a person record. `v > 0` means that the person has a position for the point. In a dataset with no visibility field, each point with a position field has `v > 0`. The set is the persons that the fit uses (the last sentence of this step). The set annotates a point when one or more persons of the set have `v > 0` for it. The dataset is a dataset of the landmark schema of the model, or a mapped dataset. A mapped dataset is a dataset of another landmark schema with a mapping. The mapping gives one dataset point for one point of the schema of the model. A writer must not use a mapping that computes a point from two or more dataset points, or that gives one dataset point for two points of the schema. A point of the schema that the set does not annotate, or that the mapping does not give, is an unannotated point. A dataset of each of the two kinds can have unannotated points. Each other point of the schema is an annotated point. A labelled keypoint is an annotated point with `v > 0`. The dataset must give a box, `area` and an integer `image_id` for each person, and OKS sigmas must exist for the landmark schema of the model. If one of these is missing, the writer must stop: this is a gap. A person with no `iscrowd` field has `iscrowd` 0. Use the OKS sigmas that are published for the landmark schema of the model (for example, for `COCO_WholeBody`: mmpose v1.3.2 `configs/_base_/datasets/coco_wholebody.py`, `sigmas`). Do not use the sigmas of a mapped dataset. When two published lists of sigmas for that schema differ, use the values of the evaluation tool of the dataset that defines the schema. Use each person with `iscrowd` 0, `v > 0` for one or more points of the schema of the model, and a box with width `> 1` and height `> 1`.
2. Crop. Use the ground-truth person box, the sidecar input path of the size (the resize, the normalization), the fp32 artifact, and the decode, the unprojection and the keypoint clamp of the sidecar ([Decoded keypoints](schema.md#decoded-keypoints)). Use no flip test.
3. Fit set. A validity flag is a field of a person record. It tells whether the labels of a set of dataset points are valid, for example `foot_valid` of COCO-WholeBody. A flag covers an annotated point when it covers the dataset point of that point. A part is a set of annotated points. The annotated points that one validity flag covers are one part. The annotated points of one group of the landmark schema that no validity flag covers are also one part. A part with a validity flag is labelled for a person only when the flag is true. A part with no validity flag is labelled for a person only when one or more of its points have `v > 0`. A keypoint is in the fit set for a person when its raw score is finite and `> 0`, it is an annotated point, and each part that holds it is labelled for the person. Thus a point that two flags cover needs each flag true.
4. Target. A point of the fit set is positive when its ground-truth visibility `v > 0` and its OKS term `exp(-d^2 / (2 * area * (2 * sigma_k)^2)) >= 0.5`. `d` is the distance in source pixels between the decoded point and the ground-truth point, and `area` is the annotation area. Each other point of the fit set is negative.
5. Split. The persons of the images with an even `image_id` are the fit split. The persons of the images with an odd `image_id` are the check split.
6. Fit. Fit `p = 1 / (1 + exp(-(a * raw + b)))` by maximum likelihood, with no regularisation, on the fit split: first on all points of the fit set (the size pair), then on each group (the group pairs). A writer can pool groups that are mirror images (for example `left_hand` and `right_hand`) and give the same pair to each. Round `a` and `b` to 4 decimal places.
7. ECE. Compute the expected calibration error on the check split with the rounded numbers: 15 bins of equal width on `[0, 1]`; the bin of `p` is `min(floor(15 * p), 14)`; `ECE = sum over the bins of (n_bin / n) * |mean(y) - mean(p)|`.
8. Groups. A group gets its own pair in `groups` when the ECE of the size pair on the check split of that group is `> 0.02`. A group with no fit-set point from the persons of the fit split, or with none from the persons of the check split, uses the size pair. A group that holds each point of the fit set of the size uses the size pair, for example the one group of a landmark schema: its fit gives the numbers of the size pair. An unannotated point is in the fit set of no person. It uses the pair of its group, or the size pair when its group has no pair ("Behaviour").
9. fp16. An execution provider (EP) is the part of ONNX Runtime that runs a graph on one kind of device. A GPU EP is an EP that runs the graph on a GPU. The host names some of its GPU EPs as deciding EPs: only a result on a deciding EP can stop a map or an fp16 file. The writer must do this step on each deciding EP ([ADR-S6PW](../../decisions/entries/S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md)). On one EP, run the fp32 artifact and the fp16 artifact on that EP, and apply the fp32 map to the raw scores of each. The check-split ECE of fp16 must be within 0.005 of the fp32 value, and the 99th percentile of `|p_fp16 - p_fp32|` over the points that are in the fit set of both must be `<= 0.02`. A size must meet the two limits on each deciding EP: the worst result of a deciding EP counts. If a size fails on one deciding EP, the writer must not publish the map for that size: the fit procedure has no second pair for a precision or for an EP. When the writer cannot run a deciding EP, the step has no result for that EP. No result is not a pass, and the writer must not record it as a pass. The writer can also do this step on a GPU EP that is not a deciding EP. That result is a record: it is valid only for the GPU of the run, and it does not stop the publication of a map.
10. Batch. A batch variant of an artifact needs no check: it is the same graph with a fixed batch axis ([Batch conversion](../../common/batch-conversion.md#behaviour)).
11. Record. This spec does not give the sigmas, the validity flags or the mapping. The writer must give the source of each in row K12 of the [model intake](../../templates/model-intake.md): a repository, a file and a commit, or a file and its SHA-256. The writer must also give there the two values of step 9 for each size and each deciding EP. For a deciding EP that the writer cannot run, the writer must give the EP and the reason. For a result on another GPU EP, the writer must give the two values with the EP, the model of the GPU, the version of its driver, and the versions of ONNX Runtime and of the EP. The writer must write `fit` in each size. `fit.dataset` must name the dataset and, for a mapped dataset, the landmark schema of the model, for example `COCO-WholeBody v1.0 mapped to Halpe26`. `fit.unannotated_points` must list each unannotated point, for a dataset of the schema of the model and for a mapped dataset, for example `[head, neck, hip]`. The list must be empty when there is no unannotated point. A reader of the sidecar thus knows which points had no check of their own.

## Validation rules

- [ ] `V-post.keypoint.score_map-1` When `keypoint.decode.method` is `simcc`, each size must have `score_map`.
- [ ] `V-post.keypoint.score_map-2` `score_map` must have `method`, `a`, `b` and `fit`, and can have `groups`. It must have no other key. `method` must be `logistic` ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)).
- [ ] `V-post.keypoint.score_map-3` `a` must be a finite number `> 0`. `b` must be a finite number. This applies to the size pair and to each pair in `groups`. A boolean is not a number.
- [ ] `V-post.keypoint.score_map-4` `groups` must be a non-empty mapping. Each key must be a group name of the landmark schema that `keypoint.landmark_schema` names. Each value must have exactly the keys `a` and `b`.
- [ ] `V-post.keypoint.score_map-5` `fit` must have exactly the keys `dataset`, `split`, `recipe` and `unannotated_points`. The values of `dataset`, `split` and `recipe` must each be a non-empty string. The value of `unannotated_points` must be a list ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)).
- [ ] `V-post.keypoint.score_map-6` A size must not have `score_map` unless `keypoint.decode.method` is `simcc`.
- [ ] `V-post.keypoint.score_map-7` Each item of `fit.unannotated_points` must be a point name of the landmark schema that `keypoint.landmark_schema` names. A name must not be in the list more than one time. The list must not hold each point name of the schema. An empty list is valid ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)).
- [ ] `V-post.keypoint.score_map-8` A group must not be a key of `groups` when each point of the group is in `fit.unannotated_points`. A group must not be a key of `groups` when each point of the landmark schema that is not in the group is in `fit.unannotated_points`. Thus a size of a landmark schema with one group must not have `groups` ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md)).

## Implementer guidance

- The landmark schema gives the group of each keypoint: the group `k` holds the points from the sum of the counts of groups 0 to `k - 1` ([Landmark schema](landmark-schema.md#fields)).
- Compute `1 / (1 + exp(-z))` in a form that does not overflow, for example `0.5 * (1 + tanh(z / 2))`.
- The names of the mapped score and of the raw score in the result of a pipeline are a matter of the pipeline spec ([Outputs](../../../tracker-pipelines/outputs.md)).
- skellytracker: `map_scores` of `skellytracker/core/detectors/processing/post/keypoint_score_map.py` is a port of the reference module. The generic keypoint detector maps the scores after `mark_missing` and before `derived_points`. `KeypointDetections.scores` holds the mapped scores, and `KeypointDetections.raw_scores` holds the decode scores, so that a parity test with mmpose reads `raw_scores`. `load_sidecar` gives the group of each keypoint from the landmark schema registry (`SidecarModel.point_groups`). A derived point takes its presence from the raw scores, because the mapped score of a present keypoint can be `0.0` in float32. ([`proposal.md`](../../proposals/simcc-score-map/proposal.md#6-skellytracker-implementation-proposal) of the proposal `simcc-score-map`, part 6 (secondary))

## Authoring guidance

- Count the person records with `v > 0` for each point before a fit. In the Halpe validation file, each of the 11004 person records has a position field for `neck` and `hip` of `Halpe26`, and no record has `v > 0` for them. The two points are thus unannotated points of a fit on that file ("Fit procedure", step 1). In COCO-WholeBody v1.0 val, each of the 133 points has `v > 0` in 1849 or more person records. ([ADR-741C](../../decisions/entries/741C-score-map-fit-generic-set.md), Evidence)
- `Halpe26` has two published lists of sigmas. They are equal for the points 0 to 16. The evaluation tool of Halpe gives `0.08` for the points 17 to 19 (`head`, `neck`, `hip`) and `0.089` for the six foot points 20 to 25: it writes each value times 10 and divides the array by 10. The `mmpose` config gives `0.026` for the points 17 and 18, `0.066` for the point 19 and `0.079` for the six foot points. Step 1 of the fit procedure takes the values of the evaluation tool. (HaoyiZhu/HalpeCOCOAPI [`PythonAPI/halpecocotools/cocoeval.py:245-250`](https://github.com/HaoyiZhu/HalpeCOCOAPI/blob/228f425466dc6b0700c86601f8e075c45bdd1ad4/PythonAPI/halpecocotools/cocoeval.py#L245-L250); open-mmlab/mmpose [`configs/_base_/datasets/halpe26.py:247-274`](https://github.com/open-mmlab/mmpose/blob/5408bc76f5b848cf925a0d1857899011d8c5b497/configs/_base_/datasets/halpe26.py#L247-L274))
- On COCO-WholeBody v1.0 val (6352 persons, ground-truth boxes, no flip test), the raw score with a 50 % chance to be a correct point is 0.51 to 0.53 at 256x192, 2.85 at l-384 and 5.20 at x-384. The check-split ECE of the RTMW sizes is 0.0063 to 0.0230 with one pair for each size and the group rule, and 0.126 to 0.184 with one pair for all five sizes. Each size passes the fp16 check. ([`evidence.md`](../../proposals/simcc-score-map/evidence.md) of the proposal `simcc-score-map` (secondary); OpenMMLab-Exporter `decisions/scripts/simcc_score_map_fit.py` at `3ca1a596ea71c0969fc8ea960f4c2a41a27777d6`)
- At l-384, the logistic map in `raw` does not fit the group `body` well: the check ECE is 0.048 with its own pair. A map in `ln(raw)` gives 0.029 there, and it is worse at 256x192. The spec keeps the logistic map in `raw`. ([`evidence.md`](../../proposals/simcc-score-map/evidence.md) (secondary))
- The fit uses ground-truth boxes. The crops of a person detector can give a score that is less well calibrated. ([`proposal.md`](../../proposals/simcc-score-map/proposal.md#27-known-limits-and-items-for-the-user) of the proposal `simcc-score-map`, part 2.7 (secondary))

## Examples

The example [`rtmw-wholebody133.yaml`](../../examples/detectors/keypoint_detectors/rtmw/wholebody133/rtmw-wholebody133.yaml) has a `score_map` in each of its three sizes, with pairs for some groups of `COCO_WholeBody` and a `fit` record with an empty `unannotated_points`.
