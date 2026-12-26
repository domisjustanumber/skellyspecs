# Open work

This file holds the open work of the [decision log](README.md) of the sidecar spec: the repository
state of the spec and the spec defects. Read the items that apply to your task. The other
repository state is in the root [open-work.md](../../decisions/open-work.md).

## Repository state

- `model-sidecars/post/keypoint/canonical-mapping.md` links to the VRM specification by the branch `master`. A
  rewording PR must pin the two links to a commit.
- Open items of the resize limit ([ADR-J1HK](entries/J1HK-resize-pixel-tolerance.md)):
  - The evidence commits of the GPU preprocess path have no permalink, because the branch is not
    pushed. They are secondary sources until then.
  - No session opened the ONNX and OpenCV permalinks of part 1 of the record.
  - A `float32` resize or warp on the GPU needs a sampler that keeps its position accuracy on a
    large frame. Until then, the package graph refuses `compute_dtype: float32` with `linear` or
    `cubic`. The table gives the max difference against the CPU path (0-255 scale, limit 0.05):

    | Method, interpolation | 1280x720 | 1920x1080 | 3840x2160 |
    |---|---|---|---|
    | `fit`, `linear` | 0.040 | 0.063 | 0.132 |
    | `fit`, `cubic` | 0.052 | 0.077 | 0.200 |
    | `affine_crop`, `linear` | not measured | 0.041 | 0.134 |
    | `affine_crop`, `cubic` | not measured | 0.049 | 0.153 |
    | `letterbox`, `linear` | not measured | 0.021 | 0.056 |
    | `letterbox`, `cubic` | not measured | 0.025 | 0.045 |
    | `stretch`, `linear` | not measured | 0.021 | 0.047 |
    | `stretch`, `cubic` | not measured | 0.027 | 0.053 |

    The target is 416x416 for `fit`, `letterbox` and `stretch`, and 256x192 for `affine_crop` (three
    ROIs, one of them turned). The frames are noise images. The runs used the CPU EP, onnxruntime
    1.31.1 and OpenCV 5.0.0. Nobody measured the GPU EPs at these sizes. For `GridSample`, the
    cause is the float32 normalized coordinates: a grid computed in float64 and cast once to
    float32 still gave 0.072 (`linear`) and 0.106 (`cubic`) for `fit` at 3840x2160. OpenCV itself
    differs from an exact float64 `linear` warp by 0.022 at 1920x1080. The cause for `Resize` is
    not established. (`test_preprocess_graph.py` and scripts outside the repository) These runs
    predate the move to onnxruntime 1.30.0. A repeat on the pinned versions is open work in the
    root [open-work.md](../../decisions/open-work.md).
  - The `trt-rtx` pack is outside the ONNX Runtime range that NVIDIA tested.
  - One run of the race script hung at the process exit after it printed all results. One rerun
    did not hang. skellytracker ADR-C6A5
    records an exit hang of the `cuda-cu13` 0.3.0 plugin. No stack of the race script hang exists.
  - Try `area` as ONNX nodes after the measurement step of the GPU preprocess path:
    `AveragePool` for integer factors, and two `MatMul` nodes with weight tables for fractional
    factors. This is an inferred idea. No test or measurement supports it.

## Re-export requests

This heading holds at most one item
([Re-export requests](../model-addition-workflow/hand-over.md#re-export-requests);
skellytracker ADR-C0YD).

No item is open. The item "Rebuild of each example" closed when the content commit of
[ADR-NBG2](entries/NBG2-license-and-training-data-without-the-deferred-examples.md) landed the
`rtmw-wholebody133` export copy, the last example that stays
(skellytracker ADR-YS4C). The item
"Re-export of `rtmw-wholebody133`" closed when the commit "Land the face edges and the face overlay
part of the rtmw-wholebody133 example" landed version 5 of its bundle.

## Points that wait for the user

The user accepted one question for each of these entries on 2026-12-25. Each point below is text
of a session that the question did not hold. The user confirms it or changes it.
[ADR-2GS8](entries/2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) holds the texts that changed after the reviews.

- **fp16 against fp32 on a GPU EP: the definitions of the comparison**
  ([ADR-V59Y](entries/V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md)). The user accepted the two limits. Not confirmed: the words "each
  GPU EP that you can run"; the two shares (detections, keypoints); the pairs (one to one, the
  same class, the largest IoU first, an IoU above 0; the instances of one crop); no keypoint
  threshold; the four kinds of score; which box diagonal applies; the inputs; a file with no
  pair fails; a share with no position passes; the record in the intake. The move limits are
  of the user: the question of the same round gave them ("A keypoint moves too far beyond 1
  percent of the box diagonal or 1 px, whichever is larger. A box counts when it overlaps by
  less than 0.9 and also moves more than 1 px."). No exporter ran each of these definitions: one run
  used a keypoint threshold of 0.4, and one used a detector threshold that is not of the
  sidecar. The comparison has no limit for a depth value `z`: the known user is the hand model
  of Qualcomm-Exporter, and no measurement gives a limit.
- **A different hash of input B**
  ([ADR-492R](../../decisions/entries/492R-the-bundle-holds-the-script-and-the-hashes-of-input-b.md)).
  Not confirmed: the keys of `inputs.yaml`, the sentence "The script must give the same bytes on
  each run", the sentence on an open bundle, and the result of a different hash (now: not a
  failure).
