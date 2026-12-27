# VW9V — Spec change: depth-of-a-keypoint-in-pixels

**Status:** absorbed into [`schema.md#depth`](../../post/keypoint/schema.md#depth), [`schema.md#keypointdecode`](../../post/keypoint/schema.md#keypointdecode), [`schema.md#keypointderived_points`](../../post/keypoint/schema.md#keypointderived_points), [`schema.md#validation-rules`](../../post/keypoint/schema.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Give depth in image pixels"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, and again on 2026-12-26 after the user answered "69 agree." and "71 agree." to the two questions of the Reason.

## Decision

- Section: `post.keypoint.schema`, the heading
  [Depth](../../post/keypoint/schema.md#depth). `post.unprojection` and
  `post.keypoint.decode.coordinate` link to it.
- Change: the rule for `z` of a keypoint.
  1. `z` is relative to a root of the same instance: a keypoint, or a position that is not a
     keypoint. The model sets the root and the sign. `z` is not a distance from the camera,
     and a host must not use it as an input of a triangulation.
  2. `depth_unit` is the unit of `z` of a decoded keypoint: `m`, `mm` or `pixel`. `pixel` is a
     pixel of the source image.
  3. With `pixel`, the model gives `z` in the scale of `x` of its input. The host multiplies
     `z` by the scale factor of `x` of each step of the unprojection, with no shift. The
     conversion to model-input pixels: `pixel` 1, `normalized_01` the model input width,
     `normalized_11` half of that width. The inverse of the resize: `letterbox`
     `src_w / n_w`, `stretch` `src_w / T_w`, `fit` `1 / s`, `none` 1, and `affine_crop` the
     crop width after the aspect step divided by `T_w`.
  4. With `m` or `mm`, the host does not change `z`. The host divides `z` by no constant. The
     rules apply to a `keypoint_coordinates` output, an `instance_keypoints` tensor and a
     packed `z`.
  5. The value `input_pixel` goes. `V-post.keypoint.schema-9` permits `m`, `mm` and `pixel`.
  6. The `depth_unit` row no longer names a vendor.
  7. Vectors: nine numeric cases with the function `depth` of
     `tools/vector_formulas/post_keypoint_schema.py`, a validator case that refuses
     `input_pixel`, and a case of `post.keypoint.decode.coordinate`.
  8. A derived point has `x` and `y` only, also for a model with `keypoint.geometry: 3d`: the
     three forms give no rule for `z`. The one host reads the text so.
- Version: the sidecar spec stays `2.0.0-alpha.2`, because no program release wrote it.
- Models: the hand landmark model of the scope list
  ([ADR-RJ1Y](RJ1Y-the-hand-models-of-mediapipe-exporter-join-the-scope-list.md)).

## Reason

- The user answered "71 agree." to "Q71: remove the spec features that only the 2020 hand
  models needed." `input_pixel` was such a feature: the graph of 2020 copies `z`, and the
  graph of MediaPipe 1.2.2 scales `z` as `x`.
- The user answered "69 agree." to "Q69: put the palm box calculation and the depth division
  inside the ONNX files, not in the spec." Thus the host has no divisor (item 4).
- One field, one meaning: `depth_unit` is the unit of the decoded `z`. `pixel` then has the
  same meaning in a sidecar, in a pipeline output and in the output of the node
  `mediapipe_tasks`: a pixel of the source image. The released text of `2.0.0-alpha.1` said
  "scaled by the image width" for it.
- The form of `2.0.0-alpha.2` gave `pixel` the rule "the host does not change `z`". Only a
  model that gives `z` in the scale of the source image can use that rule, and no model can:
  a graph does not know the size of its crop. With the resize method `none`, the two rules
  agree.
- No landed sidecar has `geometry: 3d`, so no landed file changes its meaning.

## Evidence

- The graph of 1.2.2 divides `z` by the model input width and by a constant, and its
  projection step multiplies `z` by the width of the crop rectangle: the sources of
  [Authoring guidance](../../post/keypoint/schema.md#authoring-guidance).
- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. In its stepwise run, `z` of the ONNX files with this rule differs
  from MediaPipe by 0.063 px (median), 0.42 px (95 %) and 9.8 px (maximum). Without the
  division by 0.4, the difference is 11.19 px.
- Not measured by a host of this spec: each case. Only `normalized_01` or `pixel` with
  `affine_crop` has a model. The other methods follow the scale of `x` of their Inverse.

## Considered and deliberately not added

The rows are in
[Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added):
the value `input_pixel`, a divisor of `z`, and a field for the root.

## Consequences

- skellytracker, to do: `z` of the `coordinate` decode with the two steps of item 3, and no
  value `input_pixel`. The host has the form of `2.0.0-alpha.2` with `input_pixel`.
- An exporter puts each constant divisor of `z` in the graph of the file.

## Alternatives rejected

- Two values, `pixel` for the scaled form and `input_pixel` for the copied form: the copied
  form has no model in scope.
- A new name for the scaled form, with `pixel` as "the host does not change `z`": no model can
  give that `pixel`, and the released label then has no user.
- A field for the root: no host reads it now.

## Notes at acceptance

- No measured model has `normalized_11`, or the methods `letterbox`, `stretch`, `fit` and `none`, with
  item 3.
