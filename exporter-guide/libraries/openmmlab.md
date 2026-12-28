# OpenMMLab

Read this page before phase 2 when your scope has a family of an OpenMMLab library (`mmpose`,
`mmdet`). It gives the facts of the library that the generic pages do not have. Each fact here is a
finding to verify: measure it again, and record your own evidence in your decision log. Do not cite
this page as evidence. For a rebuild of an OpenMMLab exporter, also read the
[test run](openmmlab-test-run.md).

## Families

| Family | Role | Upstream | Notes |
|---|---|---|---|
| `yolox-person` | `object_detector` | A YOLOX person detector of the OpenMMLab model zoo. The model code is `mmdet`. Its HumanArt configs and checkpoints are in `mmpose` (`projects/rtmpose/yolox/humanart/`), not in the `mmdet` metafiles. | One class, `person`. |
| `rtmw-wholebody133` | `keypoint_detector` | RTMW of `mmpose` | Top-down, SimCC outputs, the landmark schema `COCO_WholeBody` of the registry. |

skellytracker ships both families today. The package sidecars are byte copies of the
[reference examples](../../model-sidecars/examples/README.md), with their provenance in
[`inventory.yaml`](../../model-sidecars/inventory.yaml). An example is not evidence: do not copy a
value from it. After you fill in each row of the intake, compare your values with it, and record
each difference
([Reference examples are not evidence](../../model-sidecars/model-addition-workflow/reading-the-spec.md#reference-examples-are-not-evidence)).

## Source and setup

- The library runs in the export environment. The first test run used a container with the old
  conversion stack, by a ruling of the user ([Environment](../features/environment.md#rules);
  [ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)).
  Its route is the [route of the test run](openmmlab-test-run.md#route). Verify it with the trial of
  that page first.
- Take each (config, checkpoint) pair from the metafile of the library. Load each checkpoint with
  the upstream API, with a strict load.
- `mmyolo` is GPL-3.0 (reported, not verified). Do not use it.

## Source tool and reference output

- The reference output of parity is the inference of the upstream library, with the upstream test
  pipeline (the final values of
  [Array files](../../model-sidecars/model-addition-workflow/parity.md#array-files)). Find the
  inference call of `mmpose` and of `mmdet` yourself. Name the call that you use in the intake.
- Run the upstream inference on the CPU in the export environment, unless you record a reason for
  another device. Record the device in the intake.

## Known graph findings for the review

Each item is reported, not verified. Find it again in your own raw graph
([Graph review](../features/graph-review.md)).

- **Pose models.** The forward pass of RTMPose and RTMW returns the two SimCC outputs. The graph
  needs no wrapper and no decode.
- **Detectors.** The YOLOX forward pass returns the raw head outputs. The box decode that `mmdeploy`
  did needs a small wrapper module in the adapter. The graph ends before the NMS: skellytracker runs
  the NMS in NumPy on the host
  (skellytracker ADR-8F6E). An NMS tail in a
  graph is a finding for the user.
- **Export call.** From torch 2.9, `torch.onnx.export` defaults to `dynamo=True`. The export of this
  route passes `dynamo=False`.
- **IR version.** skellytracker pins `onnx` 1.22.0. Its `pyproject.toml` says: "onnx 1.23 writes IR
  version 14; onnxruntime 1.30 reads IR version 13 or lower." Check the IR version of each export.
  The `batch` check refuses a file that its ONNX Runtime cannot load.
- **Published upstream ONNX files.** They are a fallback for the pose models only. They use opset
  11, and some sizes have no file. Use one only when the user approves it
  ([Source of a family](../features/environment.md#source-of-a-family)).
- **Other checkpoints.** The Megvii YOLOX repository has other checkpoints than the OpenMMLab
  metafiles. Use a checkpoint of the metafile unless the user decides otherwise.

## Preprocessing facts to verify

- Read each step of the upstream test pipeline and the data preprocessor of the config: the color
  order, the mean and the std, the resize and its rounding, the pad value, the affine crop of a
  top-down model. Give the file and the line of each value
  ([Rules](../../model-sidecars/model-addition-workflow/rules.md#rules)).
- Compare each row with
  [Near-misses seen so far](../../model-sidecars/model-addition-workflow/mapping-hints.md#near-misses-seen-so-far).

## Output, decode and sidecar topics

- A `simcc` model needs the score map of each size, from the
  [fit procedure](../../model-sidecars/post/keypoint/score-map.md#fit-procedure). The fit needs a
  labelled validation set that the weights did not train on: a dataset of the landmark schema of
  the model, or a mapped dataset (step 1 of the fit procedure).
- The flip test of `mmpose` and the keypoint visibility of `mmpose` are `out of scope` rows
  ([Verdicts](../../model-sidecars/model-addition-workflow/phase-1-intake.md#verdicts)).
- The reference files of a SimCC model hold the peak bins and the values of each output
  ([Array files](../../model-sidecars/model-addition-workflow/parity.md#array-files)).

## skellytracker decisions that apply

skellytracker ADR-0GHT (Python 3.13; items 1 and 2 replaced for the export environment by
[ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)),
skellytracker ADR-6J8E (the ONNX host), skellytracker ADR-8F6E (NMS on the host), skellytracker
ADR-NPX6 (opset and fp16 placement, replaced by [ADR-CTZ9](../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md)), skellytracker ADR-JAA4 (batch forms), skellytracker ADR-T41E
(reference files), skellytracker ADR-23F5 (landmark schemas).

## Open items

The item "OpenMMLab-Exporter" of [known open items](../sidecars/known-open-items.md) is about the
old code. A rebuild has no host code, so it adds no reference implementation.

## Findings to verify

| Finding (reported, not verified) | How to measure it |
|---|---|
| The old conversion stack in a container exports both families, and each file loads in the ONNX Runtime of skellytracker. | The trial of the [test run](openmmlab-test-run.md#trial). |
| The forward pass of RTMW returns the SimCC outputs. | The output names and shapes of the export. |
| The YOLOX graph needs only a box decode wrapper, and it has no NMS. | The graph review. |
| The export of each file is deterministic. | Two exports, equal SHA-256. |
