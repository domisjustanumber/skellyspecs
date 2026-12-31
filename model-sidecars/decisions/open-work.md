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
  with `depth` and `class` of a final output as a statement of the author that the reviewer checks; that the array
  file of a model of a model chain has no final array, and that the reviewer runs the
  upstream program and one control; a recording outside the standard parity image set. The
  question of 2026-12-26 named "the two-part hand test you've already seen, written so it
  works for any chain of models", but its list of entries has only items 6 to 9 of this
  entry. No rule: an upstream program with no mode for single images. Still not confirmed
  from ADR-V2EK: float64 for `__roi` and `__final_keypoints`; the ROIs from the author; that the
  final arrays hold the crop score, the class value and the depth of the upstream model; the
  raw limit of a coordinate output; no rounding allowance for a depth; the first row of a
  cluster by the nearest score.
- **The crop-only group of a landmark schema**
  ([ADR-3DQA](entries/3DQA-crop-only-group-of-a-landmark-schema.md)). The user accepted that
  crop points can be a keypoint model, and the four points of the crop-points design: a yes/no
  setting on the group, the omission from what a pipeline delivers, no mapping of a crop point
  into a group of real points, and no skeleton for a model with only crop points. On
  2026-12-29 the user also accepted the name `crop_only` of the key, that no rule limits the
  name of a crop-only group, and that the overlay draws no point of a crop-only group
  ([ADR-6X6T](entries/6X6T-the-user-confirms-three-points-of-the-crop-only-group.md)). Not
  confirmed: that the overlay draws no edge with a point of a crop-only group, or with a
  derived point that has such a point as a source (item 6), where the answer names only the
  points; the parity text of item 8: a crop point has per-point differences
  and no OKS, and the exporter compares the first later output when the upstream gives no value.
- **The score component of a `keypoint_coordinates` output**
  ([ADR-4DET](entries/4DET-score-component-of-a-keypoint-coordinates-output.md)).
  The user accepted a score column on the point output, declared with a setting that the spec
  has. Not confirmed: the values, the order and the default of `components`; the words of
  `V-post.keypoint.decode.coordinate-2`, with its `output_shapes` part; that the score applies
  to each point of the output, also to a point of a crop-only group; that the host does not
  check the range `[0, 1]`; that the graph applies
  the activation; that a `score` of exactly `0` makes the keypoint missing, where the source
  keeps the position; that no rule checks the last dimension of an output with no
  `components`; the three rows of "Considered and deliberately not added";
  that the score is the visibility of the pose model and not its presence, which is a choice
  of the exporter.
  The parity text of item 9 is not open: ADR-P1QC replaces it.
- **The parity limits of the score of a `keypoint_coordinates` output**
  ([ADR-P1QC](entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
  The user accepted the seven points of the design: two numbers of `raw_limit` for such an
  output and the refusal of one number, the values 0.0001 and 0.002, no change of the
  comparison on a GPU EP, the stored scores of the source, the rule for a keypoint that one
  side drops, the format number 2, and no score in a chain run for now. Not confirmed: the
  key names `keypoint` and `keypoint_score` of the mapping, and that `keypoint` also holds
  `z`: with `depth_unit: m` or `mm`, a `z` then has the limit of a pixel, where `final_limit`
  and the packed mapping keep the depth apart from `keypoint`; that the gate, and not
  `tools/parity_check.py`, refuses a `raw_limit` of such an output that is not a mapping
  with exactly the two keys, also when no input tensor is equal, and that it refuses a
  mapping for an output of another form than the two; that the tool checks the form of
  each value of `raw_limit`, for each output form; the name `__final_keypoint_scores`, its
  type float32, its shape (P) and its order of `keypoint.point_names`; that its value is
  the value of the upstream library after its activation, in `[0, 1]`, with no threshold;
  that `keypoint_score` of `final_limit` is over the items whose instance is present on the
  two sides, and that it includes a keypoint that is missing on one side; in check 3, that
  the score of each other keypoint must be within `keypoint_score` (only the
  recommendation on the stored scores implies it), the score `1.0` for a file with no
  score array, no rounding allowance for a score, that a value of `__final_depth` that is
  not finite makes the stored keypoint missing, and the failure of each item when a file
  with a `score` component has no score array; in check 4, no depth check for a keypoint
  that is missing on a side. Not done: the accepted recommendation on the GPU EP has a
  caution. The largest difference 0.106 of the fp16 body model on `trt-rtx` is above the
  threshold 0.1 of the wrist, so a score near that threshold can change its side. The
  recommendation leaves this to the `certify` run of a machine, and it tells the exporter
  to record the mean. No session checked that `certify` shows such a change, and the
  exporter does not record the mean.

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
- A pixel case cannot state a limit on integer values. `agrees` of `tools/vector_form.py` makes two
  integers match exactly, also with `compare.atol`. Part 4 of the change proposal template says that
  a pixel case states its tolerance in `compare`. The vector cases of `pre.resize.interpolation`
  test the check of the resize limit, not two images
  ([ADR-J1HK](entries/J1HK-resize-pixel-tolerance.md)).
- The spec does not say what a host gives for a crop-only group when a keypoint model runs with no
  pipeline. [Canonical mapping](../post/keypoint/canonical-mapping.md#behaviour) item 5 removes the
  group from the canonical form, and [Overlay](../post/keypoint/overlay.md) says that the host draws
  no such point. The result of a detector that a program calls directly is not a canonical form and
  is not a drawing. skellytracker keeps the crop points in that result and removes only their overlay
  edges. (ADR-3DQA; skellytracker `core/detectors/keypoint_detectors/onnx_keypoint_detector.py`,
  `core/model_spec/skeleton_lines.py`, review of the host change of 2026-12-29)
- The chain run of a chain reference compares no score of a keypoint, and it has no rule for a
  keypoint that is missing on one side: the distance of a pair is then not defined. The array
  file of a model of a model chain has no final array, so the stored scores and check 3 of
  the gate do not apply to it. The gate then compares the `score` component of such a model
  only as a raw value on the CPU EP, and only the export error check of the exporter compares
  it with the source. On 2026-12-29 the user left this as open work: a score quantity of a
  chain run needs a limit that the user sets for each model chain. The known model is the
  pose landmark model of MediaPipe-Exporter: the question to the user says that it can get
  a chain reference, as the hand models of that exporter have. Its score has a floor above
  `0`, so it gives no keypoint that is missing because of its score.
  ([ADR-P1QC](entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md);
  [A chain reference](../model-addition-workflow/parity.md#a-chain-reference), the item
  "Quantities")
- The raw values of an fp16 file on the CPU EP can be equal to those of the fp32 file, bit for
  bit. Then the fp16 array file tests the file, and it shows no effect of fp16 arithmetic. This
  happens when the float weights of the source are float16 values: the two ONNX files then hold
  the same weight values, and ONNX Runtime can compute the fp16 graph in float32 on the CPU EP.
  The rule "the raw values come from the ONNX file … on the CPU EP"
  ([Parity](../model-addition-workflow/parity.md#array-files)) has no step that finds this case.
  The comparison on a GPU EP
  ([Validation and publishing](../model-addition-workflow/validation-and-publishing.md)) does
  show the effect. (domisjustanumber/MediaPipe-Exporter, branch `v2`, commit e81ace9:
  `drafts/mediapipe-hand21/parity/full.fp32.npz` and `full.fp16.npz` are the same Git blob
  f9f2308, from two ONNX files of 10.9 MB and 5.6 MB; the cause is a statement of the exporter
  session of 2026-12-29, with no tracked measurement)
