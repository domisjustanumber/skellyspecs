# OpenMMLab test run

**This page is specific to OpenMMLab.** It is a worked example of the guide: the first test run,
the rebuild of OpenMMLab-Exporter on a new empty branch, with the re-export of `yolox-person` and
`rtmw-wholebody133`. Read it after [gate 1](../phases/phase-1-bootstrap.md#gate-1), before step 1
of [Phase 2: export](../phases/phase-2-export.md). It adds to the phase pages. It does not replace
them.

The route is a user ruling of 2026-11-23: first a small trial, then the real work.

## Reported facts

A paper study gave these facts. It ran nothing. Each fact is **reported, not verified**. The trial
verifies the facts that the route needs. Do not use a version below as a fact: resolve the current
versions yourself, and record them, with the date, in your decision log.

- The old conversion container ran Python 3.8.10 with torch 2.0.0, `mmdeploy` 1.3.1, `mmdet` 3.3.0,
  `mmpose` 1.3.2 and `mmcv` 2.1.0.
- The official `mmcv` builds stop at torch 2.4. torch has Python 3.13 builds from 2.5.0.
- `mmdet` 3.3.0 asserts an `mmcv` version below 2.2.0.
- `mmpose` needs `xtcocotools`. Its Python 3.13 fix is merged upstream, but not released.
- `mmdeploy` 1.3.1 needs protobuf 3.20.2 or older. This conflicts with each `onnx` release that has
  a Python 3.13 build.
- From torch 2.9, `torch.onnx.export` defaults to `dynamo=True`. The export passes `dynamo=False`.
- The pose models need no `mmdeploy`: the model forward returns the SimCC outputs. The detectors
  need a small wrapper for the box decode that `mmdeploy` did. The NMS runs on the host in NumPy
  (skellytracker ADR-8F6E), so the graph
  has no NMS.
- The published upstream ONNX files are a fallback for the pose models only: they use opset 11,
  and some sizes have no file. The Megvii YOLOX repository has other checkpoints. `mmyolo` is
  GPL-3.0, and the route does not use it.

## Route

The user ruled the route on 2026-12-02: the export environment is a container with the old
conversion stack of [Reported facts](#reported-facts) (Python 3.8.10, torch 2.0.0, `mmdeploy`
1.3.1, `mmdet` 3.3.0, `mmpose` 1.3.2, `mmcv` 2.1.0). The container obeys
[Environment](../features/environment.md#rules). The exporter environment stays on Python
3.13.18 ([ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)). The routes on Python 3.13 of the paper study were not used.

## Trial

Run the trial in your exporter repository, on the CPU. Write its outputs (ONNX files, arrays,
checkpoints) in a folder that git does not track, for example `temp/trial/`. Commit the scripts
of the trial (the `Dockerfile`, the export script and the compare script) in `decisions/scripts/`
with the entry of step 10: the kit rule for the evidence of a measurement. Each step that fails
goes to [When a step fails](#when-a-step-fails).

1. **Gates.** Before the first run, write the gates of steps 7 and 9 in your progress file: for a
   SimCC output 0.01, for a box output 0.05 pixels and for a score output 0.0001, with fp32. These
   are the default `raw_limit` values of
   [Manifest](../../model-sidecars/model-addition-workflow/parity.md#manifest).
2. **Container.** Write the `Dockerfile` of the container of [Route](#route), with the rules of
   [Environment](../features/environment.md#rules). Use the CPU build of torch.
3. **OpenMMLab packages.** Install the stack of [Route](#route) in the container, each version
   with `==`. Do not edit an installed file of a library.
4. **Import.** Import `mmcv.ops`, `mmdet` and `mmpose`. Record each version that Python reports.
5. **Pose model.** Choose one RTMW or RTMPose config and its checkpoint from the `mmpose` metafile.
   Build the model with the upstream API, and load the checkpoint with a strict load: no missing
   key and no unexpected key.
6. **Pose export.** Export the model with `torch.onnx.export`, `dynamo=False`, opset 17 and a
   dynamic batch axis on the input and on each output. Check the file with `onnx.checker`. Record
   the IR version of the file.
7. **Pose comparison.** Make the input tensor of two or more crops with the upstream test pipeline.
   Run the upstream model forward on the CPU. Run the ONNX file on the CPU EP of ONNX Runtime in your
   exporter environment, which has the ONNX Runtime of skellytracker. Use the same tensor at batch 1
   and at batch 3. Record the maximum absolute difference of each output. Compare it with the gate of
   step 1. This is the export error of step 3 of
   [Parity](../../model-sidecars/model-addition-workflow/parity.md#parity).
8. **Detector model.** Do steps 5 and 6 for one YOLOX size. Before the export, put the model in a
   small wrapper module that returns the decoded boxes and scores before the NMS.
9. **Detector comparison.** Do step 7 for the YOLOX file on two or more images, with the boxes and
   the scores.
10. **Record.** Write a decision entry: the route, each version, the build command of `mmcv`, the IR
    version, each maximum difference against its gate, and each fact of
    [Reported facts](#reported-facts) that the trial confirmed or refuted.

Opset 17 is the opset of the trial only. The real export uses the newest opset that the export
tool and the ONNX Runtime of skellytracker support
([Export chain](../features/export-chain.md#rules)).

### Expected result

- The strict load of both checkpoints passes.
- Both files load on the CPU EP of the ONNX Runtime of skellytracker.
- Each maximum difference is within its gate, at batch 1 and at batch 3.
- The YOLOX graph has no NMS node, and the RTMW graph has two SimCC outputs.

### When a step fails

1. Record the step, the command and the error text, with no private path.
2. If the container does not build, or an import fails, **stop**. Give the user the record. Do not
   replace an op of the upstream inference with a stand-in.
3. If a difference is above its gate, find the cause. Do not make the gate larger.
4. If the route fails, **stop**. Give the user the record.

## The real work

When the trial passes, do the phase 2 pages for both families, with these additions:

1. **Scope.** The scope entry of phase 1 names the families and their sizes. The package of
   skellytracker ships `yolox-person` with the sizes `n`, `t`, `s`, `m`, `l` and `x`, and
   `rtmw-wholebody133` with the sizes `m`, `l-256`, `l-384`, `x-256` and `x-384`. The built-in
   pipeline `yolox-rtmw-wholebody` pins `rtmw-wholebody133` `m`. A first pass can take one size of
   each family. Keep each size that a built-in pipeline pins
   ([A rebuild](../phases/phase-1-bootstrap.md#a-rebuild)). The user confirms the sizes.
2. **Export environment.** Make the export environment of the route that passed. Record it as a
   decision entry ([Environment](../features/environment.md#environments)).
3. **Graph review.** Expect the findings of [OpenMMLab](openmmlab.md#known-graph-findings-for-the-review).
   The user decides each one.
4. **Parity images.** Use the standard parity image set, as step 2 of
   [Parity](../../model-sidecars/model-addition-workflow/parity.md#parity) says. Do not use the
   image list of the old exporter. Mark each image `stop_gap: true`. Never put a photo in git or
   in a bundle.
5. **Score map.** Fit the score map of each size of `rtmw-wholebody133`
   ([fit procedure](../../model-sidecars/post/keypoint/score-map.md#fit-procedure)).
6. **Existing bundles.** The bundles `model-yolox-person@openmmlab-exporter` and
   `model-rtmw-wholebody133@openmmlab-exporter` exist in `intakes/` today, from the old exporter.
   **Stop** at step 2 of [Phase 2: sidecar and hand-over](../phases/phase-2-sidecar-and-hand-over.md)
   and ask the user if you pack a new version of each.
7. **Effect of the re-export.** A new export gives new ONNX bytes. Tell the user: the package
   sidecars, the reference examples and the pinned `sidecar_sha256` of the built-in pipeline
   `yolox-rtmw-wholebody` then change. A skellytracker session does that work.
8. **End.** The work ends at the [end gate](../phases/phase-2-sidecar-and-hand-over.md#end-gate).
   Report what the test run found missing in this guide, as gaps of the guide.

## Done when

- The trial record is a decision entry, with the route that passed.
- Both families passed the end gate, or the user stopped the test run.
- The report names each gap of the guide that the test run found.
