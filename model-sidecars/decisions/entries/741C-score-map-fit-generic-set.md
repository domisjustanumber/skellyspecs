# 741C — Spec change: score-map-fit-generic-set

**Status:** absorbed into [`score-map.md#fit-procedure`](../../post/keypoint/score-map.md#fit-procedure), [`score-map.md#fields`](../../post/keypoint/score-map.md#fields), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: "Yes to the clamp field, required fit record, and Qualcomm's switch", to a question on the clamp field, the required fit record and the switch of an exporter; OpenMMLab-Exporter proposed the change, and a session chose the text of the items; the words of the user cover item 4 and the first sentence of item 5). On 2026-12-26 the user accepted items 1 to 3, the rest of item 5 and items 6 and 7 (user: "Otherwise yes to R1-6", to the question "R5 - How RTMPose and RTMW scores are adjusted. You agreed that each model must record how its scores were adjusted to be comparable. The sessions chose which labelled photos to use for each set of points, and what to do with points that have no labels. For the 26-point RTMPose, the neck and hip have no labels, so their adjustment isn't measured. Do you accept that?"; the question lists this entry; PR: pending).

## Decision

- Section: `post.keypoint.score_map`, the headings Fields,
  [Fit procedure](../../post/keypoint/score-map.md#fit-procedure) and Validation rules.
- Change: the fit procedure applies to each landmark schema, and each size has a fit record.
  1. Step 1: the labelled set is a dataset of the landmark schema of the model, or a mapped
     dataset: a dataset of another schema with a mapping of one dataset point to one schema point.
     The set is the persons that the fit uses. It annotates a point when one or more of them
     have `v > 0` for it. A point that the set does not annotate, or that the mapping does not
     give, is an unannotated point. A dataset of each kind can have such points. The dataset must give a box, `area` and an integer `image_id` for each
     person, and OKS sigmas must exist for the schema of the model. Otherwise the writer stops.
     The sigmas are those published for the schema. When two published lists differ, the values
     of the evaluation tool of the dataset that defines the schema apply.
  2. Step 3: the annotated points of one validity flag are one part. The annotated points of one
     schema group with no flag are also one part. A part with a flag is labelled for a person
     only when the flag is true. A part with no flag is labelled only when one or more of its
     points have `v > 0`.
  3. Step 8: an unannotated point is in no fit set. It uses the pair of its group, or the size
     pair. A group that holds each point of the fit set of the size uses the size pair.
  4. `fit` is required in each `score_map`. It has the new required key `unannotated_points`: the
     names of the unannotated points, each name one time, or an empty list. `fit.dataset` names
     the dataset and, for a mapped dataset, the schema of the model.
  5. `V-post.keypoint.score_map-2` requires `fit`. `V-post.keypoint.score_map-5` gives the four
     keys of `fit`. New `V-post.keypoint.score_map-7`: each item of `unannotated_points` is a
     point name of the schema, one time, and not each point of the schema. New `-8`: a group has no pair
     in `groups` when each of its points is in the list, or when each point outside the group is
     in the list.
  6. Step 11: the writer gives the source of the sigmas, the flags and the mapping in row K12 of
     the intake.
  7. The recipe name stays `score-map-fit-v1` (Evidence).
  8. Spec-forced edit: the example `rtmw-wholebody133` gets `unannotated_points: []` in the `fit`
     of each size (`V-post.keypoint.score_map-5`; Evidence). The edit adds a value, which the
     change gives from the count of the Evidence. The user confirmed this edit on 2026-12-25.
     The next export copy of the example replaces it.
  9. Ten validator cases of the vector file get a `fit` record, and eight cases are new. No
     decode behaviour and no reference module changes.
- Target spec version: `2.0.0`. The format of `score_map.fit` changes. The pre-release value
  increases to `2.0.0-alpha.2` with the other changes of the branch
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).
- Models: RTMPose with `COCO17` and RTMPose with `Halpe26` need the change.
- Supersedes: none. [ADR-F067](F067-simcc-score-map.md) gave an optional `fit` with three keys.
  `fit` is now required and has four keys. Each other rule of that entry stays.

## Reason

- Steps 1 and 3 gave the labelled parts only for `COCO_WholeBody`. Thus a SimCC model of another
  schema could not follow the procedure. Row K12 is a `near-miss` in two intakes of
  OpenMMLab-Exporter, at commit `839a3fb9cf2179b8645a05ae1111d89b05411827` of its branch
  `dom/more-models` (secondary): `handover/model-rtmpose-coco17-body7@openmmlab-exporter/intake.md`
  and `handover/model-rtmpose-halpe26@openmmlab-exporter/intake.md`. The upstream mapping
  `coco_halpe26` gives 23 of the 26 points: not `head`, `neck` and `hip`
  ([L178-L179](https://github.com/open-mmlab/mmpose/blob/5408bc76f5b848cf925a0d1857899011d8c5b497/configs/body_2d_keypoint/rtmpose/body8/rtmpose-m_8xb512-700e_body8-halpe26-256x192.py#L178-L179),
  mmpose `v1.3.2`).
- Item 4 is a user decision of 2026-12-25: a validator must be able to check a sidecar. The
  first text of this entry put the unannotated points in the string `fit.dataset`, and no rule
  could check them.
- A position field does not show that a dataset annotates a point (Evidence, Halpe).
- A schema with one group gave a `groups` entry with the numbers of the size pair.

## Evidence

Python 3.13.18, standard library, one run of each script. The counts are exact.

- `scripts/741c_score_map_fit_set_persons.py` on COCO-WholeBody v1.0 val
  (`coco_wholebody_val_v1.0.json`, SHA-256
  `f8272e9c12f3a42457033ebc75da1167546edf1be5e2ffaf586d6ee97541ff6e`, the file of the fit of
  [ADR-F067](F067-simcc-score-map.md)): 6352 persons have `iscrowd` 0, a box with width `> 1` and
  height `> 1`, and one or more points with `v > 0` (3232 with an even `image_id`). 0 of them
  have no `body` point with `v > 0`. A validity flag is true with no point with `v > 0`, or
  false with such a point, for 0 persons. Thus the new step 3 gives the fit set of the old text,
  and the numbers of `rtmw-wholebody133` do not change.
- `scripts/741c_points_with_no_label.py` on the same file, with the five keypoint lists of a
  record: 11004 person records, 133 points, and each point has `v > 0` in 1849 or more records.
  Thus the list of the example is empty.
- The same script on the Halpe validation file (`halpe_val_v1.json`, SHA-256
  `334f780522edfe36f752ab2b8a0d26e47d3f24f63e93d1f34233cd70108f5503`): 11004 person records,
  136 points. The points 18 and 19 (`neck` and `hip` of `Halpe26`) have `v > 0` in 0 records.

## Alternatives rejected

- A sentence for each schema: each new schema then needs a spec change.
- A new recipe name `score-map-fit-v2`: not necessary, because the fit set of the landed example
  does not change.
- The unannotated points in the string `fit.dataset`, or an optional `fit`: no rule can check a
  sidecar then (item 4).

## Open work

[open-work.md](../open-work.md)
