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
- Open facts of the entries that the user accepted on 2026-12-26:
  - fp16 against fp32 on a GPU EP
    ([ADR-V59Y](entries/V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md)). No
    exporter ran each definition of the comparison: one run used a keypoint threshold of 0.4,
    and one used a detector threshold that is not of the sidecar. The comparison has no limit
    for a depth value `z`: the known user is the hand model of Qualcomm-Exporter, and no
    measurement gives a limit.
  - The lost inputs
    ([ADR-A1C0](entries/A1C0-deciding-eps-and-lost-inputs-of-the-comparison-of-fp16-with-fp32.md)).
    No exporter ran the check with the fp32 file on the CPU EP as its reference. The one
    count has the form of the rule, but its reference is the fp32 file on the same GPU EP.
  - The fp16 check of a score map
    ([ADR-S6PW](entries/S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md)). No size has a
    result on `coreml`.
  - The keypoint gate in whole bins
    ([ADR-DF79](entries/DF79-the-keypoint-gate-compares-whole-bins.md)). An exporter asks for a second source of the upstream index:
    the raw output of the upstream library, which needs no geometry. For 7,049 points in each of
    five sizes, the index from the stored final value is within 0.0036 bins of an integer and
    equals that index. The array file has no array for it: `<person key>__peak_bin_<output name>`
    is the bin of the ONNX file. A new array is a change of the parity file format.
  - The hand models of MediaPipe-Exporter in the scope list
    ([ADR-RJ1Y](entries/RJ1Y-the-hand-models-of-mediapipe-exporter-join-the-scope-list.md)).
    The sidecars of the two models use the features of ADR-AWT7 and ADR-F6AT
    (MediaPipe-Exporter, its local branch `v2`, secondary). The measurements in the two
    entries are of the hand models of 2020: no host of this spec measured the two features on
    the two models of the list.
  - The weighted merge of a model with a class source
    ([ADR-4F2N](entries/4F2N-weighted-merge-of-a-model-with-a-class-source.md)). No model
    with a class source and this merge is measured.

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

Each point below is text of a session that no answer of the user covers, or a question of the
user that is open. The user confirms a text or changes it. On 2026-12-26 the user accepted
the points of six review questions. The status of each entry gives the question and the
answer, and [Repository state](#repository-state) holds the open facts of these entries.

- **The keypoint clamp**
  ([ADR-T862](entries/T862-keypoint-clamp-to-the-source-image.md);
  [ADR-S1BF](../../tracker-pipelines/decisions/entries/S1BF-keypoint-decode-changes-of-an-onnx-model-node.md)).
  Open question of the user: whether the YOLO26 pose pipeline of skellytracker sets
  `clamp_keypoints` to `false`.
- **The finite test of a keypoint**
  ([ADR-3H63](entries/3H63-score-of-a-keypoint-with-no-score-source.md)). The user accepted
  the score `1.0` and the missing rule. Not confirmed: `z` is one of the coordinates of the
  finite test of a 3D keypoint (item 4). No question named it.
- **A chain reference, and parity of a top-down coordinate model**
  ([ADR-5WFS](entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)).
  The user set the limits of the two parts of the chain run of the hand models, confirmed
  four values of the hand models from the upstream source, and accepted the two checks of a
  value with the values that have no control (items 6 to 9). Not confirmed: that the answer
  of the user on the features of the hand models of 2020 also ends the reference on the input
  tensor and the gate result `no result` (the reading of item 1). Not confirmed, as generic
  text of a session that the entry keeps from ADR-BJ1D: the two conditions of a chain
  reference; the part `image` for each chain run, and the two parts for each pipeline with an
  `@prev` input; the pairing rule; the distance of a pair as its largest keypoint distance;
  the rates as shares of the instances of the upstream side; `to run` with no limit; a
  negative control for each value and for each constant of a graph; the key `chain_check`,
  with `final_output` as a statement of the author that the reviewer checks; that the array
  file of a model of a model chain has no final array, and that the reviewer runs the
  upstream program and one control; a recording outside the standard parity image set. The
  question of 2026-12-26 named "the two-part hand test you've already seen, written so it
  works for any chain of models", but its list of entries has only items 6 to 9 of this
  entry. No rule: an upstream program with no mode for single images. Still not confirmed
  from ADR-V2EK: float64 for `__roi` and `__final_keypoints`; the ROIs from the author; that the
  final arrays hold the crop score, the class value and the depth of the upstream model; the
  raw limit of a coordinate output; no rounding allowance for a depth; the first row of a
  cluster by the nearest score.

## Choices to revisit

- **The float32 score activation.** The host computes `score_activation` in float32
  ([Top-k selection](../post/object/selection-top-k.md#behaviour) step 1), as upstream rfdetr does.
  A float32 `exp` differs by a few ulps between libraries and devices, so two conforming hosts can
  keep different detections near a threshold: 2 to 3 of 80,008 logits in the probe. The other
  option is a float64 activation, rounded once to float32: each host then gives the same score.
  skellytracker ADR-XXZ8 gives
  both options, the evidence and the edits of a change.

## Spec defects

Spec defects found during the spec-build stage. Each one needs a content change to the spec:

- [`letterbox`](../pre/resize-letterbox.md#fields) has no `rounding` value for `floor`, and its
  [inverse](../pre/resize-letterbox.md#inverse) uses the rounded size. The `resize_pad` function of
  `qai_hub_models` 0.64.0 (the MediaPipe person detector) cuts the scaled size with `math.floor`, and
  its inverse divides by the unrounded scale. At the content right edge of a 427x640 source in a
  128x128 canvas, that inverse gives 425 and the spec inverse gives 427. (`qai_hub_models==0.64.0`,
  `qai_hub_models-0.64.0-py3-none-any.whl`, `qai_hub_models/utils/image_processing.py:327-328,
  499-538`; hand calculation)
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
