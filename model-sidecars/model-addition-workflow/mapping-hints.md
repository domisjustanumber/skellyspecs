# Mapping hints for phase 1

- **Graph.** Record the input name, dtype, layout, and static or dynamic dims. The spec allows only an
  NCHW input (the heading "Authoring guidance" in
  [`model-sidecars/common/input.md`](../common/input.md)). Read the dims from the
  graph. A config name or a file name (for example "dynamic") is not evidence of the dims. Record the
  name, dtype and shape of each output. Record the batch of each file. Dim 0 is the batch axis.
  Record the I/O dtype for each precision: fp16 files often keep float32 I/O. Look for normalization
  inside the graph (Sub, Div or Mul near the input). Look for NMS or TopK near the outputs. A step
  inside the graph is a row too.
- **NMS inside the graph.** The sidecar does not declare the NMS parameters of the graph, but they
  change the outputs. Record the IoU threshold, the score threshold and the row caps of the graph.
  Compare them with the upstream test config. A different value is an export defect: write it in the
  row.
- **Identity.** Record `model_id`, `display_name` and `role`. For an object detector, `model_id` is
  the family. Thus the folder name and the file name are the same, for example
  `object_detectors/yolox-person/yolox-person.yaml`. For a keypoint detector, `model_id` is
  `{family}-{group}` or `{family}-{group}-{variant}` in `keypoint_detectors/{family}/{group}/`, for
  example `rtmw-wholebody133` in `keypoint_detectors/rtmw/wholebody133/`
  ([Keypoint detector id](../common/identity.md#keypoint-detector-id)). A model with both roles
  follows the rule of a keypoint detector, for example `yolo26-coco17` in
  `keypoint_detectors/yolo26/coco17/` (`V-common.identity-9`). A name changes no
  tensor and no decoded output, so the `model_id` row is never a `near-miss`:
  - Write the id of that grammar as the sidecar value. The verdict is `exact`. If the exporter writes
    another id, write that id in the last column as an exporter defect.
  - Two models of one family and one group take two variants, for example
    `mediapipe-hand-landmark` and `mediapipe-hand-recrop`.
  - If the spec has no `model_id` rule for the role of the model (a new role), the row is a `gap`.
    The proposal of the role covers it.
- **Family.** One family has one preprocessing contract and one post-processing contract. If two sizes
  need a different contract, they are two families (two sidecars). Name the files by the convention of
  the spec (the heading "File extension and naming" in
  [`model-sidecars/format/file-layout.md`](../format/file-layout.md)). The spec allows any
  lowercase token as a size name. Use the size name of the upstream, also for a family with one size.
  If the upstream has no size name, choose a token and write the reason in the intake.
- **Preprocessing.** For each value, record the upstream line behind it. If the "Authoring guidance"
  heading of a spec section has text, use it. Also record:
  - the dtype of the image when the upstream resizes it. An 8-bit resize is the default
    `compute_dtype: uint8`. A float resize is `compute_dtype: float32`
    ([Compute dtype](../pre/interpolation.md#compute-dtype));
  - the arithmetic of the scale, the scaled size and the offsets: float32 or float64, and the order of
    the operations. In float64, `77 * (640 / 77)` is `639.9999999999999`. Thus a rounding at an
    integer or at a tie can change the size;
  - the arithmetic of the normalization. In float32, `pixel / 255` and `pixel * (1 / 255)` differ in
    the last bit for 126 of the 256 byte values;
  - the pixel-centre convention of each resize call. `cv2.resize` and `cv2.warpAffine` put the pixel
    centres in different places. The spec uses `cv2.resize` for `letterbox` and `stretch`, and
    `cv2.warpAffine` for `fit` and `affine_crop`. The inverse uses the same convention
    ([Pixel centres](../pre/interpolation.md#pixel-centres)). Record the convention of the
    upstream call and of its inverse in the intake;
  - the border mode of each crop: a constant value or the edge pixels
    ([Border](../pre/resize-affine-crop.md#border));
  - the border value of each warp, for each channel. A scalar `pad_value` `s` means `[s, s, s]` for
    each method ([`input.resize`](../common/input.md#inputresize)). An upstream border with
    different values for the channels needs an array. In your host code, give `cv2.warpAffine` one
    value for each channel. A scalar `borderValue` fills only the first channel.
- **Outputs and decode.** Record the semantics of each output. Record the `selection`: graph-final
  rows (`none`), top-k over logits (`top_k`), or host NMS (`nms`). For host NMS, record if the
  upstream suppresses the overlapping rows or merges them into a mean
  ([Weighted merge](../post/object/selection-nms.md#weighted-merge)). Record if the sigmoid is in the
  graph. Take the thresholds from the upstream test config, not from the defaults. Record the class
  IDs. Check `clamp_boxes` against the upstream: the default is `true`, so a sidecar without the field
  clamps the boxes. The clamp bounds are `[0, W]` and `[0, H]`, with `W` and `H` the source-image
  size (the heading "Selection behaviour" in
  [`model-sidecars/post/object/decode.md`](../post/object/decode.md)). Map the area filter of
  the upstream, for example `min_bbox_size` of mmdet, to `object.decode.min_box_size`. Omit
  `object.decode.min_box_size` when the upstream keeps the boxes with zero area
  (skellytracker ADR-17KN). The host compares scores in float32. Record what the upstream does.
- **Pose.** Write `point_names` in native model output order. Record the skeletons, the decode
  method and the `landmark_schema`. For a bottom-up model, record how the keypoint rows align with the
  detection rows. The spec says that a packed keypoint `score` is already activated. The `score` component of a
  `keypoint_coordinates` output is also already activated
  ([Coordinate decode](../post/keypoint/decode-coordinate.md#behaviour)). The spec has no
  field for a keypoint-score activation. If the host must activate the keypoint scores, that is a gap, unless the user
  approves the activation as a graph change
  ([Coordinate decode](../post/keypoint/decode-coordinate.md#authoring-guidance)).
- **Heatmap and 3D SimCC.** The spec has no heatmap decode and no 3D SimCC decode. A heatmap model
  is a gap. Its proposal adds a new section with its fields, behaviour, rules and vectors, and its
  decode must be `2d` only (skellytracker ADR-9MJ6).
  A 3D SimCC model is a gap. Its proposal adds a new section that `outputs[].semantic=simcc_z`
  selects, and it must bring the upstream codec as evidence
  (skellytracker ADR-9HBB).

## Near-misses seen so far

These cases came up in earlier intakes
(skellytracker ADR-ESP4). A row of such a case stays `near-miss` when the user accepts the
difference ([Accepted near-misses](phase-1-intake.md#accepted-near-misses)).

- **A letterbox where the upstream code warps to a fractional size.** The upstream code warps the
  full frame with `cv2.warpAffine` to a scaled size that is not rounded. If you map it to
  `letterbox`, the verdict is `near-miss`: `letterbox` rounds the scaled size and uses a resize plus
  padding. Read the section `pre.resize.fit`
  ([`model-sidecars/pre/resize-fit.md`](../pre/resize-fit.md)) and compare it with the
  upstream code ([ADR-0012](../decisions/entries/0012-fit-resize-for-rtmo.md);
  [OpenMMLab-Exporter ADR-0020](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/38ed76f1221d68987e1d56b84daa99559d97588c/notes/decisions/0020-rtmo-sidecar-contract.md).
- **A letterbox where the upstream code cuts the scaled size with `int()` or `floor`.** The
  `rounding` field has no value for a cut. The verdict is `near-miss`.
- **A model whose points only place the next crop.** It is not a `gap`. Describe it as a keypoint
  model with these points in a crop-only group of its landmark schema. The row of the landmark
  schema is then `exact`. The rule is the known case of [Rules](rules.md#rules).
