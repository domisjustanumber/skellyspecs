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

1. **Route 1.** Upstream `mmpose` and `mmdet` on Python 3.13.18, without `mmdeploy`. Export with
   `torch.onnx.export`. Build `mmcv` from its source, with its compiled ops.
2. **Route 2.** Only when the build of `mmcv` fails: `mmcv-lite`, with a small stand-in module for
   the compiled `mmcv.ops` that the models import.
3. **Not allowed:** a container or an environment with an older Python.

## Trial

Run the trial in your exporter repository, in a throwaway folder that git does not track, for
example `temp/trial/`. Run it on the CPU. Commit no file of the trial. Each step that fails goes to
[When a step fails](#when-a-step-fails).

1. **Gates.** Before the first run, write the gates of steps 7 and 9 in your progress file: for a
   SimCC output 0.01, for a box output 0.05 pixels and for a score output 0.0001, with fp32. These
   are the default `raw_limit` values of
   [Manifest](../../model-sidecars/model-addition-workflow/parity.md#manifest).
2. **Environment.** Make an environment with Python 3.13.18 in the throwaway folder, with its own
   `pyproject.toml`. Install the CPU build of torch: the newest release with Python 3.13 wheels that
   `mmcv` can build against. Pin each version with `==`.
3. **OpenMMLab packages.** Install `mmengine`. Build `mmcv` from the source of a release tag,
   against the installed torch, with its compiled ops. Choose the newest tag that `mmdet` accepts.
   Install `xtcocotools` from a pinned upstream commit (a full 40-character SHA) that has the Python
   3.13 fix. Install `mmdet` and `mmpose`. Use `--no-deps` where a pin of a package conflicts with a
   package that you installed. Do not edit an installed file of a library.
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
2. If the build or the import of `mmcv` with its ops fails, do the trial again with route 2. Write
   the stand-in module in the throwaway folder. It replaces only the ops that the import of the
   models needs. **Stop** and ask the user before you use it in the real work: when the stand-in
   replaces an op of the upstream inference (for example the NMS of the detector), the reference
   output is no longer the output of the upstream library alone.
3. If a difference is above its gate, find the cause. Do not make the gate larger.
4. If both routes fail, **stop**. Give the user the record of each route. Do not use an older
   Python.

## The real work

When the trial passes, do the phase 2 pages for both families, with these additions:

1. **Scope.** The scope entry of phase 1 names the families and their sizes. The package of
   skellytracker ships `yolox-person` with the sizes `n`, `t`, `s`, `m`, `l` and `x`, and
   `rtmw-wholebody133` with the sizes `m`, `l-256`, `l-384`, `x-256` and `x-384`. The user confirms
   the sizes of the rebuild.
2. **Export environment.** Make the export environment of the route that passed. Record it as a
   decision entry ([Environment](../features/environment.md#environments)).
3. **Graph review.** Expect the findings of [OpenMMLab](openmmlab.md#known-graph-findings-for-the-review).
   The user decides each one.
4. **Parity images.** The old exporter had an image list from COCO val2017. You do not read the old
   code or notes. **Stop** and ask the user: reuse that list as data that the user gives, or choose
   a new list with step 2 of [Parity](../../model-sidecars/model-addition-workflow/parity.md#parity).
   Mark each COCO image `stop_gap: true`. Never put a photo in git or in a bundle.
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
