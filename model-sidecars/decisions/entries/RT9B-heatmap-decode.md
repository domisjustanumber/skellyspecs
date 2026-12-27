# RT9B — Spec change: heatmap decode

**Status:** proposed, 2026-12-27 (a session for DeepLabCut-Exporter; the user agreed to the design).

## Decision

1. `keypoint.decode.method` has the new value `heatmap`. The graph gives raw heatmaps, and the host
   finds the cell, converts it to pixels and refines the position.
2. Each step has its own field, so that a later model adds one value, not a new method.
   The refinement is `none` or `offsets` now.
3. `stride` and `cell_offset` are explicit. The host does not compute them from the shapes.
4. The score is limited to `[0, 1]`. A heatmap model has no `score_map`.
5. A `bottom_up` model with this method has no box and gives exactly one instance for each image.
6. The new section is `post.keypoint.decode.heatmap`.

## Reason

- DeepLabCut models are heatmap models, and the spec could not describe them.
- The user asked for a rule that each later heatmap model can use, not only this model.
- The input size divided by the heatmap size is not the stride for DeepLabCut: 640 / 81 is 7.90, and
  the stride is 8. The error is 8 px at the right edge.
- With raw heatmaps, one host function serves each heatmap model, and the graph stays as upstream made it.

## Consequences

- Each keypoint sidecar needs a registered landmark schema. Thus each DeepLabCut project with its own
  points needs its own schema.
- The classic decode of MMPose fits with `cell_offset: 0` and a new value of `refinement` for its
  quarter-cell shift. Its UDP decode also needs a new way to give the scale, because its scale depends
  on the size of the heatmap. This change adds neither: no planned model needs them.

## Alternatives rejected

- **The maximum of the raw heatmap, and then the sigmoid of that value.** It finds the higher of two
  peaks whose sigmoid is 1.0 in float32. DeepLabCut takes the first one, and the user decided to give the
  result of DeepLabCut. The vector `sigmoid-comes-before-the-maximum` holds this.
- **Decode in the graph.** The model then gives `keypoint_coordinates`. That output has no score source,
  and each exporter must write its own decode.
- **The stride from the shapes, as for SimCC.** It is wrong for DeepLabCut (see Reason).
- **One value for each upstream library, for example `deeplabcut`.** Two libraries with the same steps
  then need two values.
