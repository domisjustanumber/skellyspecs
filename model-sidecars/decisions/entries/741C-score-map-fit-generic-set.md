# 741C — Spec change: score-map-fit-generic-set

**Status:** proposed, 2026-12-25 (OpenMMLab-Exporter; no issue).

## Decision

- Section: `post.keypoint.score_map`, the heading
  [Fit procedure](../../post/keypoint/score-map.md#fit-procedure).
- Change: the fit procedure applies to each landmark schema.
  1. Step 1: the labelled set is a dataset that annotates each point of the landmark schema of the
     model, or a mapped dataset. A mapped dataset is a dataset of another schema with a mapping of
     one dataset point to one schema point. A point that the dataset does not annotate, or that the
     mapping does not give, is an unannotated point. The dataset must give a box, `area` and an
     integer `image_id` for each person, and OKS sigmas must exist for the schema of the model.
     Otherwise the writer stops. A person is one annotation record with one box and one `area`.
     With no visibility field, each annotated point has `v > 0`. The sigmas are those of the source
     dataset of the schema of the model.
  2. Step 3: one rule replaces the sentence for `COCO_WholeBody`. The annotated points of one
     validity flag are one part. The annotated points of one schema group with no flag are also one
     part. A part with a flag is labelled for a person only when the flag is true. A part with no
     flag is labelled only when one or more of its points have `v > 0`. An annotated point with
     `v = 0` in a labelled part stays in the fit set.
  3. Step 8: an unannotated point is in no fit set. It uses the pair of its group, or the size pair.
  4. New step 11: the writer gives the source of the sigmas, the flags and the mapping in row K12
     of the intake. With a mapped dataset, the sidecar must have `fit`, and `fit.dataset` names the
     dataset, the schema and each unannotated point.
  5. The recipe name stays `score-map-fit-v1`: on the set of the landed example, the new rule gives
     the fit set of the old rule (Evidence).
  6. No key and no `V-` rule changes. A writer rule requires `fit` with a mapped dataset. No host
     behaviour, no vector and no reference module changes.
- Target spec version: `2.0.0`.
- Models: RTMPose with `COCO17` and RTMPose with `Halpe26` need the change. The numbers of
  `rtmw-wholebody133` stay valid.
- Supersedes: none. [ADR-F067](F067-simcc-score-map.md) gave an optional `fit` record. A writer
  rule now requires `fit` with a mapped dataset. Each other rule of that entry stays.

## Reason

`V-post.keypoint.score_map-1` requires a `score_map` in each size of a `simcc` model. Steps 1 and 3
gave the labelled parts only for `COCO_WholeBody`. Thus a SimCC model of another schema could not
follow the procedure. Row K12 is a `near-miss` in two intakes of OpenMMLab-Exporter, at commit
`839a3fb9cf2179b8645a05ae1111d89b05411827` of its branch `dom/more-models` (secondary):
`handover/model-rtmpose-coco17-body7@openmmlab-exporter/intake.md` and
`handover/model-rtmpose-halpe26@openmmlab-exporter/intake.md`. The second intake says that the
upstream configs use COCO-WholeBody v1.0 val for the test of the `Halpe26` models. The upstream
mapping `coco_halpe26` gives 23 of the 26 points: not `head`, `neck` and `hip`
([L178-L179](https://github.com/open-mmlab/mmpose/blob/5408bc76f5b848cf925a0d1857899011d8c5b497/configs/body_2d_keypoint/rtmpose/body8/rtmpose-m_8xb512-700e_body8-halpe26-256x192.py#L178-L179),
mmpose `v1.3.2`). The old text had no rule for such a set.

## Evidence

`scripts/741c_score_map_fit_set_persons.py` reads the labels of COCO-WholeBody v1.0 val
(`coco_wholebody_val_v1.0.json`, SHA-256
`f8272e9c12f3a42457033ebc75da1167546edf1be5e2ffaf586d6ee97541ff6e`, the file of the fit of
[ADR-F067](F067-simcc-score-map.md)). Python 3.13.18, standard library only, one run. The count is
exact, so it has no spread. Command:
`uv run python model-sidecars/decisions/scripts/741c_score_map_fit_set_persons.py <annotation file>`.

| Quantity | Count |
|---|---|
| Persons with `iscrowd` 0 and a box with width `> 1` and height `> 1` | 10777 |
| Of these, with one or more of the 133 points with `v > 0` | 6352 (3232 with an even `image_id`) |
| Of these, with `num_keypoints > 0` | 6352 (the same persons) |
| Persons of the 6352 with no `body` point with `v > 0` | 0, with each of the two readings |
| Persons where `num_keypoints` is not the number of `body` points with `v > 0` | 0 |
| `foot_valid`, `face_valid`, `lefthand_valid`, `righthand_valid` true | 2682, 2013, 1859, 2097 |
| A flag that is true with no point with `v > 0`, or false with such a point | 0 for each flag |

The old rule put the `body` points of each person in the fit set. The new rule puts them in the fit
set when one or more `body` points have `v > 0`. The two differ for 0 of the 6352 persons. The other
four parts keep their flags. Thus the fit set, the splits (3232 and 3120 persons) and the numbers of
`rtmw-wholebody133` do not change.

## Alternatives rejected

- A sentence for each schema: each new schema then needs a spec change.
- "A part with no flag is always labelled" (the old `body` rule for each part): in a dataset with no
  flags, each point of a part that has no labels for a person becomes a negative.
- No flags, only `v > 0`: equal on this set. A flag is the statement of the dataset, and another
  dataset can have a false flag with points.
- A new recipe name `score-map-fit-v2`: not necessary, because the count is 0.
- A new key of `fit` for the mapping or the sigmas: it changes the format and
  `V-post.keypoint.score_map-5`.

## Before acceptance

- The user must accept or refuse the change.
- Plan decision: with a mapped dataset, the procedure requires `fit`, and `fit.dataset` names the
  dataset, the schema and each unannotated point. No `V-` rule checks this.
- Plan decision: the source of the sigmas, the flags and the mapping is in row K12 of the intake,
  not in the sidecar.
- Plan decision: the recipe name stays `score-map-fit-v1` with a changed text. The equality is
  measured only on COCO-WholeBody v1.0 val. No landed sidecar uses another set.
- `exporter-guide/libraries/openmmlab.md` says that the fit needs a labelled validation set of
  `COCO_WholeBody`. This change does not edit the exporter guide.
