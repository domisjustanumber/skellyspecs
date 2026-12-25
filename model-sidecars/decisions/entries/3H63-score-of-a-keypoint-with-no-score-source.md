# 3H63 — Spec change: score-of-a-keypoint-with-no-score-source

**Status:** proposed, 2026-12-25 (skellyspecs session; no issue).

## Decision

- Section: `post.keypoint.schema`, the heading
  [Decoded keypoints](../../post/keypoint/schema.md#decoded-keypoints). The sections
  `post.keypoint.bottom_up`, `post.keypoint.decode.coordinate`, `post.keypoint.decode.simcc` and
  `post.keypoint.score_map` link to it.
- Change: the heading gives the score of a keypoint with no score source, and the missing rule
  gets one condition.
  1. A keypoint has a score source when its decode takes the score from the model output: the
     score of the `simcc` decode, the `score` value of an `instance_keypoints` tensor, or the
     `score` component of `packed_keypoints`.
  2. A keypoint of a `keypoint_coordinates` output has no score source. A keypoint of a
     `packed_keypoints` object with no `score` in its `components` has no score source.
  3. A keypoint with no score source has the score `1.0`.
  4. The missing rule: after the decode and the unprojection, a keypoint is missing when its
     score is `<= 0`, when its score is NaN, or when one or more of its coordinates are not
     finite. A coordinate is not finite when it is NaN, positive infinity or negative infinity.
     The coordinates are `x` and `y` after the unprojection and, for `keypoint.geometry: 3d`, `z`.
     The rule applies to each keypoint, with or without a score source.
  5. The order does not change: the decode, the unprojection, the missing rule, the score map,
     then `derived_points`. The score map gets the scores after the missing rule.
  6. Only "Decoded keypoints" states the two rules. The four other sections link to it.
  7. No key and no `V-` rule changes. The vector file of the section gets three numeric cases.
     Their producer is the new formula module `tools/vector_formulas/post_keypoint_schema.py`.
     No reference module changes: none has the coordinates of a keypoint and its score.
- Target spec version: `2.0.0`.
- Models: a palm detector that gives 7 points with no point score for each box needs items 2 and
  3, when its sidecar declares the points. It is not in the
  [scope list](../../changelog.md#scope-of-this-revision).
- Supersedes: none. Item 4 amends one sentence of skellytracker ADR-88WQ, item 6: "A decoded
  keypoint with score `<= 0` or NaN is missing: x and y are NaN and the score is 0." The new
  text adds the condition on the coordinates. Each other rule of that entry stays.

## Reason

- `V-post.keypoint.bottom_up-2` requires only `x` and `y` in `packed_keypoints.components`. The old
  text gave a score only to a `keypoint_coordinates` output. A packed keypoint with no `score`
  had no score. Thus the missing rule had no input for it.
- The old text gave the score NaN to a keypoint with a NaN coordinate, only for an output with
  no score. A keypoint with an infinite coordinate had no rule. A keypoint with a score source
  and a coordinate that is not finite stayed present, for example the packed values
  `x, y, score` = `NaN, 5, 0.9`.
- A finite test before the unprojection does not find each such keypoint: a large finite value
  can become infinite in the float32 inverse of the unprojection. The missing rule already runs
  after the unprojection.
- Three files stated the score in different words. `post.keypoint.bottom_up` said that the model
  activates each packed keypoint `score`. That is not true with no `score` component.

## Evidence

Parity: none. No expected value of a landed vector changes: the vectors of
`post.keypoint.decode.simcc` give the decode output before the missing rule, and the vectors of
`post.keypoint.score_map` have no coordinates. No landed sidecar has a keypoint with no score
source: `rtmw-wholebody133` uses `simcc`. For a `keypoint_coordinates` output, a keypoint with
finite coordinates or with a NaN coordinate keeps the result of the old text.

## Consequences

- skellytracker has the two rules at commit `788c8f10216d424cad14d4f3f36706ec4162f8f1` of its
  branch `dom/more-models` (secondary): `mark_missing` of
  `skellytracker/core/detectors/processing/post/keypoint_schema.py` has the condition on the
  coordinates, and `read_packed_keypoints` of
  `skellytracker/core/detectors/generic/object_detector.py` gives the score 1 to each packed
  keypoint with no `score` component.
- The three numeric cases have no `verified_against`. The suite of skellytracker runs two of
  them. It skips `packed-row-3d-with-no-score-component`, because the package reads no packed
  `z`. skellytracker, to do: remove that skip when the package reads a packed `z`.

## Alternatives rejected

- The finite test only for a keypoint with no score source, before the unprojection: see "Reason".
- One sentence in each decode section: the three texts differed before this change.
- A required `score` component: a model whose graph gives no keypoint score then cannot have a
  sidecar.
- The detection score of the row as the keypoint score: that is the score of the instance, not of
  a point.

## Before acceptance

- The user must accept or refuse the change.
- Scope: the scope list has no model that needs items 2 and 3, and the spec adds only the
  features that a model of that list needs. The user decides whether the palm detector joins the
  list with this change. Item 4 needs no model: it repairs the missing rule for each landed
  decode.
- Plan decision: `z` is one of the coordinates of the finite test of a 3D keypoint.
