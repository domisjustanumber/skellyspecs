# Model intake template

This template is phase 1 of the new-model workflow. Phase 1 answers one question: can the current
sidecar spec describe this model exactly? The full workflow is the model addition workflow
(`model-sidecars/model-addition-workflow/README.md` of the skellytracker repo). It is the same
for an exporter and for a human contributor. Where this template says "the exporter", a contributor
that is not an exporter reads "you". The workflow
README gives the stages and the phases. Phase 2 is the change proposal template (`model-sidecars/templates/change-proposal.md`). You
need phase 2 only when phase 1 finds a blocking row: a `near-miss` or a `gap`.

This template has no relative links to other files, so its references stay correct after you copy it.
It names each skellytracker file by its path in a code span, each spec section by its section ID, and
each spec heading by its text and the section file that holds it. It names each workflow rule by its
heading and the workflow file that holds it, for example "Blocking rows" in
`model-sidecars/model-addition-workflow/phase-1-intake.md`. Read the rule there
(skellytracker ADR-ESP4). Read the files of `skellyspecs` and of skellytracker on
GitHub, at the two commits of the header.

## How to use this template

1. Copy this file to `intake.md` of a local draft, a `model` bundle. Write one intake for each family.
   `<model>` is the `model_id` of the family. "Payload" in
   `model-sidecars/model-addition-workflow/hand-over.md` gives the other files.
2. Change the title to `# Model intake: <model>`.
3. Fill in every slot. Do not delete a pre-filled row. Do not leave a cell empty. If a value does not
   apply or is not known, write `not used`, `missing`, `unknown`, `to run`, `skipped` or `none`, with
   the reason.
4. Read the spec. Its only entry point is `model-sidecars/README.md` (skellytracker ADR-CN15).
   Its section map lists each section ID and its section file. The spec is normative.
5. Do not approximate a property. If the spec does not describe a property exactly, the verdict is
   `near-miss` or `gap`.
6. Group the blocking `near-miss` and `gap` rows by the part of the spec that they change. Write one change
   proposal for each new or changed part. Then do the reference-implementation step. Then write the
   final verdict and stop. The skill `author-sidecar` gives this order.
7. Submit the intake with the model PR, as "Submit a model" in
   `model-sidecars/model-addition-workflow/submit-your-work.md` says. The PR is public: write no private
   data in the intake.

**Section IDs.** "Section IDs" in `model-sidecars/model-addition-workflow/reading-the-spec.md`
tells what a section ID is. Write the section ID in the section column. Each pre-filled row names the
section ID that usually applies. `pre.resize.<method>` is the section of the resize method, for
example `pre.resize.letterbox`. `post.object.selection.<selection>` and `post.keypoint.decode.<method>` have
the same form. A row with a placeholder lists the values that the placeholder can take. If a
different section describes the property, change it.

Before you fill in a row, read the "Authoring guidance" heading of each section that the row names.
That guidance gives the mapping from upstream config keys to sidecar fields, and what to check. The
section map in `model-sidecars/README.md` gives the file of each section ID.

**The steps of phase 1.** Follow the steps of
`model-sidecars/model-addition-workflow/phase-1-intake.md`. This template uses its step numbers.
"Blocking rows" in the same file tells which row is blocking.

## Inputs before you start

Get these inputs before you fill in the property table.

| Input | Path, URL or command | Status (`found` or `missing`) |
|---|---|---|
| The ONNX files: every size and precision, at the verification batches 1, 2, 3 and 6. The `dynamic` export, if you plan to publish it. "Publishing" in `model-sidecars/model-addition-workflow/validation-and-publishing.md` gives the exceptions | | |
| Input B of the batch-conversion check: `batch/inputs.yaml` with the script that writes `<size>.npy` for each size, with 6 different preprocessed images, and the SHA-256 of each file. The bundle does not hold the files. "Publishing" in `model-sidecars/model-addition-workflow/validation-and-publishing.md` tells when the check does not run | | |
| The upstream inference config (the test pipeline, not the training pipeline) | | |
| The upstream preprocessing code | | |
| The upstream postprocessing code | | |
| One reference output of the upstream library on a known image | | |
| The license of the weights, the upstream training config, and the config of each checkpoint that the training started from (`common.license`) | | |

If an input is missing, do not stop. Write `missing` in its row. Use the best secondary source for the
rows that need the input, and give each of these rows the verdict `unverified`. A `near-miss` row or a
`gap` row can rest on a secondary source ("Rules" in
`model-sidecars/model-addition-workflow/rules.md`). When you stop, tell the user which inputs are
missing.

## Header

| Field | Value |
|---|---|
| Model (`model_id`) | |
| Sizes | |
| Exporter repo | |
| Exporter commit (`git rev-parse HEAD` in the exporter repo, or `none (no git repo)`) | |
| Upstream library and version | |
| Upstream config (file path, and upstream commit or release) | |
| skellyspecs commit of the spec text that you read (full SHA) | |
| skellytracker commit of the package that you ran (full SHA, or `none` when you ran no skellytracker tool) | |
| Spec version that you read: the newest version heading under "Revisions" in `model-sidecars/changelog.md`, today the open target `2.0.0`. | |
| Date | |

**ONNX files.** Write one row for each file. Fill in the SHA-256 now, for example with
`sha256sum <file>`. It identifies the file that you read. It is not the artifact field `sha256` of
the sidecar (`common.sizes_and_artifacts`, heading "Authoring guidance").

| File | Size | Batch (`3`, `1`, `dynamic`, or a verification batch) | Precision | `published` or `verification-only` | SHA-256 |
|---|---|---|---|---|---|
| | | | | | |

## Verdicts

The verdicts are `exact`, `near-miss`, `gap`, `unverified` and `out of scope`. "Verdicts" in
`model-sidecars/model-addition-workflow/phase-1-intake.md` gives their meaning and the test
between `near-miss` and `gap`. Examples of that test:

- No section and no field hold the property, so the verdict is `gap`: a border mode of a
  letterbox, an activation of a keypoint score.
