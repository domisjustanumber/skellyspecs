# T862 — Spec change: keypoint-clamp

**Status:** proposed, 2026-12-25 (skellyspecs session; no issue).

## Decision

- Section: `post.keypoint.schema`: the field table of `keypoint.decode`, the heading
  [Decoded keypoints](../../post/keypoint/schema.md#decoded-keypoints) and the rules.
- Change: the new optional field `keypoint.decode.clamp_keypoints`.
  1. The field is a boolean. The default is `false`. New rule `V-post.keypoint.schema-12`: if
     the field is present, it must be a boolean.
  2. When the field is `true`, the host sets `x` of each keypoint to `[0, W]` and `y` to
     `[0, H]`. `W` and `H` are the width and the height of the source image. The bounds `0`, `W`
     and `H` are in the ranges.
  3. The clamp applies to each keypoint, with any score. It does not change the score, and it
     does not change `z`.
  4. Order: the decode, the unprojection, the clamp, the missing rule, the score map, then
     `derived_points`. The clamp changes positive infinity to the upper bound and negative
     infinity to `0`, so such a keypoint is not missing. NaN stays NaN, so the missing rule makes
     that keypoint missing.
  5. When the field is `false` or absent, the host does not change the coordinates.
     `object.decode.clamp_boxes` does not clamp a keypoint.
  6. Scope: the field applies with each decode method and each output form (`simcc`,
     `keypoint_coordinates`, `instance_keypoints`, `packed_keypoints`). The clamp reads only the
     unprojected position and the size of the source image. Thus one rule states it, and no rule
     must refuse the field for a decode. Only packed keypoints were measured.
  7. The two sentences of the missing rule name the clamp: "After the decode, the unprojection
     and the keypoint clamp" and "after the unprojection and the keypoint clamp". With the field
     `false`, the rule of [ADR-3H63](3H63-score-of-a-keypoint-with-no-score-source.md) does not
     change.
  8. The vector file of the section gets two validator cases and three numeric cases. The
     formula module `tools/vector_formulas/post_keypoint_schema.py` gets the clamp.
- Target spec version: `2.0.0`.
- Models: YOLO26 pose of Ultralytics-Exporter. It is in the
  [scope list](../../changelog.md#scope-of-this-revision). Its sidecar writes
  `clamp_keypoints: true`.
- Source: the user decided on 2026-12-25 that the spec gets the field, that it is off by default
  and on in the YOLO26 pose sidecar, and that a pipeline can change it. An entry of the pipeline
  log gives the pipeline param.
- Depends on: [ADR-3H63](3H63-score-of-a-keypoint-with-no-score-source.md), for the result of a
  NaN coordinate in item 4.
- Supersedes: none.

## Reason

- The upstream predictor of YOLO26 pose clamps each keypoint to the source image after the
  inverse of the letterbox. The spec had no field and no step for it: `clamp_boxes` clamps only
  the boxes. A host that follows the sidecar thus gave a different position for each keypoint
  that the model puts outside the image.
- A keypoint outside the image can be the better position for motion capture. Thus the field is
  off by default, and a pipeline can set it to `false` for a sidecar that has it `true`.

## Evidence

- ultralytics, commit `f6f72e65c430e546eda64f0ba02f9ebfeca89905` (8.4.234):
  [`ultralytics/models/yolo/pose/predict.py:62-64`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/models/yolo/pose/predict.py#L62-L64)
  calls `scale_coords` for the keypoints.
  [`ultralytics/utils/ops.py:839-845`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L839-L845)
  subtracts the pad, divides by the gain, then calls `clip_coords`.
  [`ultralytics/utils/ops.py:322-326`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L322-L326)
  clamps `x` to `[0, w]` and `y` to `[0, h]`. It does not read the third value, the score.
- The Ultralytics-Exporter session ran `scale_coords` of that release on a 640x427 image with
  the model input 640x640 (gain 1, pad `(0, 106)`). Model-input position, then result:
  `(-3, 106)` gives `(0, 0)`; `(640, 533)` gives `(640, 427)`; `(639.5, 532.5)` gives
  `(639.5, 426.5)`; `(700, 900)` gives `(640, 427)`; `(0, 105)` gives `(0, 0)`; `(NaN, NaN)`
  gives `(NaN, NaN)`; `(+inf, -inf)` gives `(640, 0)` (secondary: the run is not in a tracked
  script). The case `packed-row-clamp-true` holds these positions after the inverse.
- A run of that session with ultralytics 8.4.184 on one image: 6 of 34 keypoints were outside
  the image, with a largest difference of 25.3 px with no clamp and 0.0002 px with the clamp
  (secondary: the script is not committed).
- Parity: with the field `true`, the existing parity rules apply. A clamped coordinate is equal
  to the bound on the two sides. Each other coordinate keeps the normal limit. The workflow does
  not change.

## Consequences

- skellytracker, to do: the field in its keypoint decode model, the rule
  `V-post.keypoint.schema-12`, and one step after the unprojection and before `mark_missing`,
  for each decode. The five new cases have no `verified_against`.
- Ultralytics-Exporter writes `clamp_keypoints: true` in the YOLO26 pose sidecar. Each other
  sidecar does not change.
- No landed example changes, and no expected value of a landed vector changes.

## Alternatives rejected

- The field only for `packed_keypoints`: it needs a second rule that refuses the field for each
  other output form, and the clamp does not depend on the decode.
- `clamp_boxes` also clamps keypoints: its default is `true`, so each landed sidecar with both
  roles changes.
- The algorithm in `post.unprojection`: the missing rule gives the order of the steps after the
  unprojection, and it is in "Decoded keypoints".
- No field, and a recorded difference from the upstream: the sidecar then does not describe the
  upstream output.

## Before acceptance

- The user must accept or refuse the text. The user decided the field on 2026-12-25.
- Plan decision: the field applies with each decode method, not only with packed keypoints.
- Open question of the user: whether the YOLO26 pose pipeline of skellytracker sets the field to
  `false`.
