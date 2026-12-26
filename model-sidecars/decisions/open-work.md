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

- **fp16 against fp32 on a GPU EP: the comparison and its limits**
  ([ADR-P55N](entries/P55N-fp16-against-fp32-on-a-gpu-ep-before-the-hand-over.md)). Not decided.
  The limits are withdrawn until one rule passes each healthy file of the three exporters.
  [ADR-D5SZ](entries/D5SZ-overflow-test-of-an-fp16-file-before-the-hand-over.md) gives the overflow
  test, which is a rule, and the forms of the comparison that failed. Also not confirmed: the
  words "each GPU EP that you can run", the inputs, the record in the intake, and the sentence
  on a systematic score shift.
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
  when the user says so. No feature is added now. Each line is a known difference of a hand
  pipeline of this spec from that graph. The numbers are secondary: entry 1Z5W of
  Qualcomm-Exporter with the script `1z5w_geometry.py` (branch `v2`, local), all 5,000 images of
  COCO val2017, each step alone against a Python port of the graph. They give how far the 21
  points of a hand move, in pixels of the 256 px model input, as median / 95 % / maximum: for
  3,507 hands, then for 334 clear hands. The measurement has no true positions.
  - Plain NMS of the palm rows ([NMS](../post/object/selection-nms.md#behaviour)), not the
    weighted NMS of the graph: 7.1 / 36.5 / 81.8, then 4.2 / 14.8 / 55.0.
  - One linear warp ([Affine crop](../pre/resize-affine-crop.md#behaviour)), not an ROI in whole
    pixels with nearest sampling and a resize: 7.5 / 33.3 / 92.5, then 2.3 / 11.9 / 50.6.
  - The constant border of the crop, not a replicate border: 0.0 / 2.7 / 49.6, then
    0.0 / 11.7 / 49.6. Only a crop over the image edge moves: 389 of 3,505 hands. The row
    `crop_policy.border_mode` of
    [Considered and deliberately not added](../changelog.md#considered-and-deliberately-not-added)
    says that only constant borders are used. That graph has a replicate border
    ([`hand_landmark_cpu.pbtxt:20`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/hand_landmark_cpu.pbtxt#L20)).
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
  - A palm with a score equal to the threshold 0.7: the graph keeps it, and `min_score` is
    strict ([ADR-Q6W6](entries/Q6W6-strict-score-comparisons.md)).
  - Decided, and no difference: the input of the palm detector has values from -1 to 1, as the
    graph gives them. On 2026-12-25 the user answered yes to the question "Should the palm
    detector's sidecar feed the model values from -1 to 1, as the 2020 graph does, even though
    Qualcomm's library feeds 0 to 1?". The sidecar format does not change: the range is the
    [normalization](../pre/normalization.md#behaviour) of that one sidecar. The application of
    Qualcomm AI Hub Models gives values from 0 to 1.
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
- `affine_crop` fills the border with a constant. The MediaPipe Holistic hand chain fills the
  border with the edge pixels. It makes its ROI from the wrist, pinky and index keypoints of a body
  pose (MediaPipe-Exporter [`docs/mediapipe-whole-body.md:79-88`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L79-L88), [`docs/mediapipe-whole-body.md:381-399`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L381-L399)).
  Qualcomm-Exporter writes `affine_person_crop` with `expand_ratio: 1.0` as an approximation
  ([`qai_sidecar.py:270-276`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/qai_sidecar.py#L270-L276), [`README.md:129-133`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/c7b91329e70963b38e14c8429bc2cb26d449478e/README.md#L129-L133)).
  ([Affine crop](../pre/resize-affine-crop.md#behaviour);
  [ADR-G3FA](entries/G3FA-affine-crop-rotated-roi.md))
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
