# 3DQA — Spec change: crop-only-group-of-a-landmark-schema

**Status:** absorbed into [`landmark-schema.md#landmark-schema`](../../post/keypoint/landmark-schema.md#landmark-schema), [`canonical-mapping.md#canonical-mapping`](../../post/keypoint/canonical-mapping.md#canonical-mapping), [`overlay.md#fields`](../../post/keypoint/overlay.md#fields), [`schema.md#keypoint-schema`](../../post/keypoint/schema.md#keypoint-schema), [`rules.md#rules`](../../model-addition-workflow/rules.md#rules), [`parity.md#parity`](../../model-addition-workflow/parity.md#parity), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Okay, yeah. So if it's follows the same kind of lines as the other Onyx models, where image in, stuff comes out, or key points come out, I think, yeah, it's a standard key points model, and I agree.", to the question "Accept the crop-points design: do you accept these four points? 1. A group of points is marked crop-only with a yes/no setting on the group. 2. Crop-only points are left out of what a pipeline delivers, while nodes inside the pipeline still see them. 3. No mapping to standard point names, and no node, may move a crop point into a group of real points. 4. A model with only crop points may have no skeleton."; PR: pending). Before that answer, on 2026-12-29, the user decided item 1 (user: "I agree with your option C that, yeah, this is a new crop type set of key points.", to the question "Do you agree that a model whose points only place the next crop may be described as a keypoint model, in a group named as a crop?"; the recommendation was to allow them as keypoint models "in a group that is named as a crop and not as a body part"). The session put three open points to the user: A, a score for each keypoint; B, the options of the smoothing node; C, whether crop points can be keypoints. Option C is this point. A session wrote items 2 to 10. [Notes at acceptance](#notes-at-acceptance) tells which words cover each item. [open-work.md](../open-work.md) lists the points to confirm.

## Decision

- Sections: `post.keypoint.landmark_schema`, with the new heading
  [Crop-only groups](../../post/keypoint/landmark-schema.md#crop-only-groups),
  `post.keypoint.canonical_mapping`, `post.keypoint.overlay` and `post.keypoint.schema`.
- Change: a group of a landmark schema can hold points that only place the crop of a later model.
  1. A model whose points only place the crop of the next model is a keypoint model. These
     points are keypoints in a group of a crop kind. The user decided this item.
  2. The key is `groups[].crop_only`, a boolean with the default `false`. The mark is for each
     group. One schema can have groups of landmarks and crop-only groups, and each group of a
     schema can be crop-only.
  3. The points of a crop-only group are positions that a pipeline uses to make the box of a
     later model. They are not landmarks of the subject. A host gives no such point in a
     delivered output or in a drawing.
  4. `V-post.keypoint.landmark_schema-2` allows the key. The new rule
     `V-post.keypoint.landmark_schema-4`: `crop_only` is a boolean. No rule limits the name of
     a crop-only group: each rule tests the mark. The section advises a name that tells what
     the crop is for.
  5. The new rule `V-post.keypoint.canonical_mapping-2`: a canonical mapping has no crop-only
     group as a key and no point of a crop-only group as a source. The canonical form has no
     point of a crop-only group: such a group does not pass through
     ([Canonical mapping](../../post/keypoint/canonical-mapping.md#behaviour) item 5).
  6. The overlay draws no point of a crop-only group, and no edge with such a point or with a
     derived point that has such a point as a source
     ([Overlay](../../post/keypoint/overlay.md#fields)).
  7. `keypoint.skeletons` can be an empty list. The sidecar then has no skeleton, and the
     overlay has no edge. `V-post.keypoint.schema-5` says that the key is a list and that the
     list can be empty. No file that was valid before changes: no rule refused the empty list.
  8. Workflow. The known case of [Rules](../../model-addition-workflow/rules.md#rules) tells
     how to describe such a model: `role: [keypoint_detector]`, with these points in a
     crop-only group. It was: such a model is a gap. `mapping-hints.md`, `parity.md` and
     `phase-1-intake.md` of that folder, row K11 of the intake template, the skill
     `author-sidecar` and the authoring guidance of
     [Identity](../../common/identity.md#authoring-guidance) follow it.
  9. The spec-defect item on the ROI refiner leaves `open-work.md` of this log: this change
     corrects it.
  10. `post.keypoint.schema` gets the validator case `an-empty-skeleton-list-is-valid`. The
      other three sections have no vector file: the conformance test
      `test_landmark_schemas.py` checks their rules.
- Target spec version: `2.0.0`. The pre-release value stays `2.0.0-alpha.2`.
- Models: the pose detector, the pose landmark model, the hand crop model and the face crop
  model of MediaPipe-Exporter need the change (Evidence). They join the
  [scope list](../../changelog.md#scope-of-this-revision). No example changes.
- This entry replaces the known case of skellytracker ADR-ESP4: an ROI refiner is a gap.
  Each other rule of that entry stays.

## Reason

- The first answer of the user (Status) covers item 1. It does not name a key, a rule or a
  host behaviour.
- The old known case had one reason: a host reads the outputs of a pose estimator as
  keypoints. The mark removes it. The tensor of such a model is a keypoint tensor, so no new
  role, output semantic or folder is necessary.
- The mark is for each group: one model can give landmarks and crop points in one output.
- A key, not a name: the pipeline spec gives the group of a schema with one group the id of
  its node ([Graph](../../../tracker-pipelines/graph.md#behaviour) item 7), so a name does not
  stay with the group. For the same reason, item 4 has no name rule: a rule on the name in the
  schema limits a name that no port shows.
- No rule names a model: the user requires generic features
  ([ADR-RRP1](RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).
- Item 5: a group that no region reads passes through the canonical form. A consumer then
  gets the crop points as landmarks.
- Item 7: without the empty list, the author of a sidecar with only crop-only groups must
  write an edge between two crop points.

## Evidence

- [Crop points of the MediaPipe models](../evidence/crop-points-of-the-mediapipe-models.md):
  the four models and their schemas, the sidecars with an empty skeleton list, the removed
  open-work item and the host check of the empty list.

## Alternatives rejected

- A role `roi_refiner`, or an output semantic for ROI points: a new role needs a decode, a
  folder and an id rule for a tensor that is a keypoint tensor.
- A mark on the schema: a model with landmarks and crop points in one output has one schema.
- A rule that a crop-only group does not have the name of a group of landmarks: see Reason.

## Notes at acceptance

- The first answer of the user covers item 1. The second answer covers these items, by the
  points of its question:
  - Point 1, a yes/no setting on the group: item 2, and the boolean rule of item 4.
  - Point 2, left out of what a pipeline delivers: the delivered output of item 3, and the
    canonical form of item 5.
  - Point 3, no mapping moves a crop point into a group of real points: the rule of item 5.
  - Point 4, no skeleton: item 7. The answer covers a model with only crop points. The rule
    allows the empty list for each sidecar, because no rule refused it before.
- These follow from the accepted points: the known case of item 8, which tells an author
  what item 1 decided; item 9; item 10; and the four models of the scope list, by the rule
  of that list.
- The words of the user do not confirm these. A session chose them:
  - The name `crop_only` of the key (item 2).
  - No rule limits the name of a crop-only group (item 4). The first question said "in a
    group named as a crop".
  - The overlay draws no point of a crop-only group (items 3 and 6). The question names
    only what a pipeline delivers.
  - The parity text of item 8: a crop point has per-point differences and no OKS, and the
    exporter compares the first later output when the upstream gives no value.
