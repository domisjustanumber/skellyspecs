# 4DET — Spec change: score-component-of-a-keypoint-coordinates-output

**Status:** absorbed into [`schema.md#outputs-keypoint`](../../post/keypoint/schema.md#outputs-keypoint), [`schema.md#decoded-keypoints`](../../post/keypoint/schema.md#decoded-keypoints), [`decode-coordinate.md#behaviour`](../../post/keypoint/decode-coordinate.md#behaviour), [`decode-coordinate.md#validation-rules`](../../post/keypoint/decode-coordinate.md#validation-rules), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Q103, yes. Q104, yes. Q105, yes. Q106, yes. Explain 107 further. Now you know these answers.", to the question Q103 "Should a model's point output be allowed to carry a score column next to x, y and depth, declared with a setting the spec already has?", with the recommendation "Yes, as a score column on the existing point output."; PR: pending). Q104 to Q106 are questions on a node of the pipeline spec, and this entry decides nothing of them. A session wrote the entry on 2026-12-29. [Notes at acceptance](#notes-at-acceptance) tells which items the answer covers. [open-work.md](../open-work.md) lists the points to confirm.

## Decision

- Sections: `post.keypoint.decode.coordinate` and `post.keypoint.schema`.
- Change: a `keypoint_coordinates` output can hold a score for each keypoint.
  1. An output with `semantic: keypoint_coordinates` gets the optional key `components`
     ([`outputs` (keypoint)](../../post/keypoint/schema.md#outputs-keypoint)). It gives the
     order of the values of each keypoint on the last axis, from `x`, `y`, `z` and `score`.
     `packed_keypoints.components` has the same name and the same values.
  2. The shape of the single-person form is then `(B, P, len(components))`. With no
     `components`, the output reads as before: `x, y`, or `x, y, z` for
     `keypoint.geometry: 3d`.
  3. With `score` in `components`, a keypoint has a score source: the score of its decode is
     that value. The value is in `[0, 1]`: the graph applies the activation, and the host
     applies none. The sidecar has no score map. With no `score`, a keypoint has the score
     `1.0`, as before.
  4. Each later step does not change. Thus a `score` of exactly `0` makes the keypoint
     missing, and its coordinates become NaN
     ([Coordinate decode](../../post/keypoint/decode-coordinate.md#behaviour)).
  5. The new rule `V-post.keypoint.decode.coordinate-2`: the key is only on a
     `keypoint_coordinates` output; the list has unique values from the four; it has `x` and
     `y`; it has `z` if and only if `keypoint.geometry: 3d`; a concrete last dimension of
     `shape`, and of the entry in `sizes.<size>.onnx.output_shapes`, equals
     `len(components)`.
  6. No rule checks the last dimension of an output with no `components`. No rule ID of
     before changes.
  7. [Decoded keypoints](../../post/keypoint/schema.md#decoded-keypoints) names the new score
     source. This amends items 1 and 2 of
     [ADR-3H63](3H63-score-of-a-keypoint-with-no-score-source.md): a keypoint of a
     `keypoint_coordinates` output has no score source only when its output has no `score`
     component. Item 3 of that entry stays.
  8. "Considered and deliberately not added" of the changelog loses "a visibility or a
     presence of each point". It gets three rows: a separate tensor for the scores, an
     activation of a keypoint `score` in the host, and a second score of each keypoint.
  9. Workflow: row K8 of the intake template, `mapping-hints.md` and `parity.md` name the
     `score` component. The parity gate compares it only as a raw value of the output.
  10. `post.keypoint.decode.coordinate` gets 18 vector cases, and its formula module reads
      `components`. The 4 cases of before keep their results.
- Target spec version: `2.0.0`. The pre-release value stays `2.0.0-alpha.2`.
- Models: the pose landmark model of MediaPipe-Exporter needs the change (Evidence). The
  [scope list](../../changelog.md#scope-of-this-revision) names it. No example changes.

## Reason

- The two other coordinate forms hold the score on the last axis: `instance_keypoints` and
  `packed_keypoints`. `keypoint_coordinates` was the one form that could not.
- The change adds one key and one rule ID. The set of `semantic` values does not change. A
  second output for the scores changes `V-common.outputs-3` and needs four or five rules.
- `components` also gives the order of the axis. A model that gives `score, x, y` needs no
  graph change.
- Each other score of a keypoint model is activated in the graph: the packed `score`, the
  `score` of `instance_keypoints`, `crop_score` and `binary_class`. A second policy for one
  output is the larger change.
- Item 6 keeps each file that was valid before. Before, no rule checked the last dimension,
  and `components` on this output was an undefined key.
- The rule reads `output_shapes` because an output can have no `shape`. Without that part, a
  validator checks nothing for such an output.
- No rule names a model: the user requires generic features
  ([ADR-RRP1](RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md)).

## Evidence

- [The score of a point of the MediaPipe pose model](../evidence/keypoint-score-of-the-mediapipe-pose-model.md):
  the proposal, the export code, the source lines of MediaPipe and the vector cases.

## Alternatives rejected

- A second output with a new `semantic` value, for example `keypoint_scores` with the shape
  `(B, P)`: see Reason. No measured model in scope needs it. The changelog keeps it in
  "Considered and deliberately not added".
- A field of `keypoint` that names the output with the scores:
  [ADR-RRP1](RRP1-crop-score-and-binary-class-of-a-top-down-keypoint-model.md) rejected a
  name key, and the named output still needs a `semantic` value.
- An activation in the host, for example `keypoint.decode.score_activation`: see Reason.
- The two forms in one change: it is not the smallest change, and a later change can add
  the second form.

## Notes at acceptance

- The answer covers the key of item 1 and the first sentence of item 3: a score column on
  the point output, declared with a setting that the spec has.
- These follow from the answer: items 2 and 7, item 10, the third sentence of item 3 (the
  rule `V-post.keypoint.score_map-6` of before), the row that item 8 shortens, the copies of
  item 9 in row K8 and in `mapping-hints.md`, and the sentence of the scope list, by the rule
  of that list.
- The words of the user do not confirm these. A session chose them, from a review of the
  proposal:
  - The values, the order and the default of `components`, and the words of the rule
    (item 5).
  - That the score applies to each point of the output, also to a point of a crop-only
    group, and that the host does not check the range `[0, 1]`.
  - That the graph applies the activation (item 3), and the three rows of item 8.
  - Item 4. The source keeps the position of a point with the score 0.
  - Item 6, and the `output_shapes` part of the rule.
  - The parity text of item 9. The `raw_limit` of the output is one number for the
    coordinates and the score.
  - That the score is the visibility of the pose model and not its presence. This is a
    choice of the exporter.
- A sigmoid in float16 gives exactly `0` for raw values for which a sigmoid in float32 gives
  a value above `0`. This is arithmetic of the review, not a measurement. With item 4, such a
  keypoint is missing.
- No host reads `components` of this output. No new case has a `verified_against` entry.
