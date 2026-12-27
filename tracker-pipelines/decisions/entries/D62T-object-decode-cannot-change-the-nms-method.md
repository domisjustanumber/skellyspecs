# D62T — Spec change: object-decode-cannot-change-the-nms-method

**Status:** absorbed into [`onnx_model.md#fields`](../../nodes/onnx_model.md#fields), [`onnx_model.md#validation-rules`](../../nodes/onnx_model.md#validation-rules), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", which has the sentence "There are also two small rules: a pipeline can turn the "keep points inside the image" setting on or off, and it can't change how a model merges its boxes."; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, after two reviews.

## Decision

- Section: `node.onnx_model`.
- Change: `V-node.onnx_model-3` also says that `object_decode` must not hold `nms.method`.
  1. A pipeline file cannot set or change the method of the NMS selection of a sidecar. The
     load refuses `object_decode: {nms: {method: ...}}` with each value, also the value of the
     sidecar.
  2. The reference config has this check. It needs no sidecar.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"`
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- The sidecar spec has the field `nms.method` with the values `hard` and `weighted`
  ([Selection: NMS](../../../model-sidecars/post/object/selection-nms.md#fields)). `object_decode`
  changes each field of `object.decode`, and `V-node.onnx_model-3` checked only the name, the
  type and the range. A file could thus give `weighted` to a sidecar with a class source or a
  keypoint score, which `V-post.object.selection.nms-2` refuses, and it could give `hard` to a
  sidecar whose model needs the merge.
- The method is a fact of the model, as the meaning of an output is. A threshold is a tuning
  value, and the file can change it.

## Alternatives rejected

- `V-node.onnx_model-3` applies `V-post.object.selection.nms-2` to the changed block, as
  `V-node.onnx_model-7` does for the keypoint decode: a valid change of the method then stays
  possible. Known user: none.