- A field holds the property, but none of its values describes the upstream, so the verdict is
  `near-miss`: the upstream code rounds the letterbox size with `floor`, and the letterbox `rounding`
  has only `half_even` and `half_up` (section `pre.resize.letterbox`,
  `model-sidecars/pre/resize-letterbox.md`).

**Evidence.** Fill in the evidence column as "Rules" and "Sources" in
`model-sidecars/model-addition-workflow/rules.md` say. They give the primary and the secondary
sources, and the three exceptions to `unverified`. For a `near-miss` or a `gap` row on a secondary
source, name the missing primary evidence in the last column.

Do not copy a value from a spec reference example (`model-sidecars/examples/README.md`). After you fill
in every row, compare your values with the example of the same family (see
[The sidecar](#the-sidecar)).

**Values that the exporter chooses.** Some rows have no upstream source, because the exporter chooses
the value. These rows are F1, F5 and F6, the size name in F3, the YAML rows Y1 to Y7 and the path
rows L1 and L2. "Rules" in `model-sidecars/model-addition-workflow/rules.md` gives their
verdict, their evidence and the slot words for these rows. The sidecar value is what the spec
requires. Write an exporter defect in the last column.

For each row that is not `exact`, write what differs or what is missing in the last column. For each
blocking `near-miss` row and each `gap` row, link its proposal in
[Proposals and reference files](#proposals-and-reference-files). A row is `exact` only when it agrees with each upstream
chain of the model. For each `near-miss` row, name the upstream chain that the difference is against. For an accepted near-miss, cite the acceptance
and who gave it, the measured effect and the primary evidence, as "Accepted near-misses" in
`model-sidecars/model-addition-workflow/phase-1-intake.md` says.

**Near-misses seen so far.** Read "Near-misses seen so far" in
`model-sidecars/model-addition-workflow/mapping-hints.md`.

## Property table

Rules for the rows:

- Write one row for each property. Add rows where the model has more steps or more outputs.
- In the evidence column, give the upstream file and line, or the config key. For a graph row, give
  the command or script that read the graph, and the node or tensor name.
- A row that does not apply to this model still needs evidence. Write `not used` as the sidecar value.
  The verdict is `exact` when the spec also does not use the field for this model. Example: a model
  with only the `keypoint_detector` role has no `object` block.
- A step inside the graph is also a row. Its sidecar value is the host setting that does not do the
  step again. Example: the graph normalizes the input, so the host uses `normalization: none`.
- The verdicts are `exact`, `near-miss`, `gap`, `unverified` and `out of scope` (see
  [Verdicts](#verdicts)).

### Graph

Source: the ONNX graph of each file.

- Look at the nodes near the input. Sub, Div or Mul nodes there are normalization inside the graph.
- Look at the nodes near the outputs. NonMaxSuppression or TopK nodes there are selection inside the
  graph.
- Read the I/O dtype from each file. Do not assume it from the precision name. An fp16 file can keep
  float32 inputs and outputs.
- Read the static or dynamic dims from the graph. A config name or a file name (for example
  "dynamic") is not evidence of the dims.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| G1 | Input name | | `common.input` | | | |
| G2 | Input dtype | | `common.input` | | | |
| G3 | Input layout. The spec input is NCHW only, and the sidecar has no layout field. Convert a TFLite or MediaPipe model with an NHWC input with `tf2onnx --inputs-as-nchw` before the intake. Write the conversion command in the evidence column. If you cannot convert the input to NCHW, the verdict is `gap` (skellytracker ADR-90CE item 2). | | `common.input` | `not used` | | |
| G4 | Input dims (batch, channels, height, width) for each size. The channels and the spatial dims must be static. | | `common.sizes_and_artifacts`, `common.input` | | | |
| G5 | Output: name, dtype and shape. Add one row for each output. | | `common.outputs` | | | |
| G6 | Batch of each file: a static `N`, or dynamic. The sidecar has one `batching.batch` for each size and each precision: `3`, `1` or `dynamic`. | | `common.batching` (`batching.batch`), `common.sizes_and_artifacts` (Batch forms) | | | |
| G6a | Batch axis: dim 0 of each input and each output. The spec has no field for it. If the batch is on another axis, the verdict is `gap`. | | `common.batching` | `not used` | | |
| G6b | Batch conversion: the verdict of the batch-conversion check (`converts`: `exact`; `does not convert`: `gap`; `not applicable`: `out of scope`; `to run`: `unverified`). See "Batch conversion check" below. | | `common.batch_conversion` | `batching.batch_conversion`, or `not used` | | |
| G7 | I/O dtype for each precision: the input and every output | | `common.input`, `common.outputs` | | | |
| G8 | Normalization inside the graph (Sub, Div or Mul near the input) | | `pre.normalize` | | | |
| G9 | NMS or TopK inside the graph (near the outputs) | | `post.object.decode` (Selection behaviour) | | | |
| G9a | Parameters of the NMS inside the graph: IoU threshold, score threshold and row caps, compared with the upstream test config. The sidecar does not declare them. A value that differs from the upstream is an export defect: write it in the last column. | | `post.object.selection.none` | `not used` | | |

### Family

One family has one preprocessing contract and one post-processing contract. If two sizes differ in a
field that is not a per-size field, they are two families. Write one intake for each family.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| F1 | `model_id`. An object detector uses the family (`yolo26`). A keypoint detector, also a model with both roles, uses `{family}-{group}` or `{family}-{group}-{variant}` (`rtmw-wholebody133`, `rtmo-coco17-body7`, `yolo26-coco17`; `common.identity`, heading "Keypoint detector id"). Write that id: the verdict is `exact`. If the exporter writes another id, write that id in the last column. A name is never a `near-miss`. A new role with no `model_id` rule is a `gap`. | | `common.identity` | | | |
| F2 | `role`: `object_detector`, `keypoint_detector`, or both | | `common.identity` | | | |
| F3 | Sizes, and what differs between them. A size sets only `input.shape`, `input.resize.target_size`, `onnx` and, for a `simcc` model, `score_map` (skellytracker ADR-F067). Use the upstream size name, also for a family with one size. If the upstream has no size name, choose a lowercase token and give the reason. | | `common.sizes_and_artifacts` | | | |
| F4 | One contract for all sizes: channel order, normalization, resize method, output semantics, selection mode, NMS parameters, classes | | `common.sizes_and_artifacts` (family invariant) | | | |
| F5 | ONNX file names: `{model_id}-{size}_b{batch}_{precision}.onnx`, where `{batch}` is `batching.batch`, or `{model_id}-{size}_{precision}.onnx` for the batch `dynamic` | | `format.file_layout` | | | |
| F6 | `display_name` (required) | | `common.identity` | | | |

### Preprocessing

Source: the upstream inference pipeline and the code of each transform.

- Every upstream step must have a row. The pre-filled rows are in the order of the spec. Add a row for
  each upstream step that the list does not have.
- Record the upstream line behind each value.
- Write the upstream order of all steps in row T12. The spec normalizes after the resize. If the
  upstream order is different, write the difference in row T12.
- The resizes of the spec are not antialiased. Check the upstream resize call.
- `cv2.resize` uses half-pixel centres for `linear` and `cubic`, and not for `area` and `nearest`.
  `cv2.warpAffine` puts the pixel centres at integer
  coordinates. The spec uses `cv2.resize` for `letterbox` and `stretch`, and `cv2.warpAffine` for
  `fit` and `affine_crop`. The inverse uses the same convention (the heading "Pixel centres"
  of `pre.resize.interpolation`; skellytracker ADR-G79P). Check that the upstream uses the same
  call, or the same convention, also in its inverse.
- In OpenCV, a scalar `borderValue` fills only the first channel of a 3-channel image. Record the
  border value of each upstream warp for each channel.
- In the spec, a scalar `pad_value` `s` means `[s, s, s]` for each method. A scalar is `exact` when
  the upstream border has the same value in each channel. Otherwise, write an array.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| T1 | Channel order of the source image that the upstream pipeline reads (BGR or RGB). The spec has no field for it: it is the evidence for T9. Write `not used` as the sidecar value. | | `common.input` | `not used` | | |
| T2 | Resize method (`letterbox`, `stretch`, `fit`, `affine_crop` or `none`) | | `common.input` (`input.resize`), `pre.resize.<method>` (`letterbox`, `stretch`, `fit`, `none`, `affine_crop`) | | | |
| T3 | Target size `[height, width]` for each size | | `common.input` (`input.resize`), `common.sizes_and_artifacts` | | | |
| T4 | Scale factor: its formula, for example `min(T_w / src_w, T_h / src_h)` | | `pre.resize.<method>` (`letterbox`, `stretch`, `fit`, `none`, `affine_crop`) | | | |
| T4a | Rounding of the scaled size (`rounding`, `letterbox` only) | | `pre.resize.letterbox` | | | |
| T4b | Arithmetic of the scale, the scaled size and the offsets: float32 or float64, and the order of the operations. In float64, `77 * (640 / 77)` is `639.9999999999999`. | | `pre.resize.<method>` (`letterbox`, `stretch`, `fit`, `none`, `affine_crop`) | | | |
| T5 | Position of the image on the canvas (`pad_position`, `letterbox` only) | | `pre.resize.letterbox` | | | |
| T5a | `fit` geometry: a scale that is not rounded, offsets `left` and `top` that are centred and fractional, and one warp matrix `M` (`fit` only) | | `pre.resize.fit` | | | |
| T6 | Pad value or border value (`pad_value`, or `crop_policy.pad_value` for `affine_crop`), for each channel. A scalar `s` means `[s, s, s]`. For `affine_crop`, also the border mode (`crop_policy.border_mode`): a constant value, or the edge pixels (`replicate`, with no `pad_value`). | | `common.input` (`pad_value`), `pre.resize.affine_crop` (`crop_policy.pad_value`) | | | |
| T7 | Interpolation filter, and no antialias | | `pre.resize.interpolation` | | | |
| T7a | Resize call and its pixel-centre convention (`cv2.resize` or `cv2.warpAffine`, or another library) | | `pre.resize.<method>` (`letterbox`, `stretch`, `fit`, `none`, `affine_crop`), `pre.resize.interpolation` | | | |
| T7b | Dtype of the image when the upstream resizes and pads it (`input.resize.compute_dtype`: `uint8` for an 8-bit image, `float32` for a float image) | | `pre.resize.interpolation` | | | |
| T8 | Crop policy: expand ratio and aspect ratio (`crop_policy`, `affine_crop` only) | | `pre.resize.affine_crop` | | | |
| T9 | Channel order of the tensor that the model consumes (`input.color_format`, required for each normalization mode). The mode `imagenet` and the mode `custom` apply their values in this channel order. | | `common.input`, `pre.normalize` | | | |
| T10 | Normalization for each precision (`input.normalization`, required, with no default): mean, std and scale, and its arithmetic (for example a float32 division by 255, or a multiplication by `1/255`) | | `pre.normalize` | | | |
| T11 | Layout change (HWC to CHW) and cast to `input.dtype`. Each normalization mode casts its result to `input.dtype` as its last step. A `uint8` input needs the normalization `none` (`V-pre.normalize-3`). | | `common.input`, `pre.normalize` (Cast to `input.dtype`) | | | |
| T12 | Order of the steps: the upstream order compared with the order of the spec | | `pre.normalize` | | | |

### Outputs and decode

Source: the upstream postprocessing code and the upstream test config.

- Write one row for each decode step, in the upstream order.
- Take the thresholds from the upstream test config. Do not take them from library defaults.
- If the model has no `object_detector` role, write `not used` in rows D2 to D10 and in row D12.
  Row D11 also applies to the keypoints of a pose estimator. Fill it in for every model.
- `clamp_boxes` has the default `true`. A sidecar without the field clamps the boxes. Check the
  upstream before you omit the field.
- `min_box_size` has no default. A sidecar without the field drops no box for its size, and a box
  with zero area stays. Check the upstream for an area filter, for example mmdet `min_bbox_size`.
  If the upstream has one, write `object.decode.min_box_size`. If the upstream keeps each box, omit the
  field.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| D1 | Semantic of each output (`packed_detections`, `boxes`, `scores`, `class_logits`, `simcc_x`, `simcc_y`, `keypoint_coordinates` or `instance_keypoints`). Add one row for each output. | | `common.outputs`, `post.object.outputs` | | | |
| D2 | Fields of a detection row (`fields`) and box format (`box_format`) | | `post.object.outputs`, `post.object.decode` | | | |
| D3 | Box space: model-input pixels or normalized (`box_space`) | | `post.object.decode`, `post.unprojection` | | | |
| D4 | Selection: graph-final rows (`none`), top-k over logits (`top_k`), or host NMS (`nms`). For host NMS, the method (`nms.method`): a row suppresses the rows that overlap it (`hard`), or the overlapping rows give one row with their weighted mean (`weighted`). | | `post.object.decode` (`selection`), `post.object.selection.<selection>` (`none`, `top_k`, `nms`) | | | |
| D5 | Score activation: sigmoid inside the graph or on the host (`score_activation`) | | `post.object.decode`, `post.object.selection.top_k` (`score_activation`) | | | |
| D6 | Score source and class source (`score_field`, `scores_output`, `class_field`, `class_logits_output`) | | `post.object.decode`, `post.object.selection.top_k` (`class_logits_output`) | | | |
| D7 | Thresholds from the upstream test config: NMS IoU, NMS score and the box-size filter (mmdet `min_bbox_size`), final confidence | | `post.object.selection.nms` (`nms`), `post.object.decode` (`min_box_size`, `min_score`) | | | |
| D8 | Threshold comparison (`>` or `>=`), the dtype of the comparison, and the tie order | | `post.object.decode` (Selection behaviour) | | | |
| D9 | Row limits: graph-final row count (`max_detections`), `top_k`, `nms.post_nms_top_k` | | `post.object.selection.none`, `post.object.selection.top_k`, `post.object.selection.nms` | | | |
| D10 | Classes: `object.classes` (the class names in model index order) and `object.decode.keep_classes` (the classes that the host keeps). A model with no class source (no `class_field` and no `class_logits_output`) has exactly one class (`V-post.object.decode-9`). | | `post.object.decode` | | | |
| D11 | Unprojection of boxes and keypoints to the source image (the inverse of the resize method) | | `post.unprojection`, `pre.resize.<method>` (`letterbox`, `stretch`, `fit`, `none`, `affine_crop`) (Inverse), `post.keypoint.decode.<method>` (`simcc`, `coordinate`) | | | |
| D12 | Box clamp to the source image (`clamp_boxes`, default `true`) and the box-size filter (`min_box_size`, no default). The spec clamps each `x` to `[0, W]` and each `y` to `[0, H]` of the source image: compare the upstream bounds. Write what the upstream does with a box that has no area or a small area. An upstream area filter maps to `min_box_size`. | | `post.object.decode` | | | |

### Pose

- Write `point_names` in the native output order of the model: the i-th name is the i-th keypoint
  that the model gives. Do not reorder the names.
- `point_names` (row K2) must equal the point names of the landmark schema of row K11.
- If the model has no `keypoint_detector` role, write `not used` in every row.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| K1 | Estimator type (`keypoint.estimator_type`) | | `post.keypoint.schema` | | | |
| K2 | `point_names` in native output order | | `post.keypoint.schema` (`keypoint.point_names`) | | | |
| K3 | Skeletons: named skeletons and their edges | | `post.keypoint.schema` (`keypoint.skeletons`) | | | |
| K4 | Output geometry (`keypoint.geometry`: `2d` or `3d`, required), decode method (`simcc` or `coordinate`) and its parameters (`coordinate_space`, `depth_unit`) | | `post.keypoint.schema` (`keypoint.geometry`, `keypoint.decode`), `post.keypoint.decode.<method>` (`simcc`, `coordinate`) | | | |
| K5 | Keypoint axis and keypoint count of each pose output | | `post.keypoint.schema` (`keypoint_axis`, `keypoint_count`) | | | |
| K6 | Bottom-up row alignment: pose row `q` belongs to detection row `q` | | `post.keypoint.bottom_up` | | | |
| K7 | Keypoints packed into the detection row (`packed_keypoints`) | | `post.keypoint.bottom_up` | | | |
| K8 | Keypoint score: its source, and its activation. The spec says that a packed keypoint `score`, and the `score` component of a `keypoint_coordinates` output, is already activated. The spec has no field for a keypoint-score activation: if the host must activate the scores, the verdict is `gap`. For a `keypoint_coordinates` output with a score, the sidecar value is its `components` list. If the output gives no keypoint score, write `none` as the sidecar value. The verdict is `exact`: the heading "Decoded keypoints" gives the score. | | `post.keypoint.decode.<method>` (`simcc`, `coordinate`), `post.keypoint.bottom_up`, `post.keypoint.schema` (Decoded keypoints) | | | |
| K10 | Overlay (optional) | | `post.keypoint.overlay` | | | |
| K11 | Landmark schema (`keypoint.landmark_schema`, required): a name of the registry in `skellytracker/core/model_zoo/landmark_schemas/` of skellytracker, or `new` and the source of the convention. For `new`, write `landmark_schemas/<name>.yaml` in your payload, with its canonical mapping; a face schema has none (skellytracker ADR-23F5), and a schema with only crop-only groups has none. Mark each group whose points only place the crop of a later model with `crop_only: true`. | | `post.keypoint.schema` (`keypoint.landmark_schema`), `post.keypoint.landmark_schema`, `post.keypoint.canonical_mapping` | | | |
| K12 | Score map of a `simcc` model (`sizes.<size>.score_map`, required in each size): the pair `a`, `b` of each size, the group pairs and the required `fit`, from the fit procedure `score-map-fit-v1` on a labelled validation set that the weights did not train on: a dataset of the landmark schema of the model, or a mapped dataset. Give the check-split ECE of each size. Give the fp16 check of each size on each deciding EP: the EP key, the check-split ECE of fp16 and of fp32, and the 99th percentile; or `to run` with the reason, which is not a pass. A result on another GPU EP is a record: give it with the GPU, its driver version and the versions of ONNX Runtime and of the EP ([ADR-S6PW](../decisions/entries/S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md)). Give the source of the sigmas, of the validity flags and of the mapping: a repository, a file and a commit, or a file and its SHA-256. Give each unannotated point: a point with `v > 0` in no person record, or a point that the mapping does not give. The sidecar lists them in `fit.unannotated_points` (skellytracker ADR-F067; [ADR-741C](../decisions/entries/741C-score-map-fit-generic-set.md)). | | `post.keypoint.score_map` | | | |
| K13 | Keypoint clamp to the source image (`keypoint.decode.clamp_keypoints`, default `false`): write whether the upstream clamps each keypoint after the unprojection, and its bounds. The spec clamps `x` to `[0, W]` and `y` to `[0, H]` of the source image. A sidecar without the field does not clamp the keypoints. The value `true` is valid only with the resize method `letterbox`, `stretch` or `none`: with another method, an upstream clamp is a `gap`. | | `post.keypoint.schema` | | | |
| K14 | Crop score of a top-down model (`semantic: crop_score`, `keypoint.decode.min_crop_score`, required with the output): write the output name, where the graph applies the activation, the upstream threshold and its comparison (`>` or `>=`), and what the upstream does with an instance below it. The spec has only a value in `[0, 1]` that the graph activates, and the strict `>`. | | `post.keypoint.schema` | | | |
| K15 | Binary class of a top-down model (`semantic: binary_class`, `keypoint.binary_class`, required with the output): write the output name, the two class names and the measurement that shows which class a value above `0.5` is, on labelled images that are not mirrored. | | `post.keypoint.schema` | | | |
| K16 | Depth `z` of a `3d` model (`keypoint.decode.depth_unit`): write the root of `z` (a point name, or "not a point"), the sign, the constant that the graph divides `z` by, and whether the upstream scales `z` with the crop. With `depth_unit: pixel`, the graph gives `z` in the scale of `x` of the model input, and the host scales it to the source image as it scales `x`. A constant divisor of `z` is a step of the graph of the file. A model whose `z` must stay in the scale of the model input is a `gap`. | | `post.keypoint.schema` | | | |

### License

Source: the license of the weights, the upstream training config, the config of each checkpoint that
the training started from, and the license page of each dataset. Read the headings "Fields" and
"Behaviour" of `common.license` (skellytracker ADR-7F6X).

- All sizes share the `license` block. If two sizes differ in license or in training data, they are
  two families.
- A license page of the weights or of a dataset is primary evidence. Give its URL and the date that you read it (skellytracker ADR-V8FK).
- A page or a README of the owner of a dataset is enough evidence for the license and the contents of that dataset (skellytracker ADR-A2CW).
- Write `unknown` only after research that finds no answer. Each reason names each source that you
  checked, and the date.
- A host does not change its inference for this block. These rows need no parity run.

| # | Property | Upstream evidence (file and line, or config key) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| LC1 | The `license` mapping and its keys: `model` and `training_data`, and `training_data_unknown_reason` only with `training_data: unknown` (`V-common.license-1`) | | `common.license` | | | |
| LC2 | License of the weights (`license.model`): an SPDX license expression, and its `url`. `license.model.id` must not be `unknown` (`V-common.license-2`, `V-common.license-3`, `V-common.license-5`). If research finds no license of the weights, the verdict is `gap`, and the model gets no sidecar and no proposal (skellytracker ADR-V8FK). | | `common.license` | | | |
| LC3 | The datasets of the training run (`license.training_data`, `use: training`): one entry for each dataset of the upstream training config (`V-common.license-6`, `V-common.license-7`). For a dataset with no primary evidence: `unconfirmed_reason` in the sidecar, and in the evidence column each place that you checked, for each size ("Rules" in `model-sidecars/model-addition-workflow/rules.md`). | | `common.license` | | | |
| LC4 | The datasets of each checkpoint that the training started from (`use: pretraining`). Follow each start checkpoint to the end of its chain, for example through the backbone `init_cfg` or `load_from`. A distillation teacher counts as a start checkpoint (skellytracker ADR-1BS2) (`V-common.license-7`). A model that made labels for this training also counts, when the publisher clearly says so. If this is not clear, name the doubt in `unconfirmed_reason` ("Labels that another model made" in `model-sidecars/common/license.md`). For a dataset with no primary evidence: `unconfirmed_reason` in the sidecar, and in the evidence column each place that you checked, for each size ("Rules" in `model-sidecars/model-addition-workflow/rules.md`). | | `common.license` | | | |
| LC5 | License of each dataset (`license.training_data[].license`): an SPDX license expression. A `LicenseRef-<name>` id needs a `url` (`V-common.license-2`, `V-common.license-3`). In the evidence column, give the version of the SPDX License List that you checked against. | | `common.license` | | | |
| LC6 | Each `unknown` value and its reason: a license object with `id: unknown` and `unknown_reason`, or `training_data: unknown` and `training_data_unknown_reason` (`V-common.license-4`, `V-common.license-6`) | | `common.license` | | | |

### YAML

These rows are rules for the sidecar file. In the evidence column, cite the exporter code that writes
the value. The sidecar value is what the sidecar must contain. Follow "Values that the exporter
chooses" in [Verdicts](#verdicts).

| # | Property | Evidence (exporter code that writes the value) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| Y1 | `batching.batch` is the int `3`, the int `1` or the string `dynamic`, once for the sidecar (`V-common.sizes_and_artifacts-12`). Each size has `onnx.precision_artifacts` and `onnx.output_shapes`. | | `common.batching` (`batching.batch`), `common.sizes_and_artifacts` (`sizes.<size>.onnx`) | | | |
| Y2 | `schema_version` is the open target as a quoted string, for example `"2.0.0-alpha.2"` (`V-format.versioning-1`). Without the quotes, YAML can read the value as a number. | | `format.versioning` | | | |
| Y3 | Each size contains only `input.shape`, `input.resize.target_size`, `onnx` and `score_map` | | `common.sizes_and_artifacts` | | | |
| Y4 | No `null` values. A sidecar omits an optional field that has no value (heading "Behaviour" of `format.composition`). | | `format.composition` | | | |
| Y5 | Each `$ref` path resolves and stays inside `{sidecar_root}`. The sidecar has no `base`. | | `format.composition` | | | |
| Y6 | Each key is a key that the spec defines (`V-format.composition-5`). A key that the spec does not define is invalid, for example the removed keys `requires_nms`, `preserve_aspect_ratio`, `may_include_non_person_classes`, `input.layout`, `base` and `batch_artifacts`. | | `format.composition` | | | |
| Y7 | A top-level `source`; a `sha256` on every `$ref` and every `filename` artifact; UTF-8 without BOM; LF line endings | | `common.identity` (`source`), `format.composition` (Reference hashes), `common.sizes_and_artifacts` (`sha256`) | | | |

Row Y7: a sidecar must have these fields, UTF-8 without a BOM and LF line endings. If the
exporter does not write them yet, the verdict stays `exact`. Write the exporter defect in the last
column. This row does not stop the intake. The exporter must write the fields and regenerate its
sidecars.

Publish a sidecar only when "Publishing" in
`model-sidecars/model-addition-workflow/validation-and-publishing.md` allows it.

### Path in the storage layout

The storage layout of the spec starts at `{sidecar_root}`. In an exporter, the export root has that
role. Write the path under the export root.

| # | Property | Evidence (exporter code that writes the file) | Section ID (the `id` in the section file's front matter) | Sidecar value | Verdict | What differs or what is missing |
|---|---|---|---|---|---|---|
| L1 | Sidecar path: `<export root>/detectors/object_detectors/{family}/{model_id}.yaml` for the `role` `[object_detector]`, where `{family}` is the `model_id`; or `<export root>/detectors/keypoint_detectors/{family}/{group}/{model_id}.yaml` for a `role` with `keypoint_detector`, also with both roles (`V-common.identity-9`), where `{group}` is `hand`, `face`, `body`, `wholebody` or a keypoint set with its keypoint count (`wholebody133`) | | `format.file_layout` (Storage layout) | | | |
| L2 | The ONNX files are in the same folder as the sidecar | | `format.file_layout` (File pairing rules) | | | |

A folder that is not a group, for example `body7`, does not conform: 7 is not a keypoint count of RTMO. If the exporter writes to such a
folder, the sidecar value is still the spec path. Write the path of the exporter in the last column
as an exporter defect. The verdict of row L1 stays `exact`.

If the storage layout has no branch for the role of the model (a new role), the verdict of row L1 is
`gap`. The proposal that adds the role also adds the branch (`format.file_layout`, heading "Storage
layout").

### Steps outside the model contract

Write one row for each upstream step before or after the runtime contract of this model. Also write
one row for each test-time augmentation that runs the runtime contract more than once and combines
the results, for example the flip test of mmpose. Also write one row for each value that the upstream
decode computes in addition to the final outputs, when the sidecar does not declare it and it changes
no final output (skellytracker ADR-R6J9). Phase 1
(`model-sidecars/model-addition-workflow/phase-1-intake.md`) gives the verdict `out of scope`,
examples and what to do with such a row. In the last column, tell which kind of step the row is. If
the upstream has no such step, write `none` in row X1.

| # | Property | Upstream evidence (file and line, or config key) | Section | Sidecar value | Verdict | What the step does |
|---|---|---|---|---|---|---|
| X1 | | | none | `not used` | `out of scope` | |

## The sidecar

Fill in this section when no row is blocking (step 5 of phase 1). Step 5 gives the rules for the
sidecar and for an `unverified` row. Name each `unverified` row in the table below.

If a row is blocking, write `skipped` in each cell, with the row, for example
`skipped (row T4a is near-miss)`. Write `none` in the draft block. The proposal of the row holds the
YAML excerpts (part 2) and the parity plan (part 5).

| Item | Value |
|---|---|
| Sidecar file in the exporter repo (`<export root>/detectors/...`) | |
| Exporter code that writes it (file and function) | |
| Is the file tracked in git? (`yes` or `no`) | |
| Export command | |
| Differences from the spec reference example of the same family (or `no example`) | |
| Rows that are `unverified`: the draft uses the value that you expect (or `none`) | |

**Draft.** If you cannot change the writer code yet, write the exact YAML of the draft in the block
below (step 5 of phase 1). If the writer code writes the sidecar, write `none` in the block.

```yaml
```

## Validation checklist

If a row of the property table is blocking, write `skipped` in the Result column of each group row.
Then go to [Parity proof](#parity-proof).

If a row is `unverified` and no row is blocking, walk the checklist on the draft. Add
`(provisional: row <#>)` to each result that depends on an `unverified` row.

Walk the validation rules as "Validation" in
`model-sidecars/model-addition-workflow/validation-and-publishing.md` says. It also gives the
result of `V-format.versioning-1` and of `V-format.versioning-2`. For `V-format.versioning-1`, check
the value against the version headings under "Revisions" in `model-sidecars/changelog.md`. Then
run the checks of the exporter.

You can check the sidecar with `load_sidecar` of `skellytracker/core/model_spec/loader.py` and
`check_sidecar` of `skellytracker/core/model_spec/rules.py`, at the skellytracker commit of the
package in the header. These functions do not check each rule: `implemented_by` and `status` in
the front matter of each section give the package checks. Do not use the old loader
`skellytracker/core/sidecar/`: it rejects each `schema_version` of spec 2.0.0.

So walk the checklist by hand where the package and the checks of the exporter do not cover a rule.

The pre-filled rows are group headers. Under each group, add one row for each rule that you checked.
Write its rule ID (`V-<section-id>-<n>`). Write `not used` for a group that the sidecar does not use.

| Group | Rule ID (`V-<section-id>-<n>`) | Result (`pass`, `fail`, `not used`, `n/a until a final release loads the target` or `skipped`) | How checked (script and commit, or by hand) |
|---|---|---|---|
| Identity and composition (`format.versioning`, `format.composition`, `common.identity`) | | | |
| License (`common.license`) | | | |
| Sizes and artifacts (`common.sizes_and_artifacts`, `common.batching`) | | | |
| Input, resize, normalization (`common.input`, `pre.*`) | | | |
| Outputs (common) (`common.outputs`) | | | |
| Detection (`object_detector`: `post.object.*`) | | | |
| Pose (`keypoint_detector`: `post.keypoint.*`) | | | |
| Overlay (`post.keypoint.overlay`) | | | |

**Checks of the exporter.**

| Check | Script or command (path and commit) | Result |
|---|---|---|
| | | |

## Parity proof

This proof is for the sidecar of this intake. The full rules are in the model addition workflow
(`model-sidecars/model-addition-workflow/parity.md`, heading "Parity").

- If a row of the property table is blocking, write `skipped` in each cell of the tables below. Each
  proposal has its own parity evidence in its part 5.
- If a row is `unverified` and no row is blocking, fill in the tables for the draft. Mark
  each result that depends on an `unverified` row as provisional.
- If you cannot run the check, write `to run` as the result, and give the reason. Fill in each cell
  that does not need a number: the gates, the test images, the upstream reference, the script and the
  command. Write `to run` in each cell that needs a number.
- If you do not know the path or the commit of the script, write `unknown (<reason>)` in its cell.

Run the ONNX model. Do the preprocessing and the decode exactly as the sidecar declares. Compare the
result with the upstream library.

- The code that applies the sidecar is the host implementation of each section in the exporter.
  Write it from the spec text.
- If a section has test vectors (`model-sidecars/vectors/`), the host implementation must first
  pass each numeric case of each mode that the model uses. Write `not used` for each other case.
  Record the result of each section in `vector-runs.yaml` of the `model` bundle, as "Payload" in
  `model-sidecars/model-addition-workflow/hand-over.md` says (skellytracker ADR-ESP4).
- When your ONNX host is the skellytracker package, you have no host implementation. Write that
  here. Write no `vector-runs.yaml` (`skellyspecs` ADR-GNN5).
- If a reference implementation of a section exists (`model-sidecars/reference/`), use it or match it.
- If no reference implementation of a section exists, add the reference-implementation step to your
  plan (see [Proposals and reference files](#proposals-and-reference-files)).
- Set each gate before the run.
- Use more than one test image. Each branch of each section that the sidecar uses must run on at
  least one image. A branch that no real image can reach, for example a score `<= 0`, a tie or a NaN
  of a decode, needs no image. Name the branch and its coverage: the vector cases that the host
  passes, or a committed check that runs crafted inputs through the upstream code and compares the
  host bit for bit ("Parity", step 2; skellytracker ADR-R6J9).
- Commit the parity script in the exporter repo. A script that is only in a local plan folder is not
  evidence.

**Host implementation of each section.**

| Section ID (the `id` in the section file's front matter) | Host code (file and function) | Vectors (`pass`, `fail` or `no vectors`) | Reference implementation (`used`, `matched` or `none exists`) |
|---|---|---|---|
| | | | |

**Parity result.**

Commit the parity script in the exporter repo before you run it. A result counts only with the path and
the commit of a committed script. A script that is only in an untracked file is not evidence. If the exporter already has a
parity script for this model, name it and its commit, and record what it does not compare.

| Item | Value |
|---|---|
| Gates, set before the run, their source, and pass gate or control | |
| Test images (paths or dataset IDs), and the branch that each image runs | |
| Branches that no real image reaches, and the coverage of each (vector cases, or a committed check and its commit), or `none` | |
| Upstream reference: library, version, config and command | |
| Chain reference ("A chain reference"): the decision of the user for this reference, the models of the model chain, the pipeline file with its SHA-256, the upstream program with its version and its mode in each part, the inputs with their SHA-256, and each output of the upstream program in each mode of the run, with its port and its model, or with the reason that no port holds it; for a model of two or more model chains, each other model chain with its pipeline file, the model whose manifest has its `chain_check`, and its result; or `none` | |
| Chain run, for each final output: the pairing rule; if the run compares `z` and the class; for each part (`image`, and `stepwise` for a pipeline with an `@prev` input) the limit of each quantity with the decision of the user, the measured value of each quantity, and the number of instances of each side and of pairs; for a final output with no part `stepwise`, the reason, the decision of the user, and each value that a loop step of that final output reads. Then each copy check and the same-frame check, when the user set its limits: the steps that the copy does, or each port that gets the output of the upstream program; the decision of the user with the limits, the measured value of each quantity, and the same three numbers. For each final output with no part `stepwise`: the decision of the user on a same-frame check, or that the user set no limits for one; and each final output that has no same-frame check because a step reads a point that the upstream program does not give. Then the result, or `not applicable`. Write `to run` while the user has not set a limit of a final output in a part | |
| Negative controls of the chain run: each value that the run must prove (of a sidecar, of the pipeline file, and each constant of a step that the export put into a graph), its wrong value, and the measured quantities of the control for each final output in each part where it ran, or `not applicable`. Start with the count: `N of M controls fail`. For each control that fails in no part, the source check: the file and the line of the upstream source, the value there, and the numbers on the inputs that the control changes. For a value with no control: the check that it has in place of a control | |
| Export error: the ONNX file on the upstream tensor, compared with the upstream model. For each file and each kind of value: the 95 % point, the largest value and the detections of one side only. Also the thread count of the ONNX run. For a drift run, also the 95 % points of the drift, the float16 mode, the device and the thread count | |
| Preprocessed input: maximum absolute difference for each image (expect 0; if not 0, the cause; `not applicable` with a chain reference) | |
| Row count for each image: sidecar path and upstream | |
| Boxes, scores and classes in source-image coordinates (`object_detector` role): metric and value | |
| Keypoints and keypoint scores in source-image coordinates (`keypoint_detector` role): metric and value | |
| Final outputs of another role (Parity, step 5): output, metric and value | |
| Result (`pass`, `fail`, `to run` or `skipped`) | |
| Script path in the exporter repo | |
| Exporter commit of the script | |
| Command | |

## Batch conversion check

Do the batch-conversion check in step 1b of phase 1. Follow "Batch-conversion check" in
`model-sidecars/model-addition-workflow/batch-conversion-check.md`. Choose the published batch
form as "Publishing" in `model-sidecars/model-addition-workflow/validation-and-publishing.md`
says. "Manifest" in `model-sidecars/model-addition-workflow/hand-over.md` gives the meaning of
each field. Put the output folder in your payload as `batch/`.

| Item | Value |
|---|---|
| Verdict (`converts`, `does not convert`, `not applicable` or `to run`) | |
| Forced fallback form (`batch_forced`: `1`, `dynamic` or `null`) and the reason of the person who runs the exporter | |
| No static graph (`no_static_reason`): why the model cannot export a static graph, or `null` | |
| Reason, for `to run` (`missing-verification-batch`, `host-runtime-cannot-load` or `no-signal`) | |
| Failed (size, precision, `N`) tuples, for `does not convert` | |
| Published batch form (b3, b1 or `dynamic`) | |
| Dynamic check (V6) of each `dynamic` file: `pass`, `fail`, `to run` or `not used` | |
| Command, skellytracker commit, and the onnx and onnxruntime versions of `report.json` | |

**Opset and GPU placement.** Follow "Opset and GPU placement" in
`model-sidecars/model-addition-workflow/validation-and-publishing.md`
([ADR-CTZ9](../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md)).
In the fp16 checks, the deciding EPs of the package are `cuda`, `trt-rtx` and `coreml`. `directml`
is a GPU EP that is not a deciding EP: the result of an fp16 file on it is a record
([ADR-S6PW](../decisions/entries/S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md), item 5).
An fp32 file must pass on `trt-rtx`, `cuda` and `directml`
([ADR-JVH3](../decisions/entries/JVH3-an-fp32-file-passes-on-three-gpu-eps-before-it-is-published.md)).

| Item | Value |
|---|---|
| Opset of each ONNX file | |
| Newest opset that the export tool and the pinned ONNX Runtime both support | |
| Each opset that you tried, with its count of nodes on the CPU EP for each EP | |
| Reason for an older opset, or `none` | |
| Nodes on the CPU EP for each fp32 file and each fp16 file, GPU EP and batch form (count and op types), or `to run` with the reason | |
| How you got the counts (tool, ONNX Runtime version, EP pack version) | |
| fp16 against fp32 for each fp16 file and deciding EP: the EP key, the count of the inputs, the count of the pairs, the mean of `\|fp16 - fp32\|` for each kind of score (the limit is 0.05), the share of the detections and the share of the keypoints that fail, each with its counts (the limit of each is 10 %), the count of the lost inputs (the limit is 0), and the result, or `to run` with the reason. A result on another GPU EP is a record: add the model of the GPU, the version of its driver, and the versions of ONNX Runtime and of the EP | |
| fp32 on a GPU EP against fp32 on the CPU EP, for each fp32 file on each of `trt-rtx`, `cuda` and `directml` with an NVIDIA GPU: the values of the row above with the same limits, the size of the batch, the model of the GPU, and the result, or `to run` with the reason | |
| Overflow test of each fp16 file: the largest absolute value of a twin in the fp32 run and its tensor (the limit is 32752), and each float16 tensor with no twin | |

## Proposals and reference files

**Proposals.** Write one row for each proposal. Write each proposal with the change proposal template
(`model-sidecars/templates/change-proposal.md`).

| Intake rows | Issue, and its spec PR (or `none yet`) | Proposed section ID (the `id` in the section file's front matter) | New or changed section | Depends on (issues or PRs, or `none`) |
|---|---|---|---|---|
| | | | | |

**Reference implementations.** Do the reference-implementation step before the final verdict. Do it
for every verdict. Skip a section as "When to do the step" in
`model-sidecars/model-addition-workflow/reference-implementations.md` says. For each other
section, do "The step" in the same file. Write one row for each section in the table below. If the
host code is not committed yet, write `to run` in the table (skellytracker ADR-ESP4). Write each
departure of the host code from the section text, or `none`, as step 1 of "The step" says.
From the 2.0.0 pre-release, the pinned skellytracker release is the host. Skip this step, and write
`none (pre-release host)` below (skellytracker ADR-6J8E).

| Section ID (the `id` in the section file's front matter) | Host code (file, function and commit) | Reference file in your payload (`reference/<section_module>.py`) | Vector result | Parity result unchanged (`yes`, `no` or `to run`) | Departures of the host code from the text (or `none`) |
|---|---|---|---|---|---|
| | | | | | |

## Final verdict

Write the final verdict as "Final verdict" in
`model-sidecars/model-addition-workflow/phase-1-intake.md` says. "Blocking rows" in the same file
tells which row is blocking.

| Item | Value |
|---|---|
| Verdict (`describes`, `does not describe` or `pending`) | |
| Batch conversion (`batch_conversion` of the manifest, and its reason for `to run`) | |
| Reason (one sentence) | |
| Missing evidence and runs: each `unverified` row and the evidence that it needs, and each result that is `to run` (or `none`) | |
| Accepted near-misses: each row, with its upstream chain, the acceptance and who gave it, and the measured effect on the final outputs. For another score of the upstream as the score of the row: the file and the line where the upstream keeps or orders its detections by it, and the mean and the largest difference from the score that the upstream reports. For a step that adds or removes a detection: each row, with its image, class, box, score and the step that causes it (or `none`) | |
| Training data that is not confirmed: each dataset with its sizes (or `none`) | |
| `out of scope` rows to tell the user | |
| Spec defects that you found and did not propose (or `none`) | |
| Notes and questions to the maintainer (or `none`) | |

Then run `pack --dry-run`. If the verdict is `describes`, submit the model.