- **The rounding allowance and the IoU case**
  ([ADR-2XB7](entries/2XB7-rounding-allowance-of-the-final-check.md)). Not confirmed: the
  allowance does not apply to the IoU case of a row that only one side keeps. The user did not
  judge the condition of the acceptance after the fact that ADR-2GS8 gives.
- **The keypoint gate in whole bins**
  ([ADR-DF79](entries/DF79-the-keypoint-gate-compares-whole-bins.md)). Not confirmed: the
  inverse in float64, the rounding to the nearest index, and the failure of a result that is
  more than 0.01 from an integer. An exporter asks for a second source of the upstream index:
  the raw output of the upstream library, which needs no geometry. For 7,049 points in each of
  five sizes, the index from the stored final value is within 0.0036 bins of an integer and
  equals that index. The array file has no array for it: `<person key>__peak_bin_<output name>`
  is the bin of the ONNX file. A new array is a change of the parity file format.
- **The replicate border of an affine crop**
  ([ADR-F6AT](entries/F6AT-replicate-border-of-an-affine-crop.md)). Not confirmed: the names
  `crop_policy.border_mode`, `constant` and `replicate`; the border applies before the
  interpolation, as OpenCV does it; and `crop_policy.pad_value` must be absent with `replicate`.
- **The scope list and the models of Qualcomm-Exporter.**
  [Scope of this revision](../changelog.md#scope-of-this-revision) says that Qualcomm-Exporter
  is out of scope until that library is complete (`model-sidecars/changelog.md:19`), and that
  the spec adds only the features that a model of the list needs (`:30`). Step 17 of
  procedure B of the skill `change-sidecar-spec` says to add a model that needs an accepted
  change to the list (`.agents/skills/change-sidecar-spec/SKILL.md:219`). The two features of
  ADR-AWT7 and ADR-F6AT are for the palm detector and the hand model of that exporter. No
  session changed the list. The user decides: the models join the list, or the sentence on
  Qualcomm-Exporter stays and the list has an exception.
- **The keypoint clamp**
  ([ADR-T862](entries/T862-keypoint-clamp-to-the-source-image.md)). The user accepted the clamp
  field. Not confirmed: the order of the clamp with a coordinate that is not finite (item 4),
  and the scope of the field with `V-post.keypoint.schema-13`: each decode method, and only
  the resize methods `letterbox`, `stretch` and `none` (item 6). Open question of the user:
  whether the YOLO26 pose pipeline of skellytracker sets the field to `false`.
- **The fit record of a score map**
  ([ADR-741C](entries/741C-score-map-fit-generic-set.md)). The user accepted the required
  fit record. Not confirmed: the fit set of each landmark schema and its parts (items 1 to
  3), `V-post.keypoint.score_map-7` and `-8` with the two conditions of `-8` (item 5), and
  items 6 and 7.
- **The home of a sidecar with both roles**
  ([ADR-708M](entries/708M-home-of-a-sidecar-with-both-roles.md)). The entry is `proposed`. No
  answer of the user exists for it: the user accepts it or refuses it.
- **The weighted merge**
  ([ADR-AWT7](entries/AWT7-weighted-merge-of-the-nms-selection.md)). Not confirmed: the names
  `nms.method`, `hard` and `weighted`; the mean of the keypoints, which the question does not
  name; the five points where the text does not follow the source (equal scores, a first row
  with no area, float64, the strict `nms.score_threshold` with `post_nms_top_k` and a NaN
  score, the corners in order); and the rule that a sidecar with `weighted` has no
  `class_field` and only packed keypoints with `x` and `y`.
- **Parity on the input tensor, and of a top-down coordinate model**
  ([ADR-V2EK](entries/V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md)).
  The user accepted the references of the two hand models. Not confirmed, as generic text of a
  session, and asked: the two conditions of such a reference; the results `fail`, `no result`
  and `pass`, and the record `input_environment`; the channel order and normalization check
  and its limit of 0.01 grey levels; the key `upstream_functions` and the permitted steps of
  the parity script; float64 for a function after the model, for `__roi` and for
  `__final_keypoints`; the Inverse of the sidecar in the parity script; the ROIs from the
  author; that the final arrays hold the crop score, the class value and the depth of the
  upstream model; the raw limit of a coordinate output; no rounding allowance for a depth; the
  first row of a cluster by the nearest score. A pair with a changed cluster has no allowance,
  and the rounding allowance of
  [ADR-2XB7](entries/2XB7-rounding-allowance-of-the-final-check.md) does not change: the
  measurements are secondary, and no host ran the weighted merge. The two models have four
  differences from the preprocessing of the library. The user accepted two by name: the input
  range of the palm detector
  ([ADR-59Y4](entries/59Y4-input-range-of-the-palm-detector.md)) and the border of the hand
  model ([ADR-F6AT](entries/F6AT-replicate-border-of-an-affine-crop.md)). Asked: the resize of
  the palm detector (`area` and `half_up`; the library has a bilinear filter and rounds the
  size down), which no word of the user names, and the crop corners of the hand model at 256,
  where the library has 255: the user accepted that difference from the graph of 2020, not
  from the library.
- **The parity arrays of a one-stage model**
  ([ADR-5DVQ](entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)). Not
  confirmed: with no score array, a keypoint that is missing on one side fails (item 6); a
  column of no kind uses the smallest limit, and one number stays valid (item 8); the rows that
  cross `min_score` (item 9).

## Choices to revisit

- **The float32 score activation.** The host computes `score_activation` in float32
  ([Top-k selection](../post/object/selection-top-k.md#behaviour) step 1), as upstream rfdetr does.
  A float32 `exp` differs by a few ulps between libraries and devices, so two conforming hosts can
  keep different detections near a threshold: 2 to 3 of 80,008 logits in the probe. The other
  option is a float64 activation, rounded once to float32: each host then gives the same score.
  skellytracker ADR-XXZ8 gives
  both options, the evidence and the edits of a change.

- **The steps of the hand graph of MediaPipe of 2020 that the sidecar steps do not have.** The
  user decided that the hand models follow that graph, and that a step becomes a feature only
  when the user says so. Two steps are features now: the weighted merge of the palm rows
  ([ADR-AWT7](entries/AWT7-weighted-merge-of-the-nms-selection.md)) and the replicate border
  of the crop ([ADR-F6AT](entries/F6AT-replicate-border-of-an-affine-crop.md)). Each line is a known
  difference of a hand pipeline of this spec from that graph. The numbers are secondary: entry 1Z5W of
  Qualcomm-Exporter with the script `1z5w_geometry.py` (branch `v2`, local), all 5,000 images of
  COCO val2017, each step alone against a Python port of the graph. They give how far the 21
  points of a hand move, in pixels of the 256 px model input, as median / 95 % / maximum: for
  3,507 hands, then for 334 clear hands. The measurement has no true positions.
  - One linear warp ([Affine crop](../pre/resize-affine-crop.md#behaviour)), not an ROI in whole
    pixels with nearest sampling and a resize: 7.5 / 33.3 / 92.5, then 2.3 / 11.9 / 50.6.
  - ROI corners at `W`, not at `W - 1`: 8.0 / 34.3 / 78.6, then 3.0 / 12.0 / 37.2.
  - The unprojection of the letterbox of the palm detector
    ([Unprojection](../post/unprojection.md#behaviour)): 0.7 / 18.7 / 72.3, then
    0.0 / 6.2 / 44.5. The pixels of the letterbox are the same.
  - The interpolation of the letterbox of the palm detector
    ([Interpolation](../pre/interpolation.md#fields)): the graph uses `area` only to make
    an image smaller, and `linear` to make it larger. A sidecar has one value, and the palm
    detector has `area`. The two differ only for an image with each side below 256 px, thus not
    for a camera frame. Not measured.
  - For comparison, an ROI that moves by 1 source pixel: 7.2 / 30.5 / 84.5, then
    3.0 / 11.0 / 45.8.
  - A palm with a score equal to the threshold 0.7: the graph keeps it, and
    `nms.score_threshold` is strict ([ADR-Q6W6](entries/Q6W6-strict-score-comparisons.md)).
  - Decided, and no difference: the input of the palm detector has values from -1 to 1, as the
    graph gives them ([ADR-59Y4](entries/59Y4-input-range-of-the-palm-detector.md)).
  - The differences of the pipeline are in the entries of the pipeline log
    ([ADR-7HRC](../../tracker-pipelines/decisions/entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md),
    [ADR-NG47](../../tracker-pipelines/decisions/entries/NG47-boxes-from-points-takes-the-box-of-the-instance-source.md)),
    and the depth is in
    [ADR-VW9V](entries/VW9V-depth-of-a-keypoint-in-pixels.md).

## Spec defects

Spec defects found during the spec-build stage. Each one needs a content change to the spec:

- [`letterbox`](../pre/resize-letterbox.md#fields) has no `rounding` value for `floor`, and its
  [inverse](../pre/resize-letterbox.md#inverse) uses the rounded size. The `resize_pad` function of
  `qai_hub_models` 0.64.0 (the MediaPipe person detector) cuts the scaled size with `math.floor`, and
  its inverse divides by the unrounded scale. At the content right edge of a 427x640 source in a
  128x128 canvas, that inverse gives 425 and the spec inverse gives 427. (`qai_hub_models==0.64.0`,
  `qai_hub_models-0.64.0-py3-none-any.whl`, `qai_hub_models/utils/image_processing.py:327-328,
  499-538`; hand calculation)
- The MediaPipe hand landmark model has four outputs: 21 landmarks, a hand flag, a handedness score
  and 21 world landmarks in metres (MediaPipe-Exporter [`docs/mediapipe-whole-body.md:199`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L199), [`docs/mediapipe-whole-body.md:147-151`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L147-L151)). The closed
  `semantic` set of [Outputs](../common/outputs.md#fields) and `V-post.keypoint.schema-7` (one
  `keypoint_coordinates` output for a `coordinate` decoder) let a sidecar declare only the landmarks. MediaPipe
  keeps a hand only when the flag is `> 0.5`. The handedness is the probability of `Right` (label
  item 0) ([`docs/mediapipe-whole-body.md:362-363`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L362-L363), [`docs/mediapipe-whole-body.md:404-408`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L404-L408)). Without the flag, a host gives
  landmarks for a crop with no hand. The landmark wrapper of Qualcomm-Exporter keeps only the
  landmarks ([`qai_catalog.py:358-360`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_catalog.py#L358-L360)).
- [`keypoint.decode`](../post/keypoint/schema.md#keypointdecode) has no field for a divisor of the raw depth. The
  spec has no rule that maps a `pixel` depth to the source image
  ([Unprojection](../post/unprojection.md#behaviour)). MediaPipe computes the depth as
  `z / input_width / normalize_z`. `normalize_z` is 0.4 for the hand graph and 1.0 for the pose and
  face graphs. The projection then multiplies `z` by the ROI width (MediaPipe-Exporter
  [`docs/mediapipe-whole-body.md:141-143`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L141-L143), [`docs/mediapipe-whole-body.md:147-149`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L147-L149)). Qualcomm-Exporter multiplies `z` by the
  input width and writes `depth_unit: pixel` ([`qai_catalog.py:346`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_catalog.py#L346),
  [`qai_sidecar.py:255`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L255)). Thus two hosts can give depths that differ by a factor of 2.5.
- The spec has no role for an ROI refiner model. `V-common.identity-2` allows only `object_detector`
  and `keypoint_detector` ([Identity](../common/identity.md#validation-rules)). The closed `semantic` set
  has no value for ROI points ([Outputs](../common/outputs.md#fields)). The
  [Storage layout](../format/file-layout.md#storage-layout) has no folder for such a model. The
  MediaPipe Holistic hand ROI refinement model gives two points in crop pixels. The host maps them to
  the image and makes a rotated ROI from them: centre `p0`, size `2 * |p1 - p0|`, rotation target
  -90 degrees, then `shift_y` -0.1, `square_long` and scale 1.0. The input ROI of the model comes from
  keypoints of the parent pose model (MediaPipe-Exporter [`docs/mediapipe-whole-body.md:200`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L200), [`docs/mediapipe-whole-body.md:381-394`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L381-L394)).
  A pose estimator with two points describes the tensor, but then a host reads the points as
  keypoints. `affine_crop` crops such a rotated ROI. The border item above still applies.
- A pixel case cannot state a limit on integer values. `agrees` of `tools/vector_form.py` makes two
  integers match exactly, also with `compare.atol`. Part 4 of the change proposal template says that
  a pixel case states its tolerance in `compare`. The vector cases of `pre.resize.interpolation`
  test the check of the resize limit, not two images
  ([ADR-J1HK](entries/J1HK-resize-pixel-tolerance.md)).
