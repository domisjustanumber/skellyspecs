# 07DC — The export environment and the export chain, from the first test run

**Status:** accepted, 2026-12-08 (user: rulings of the first test run, confirmed in the `skellyspecs` session on 2026-12-08).

## Decision

1. **Export container.** When an upstream library does not run on Python 3.13.18 and no other
   library or route works, the export environment can be an isolated container with an older
   Python. The user approves it. A tracked `Dockerfile` makes it, with the base image pinned by its
   digest and each package pinned with `==`. It makes only the ONNX files and the upstream
   reference values. Each check runs in the exporter environment, which stays on Python 3.13.18
   ([Rules](../../features/environment.md#rules)). This replaces skellytracker ADR-0GHT items 1
   and 2 for the export environment of each exporter. For OpenMMLab, the container has the old
   conversion stack ([Route](../../libraries/openmmlab-test-run.md#route)).
2. **Native precision export.** An exporter uses the precision export of the upstream library
   when it has one. It uses a converter of its own only when the method of the library is too old
   for the current toolchain (OpenMMLab) or does not exist
   ([Rules](../../features/export-chain.md#rules)).
3. **A defect of a conversion.** It is a finding of the graph review. The first fix is in the
   source graph, not a repair of the converted file. A step that the converter needs in each run
   (the removal of `value_info`) is a setting of the chain.
4. **Batch conversion in the graph review.** The review converts each b3 file to the batches 1, 2
   and 6 with `model_batch_convert`, and runs each result one time
   ([Rules](../../features/graph-review.md#rules)). The page names the two known causes of a
   failure.
5. **One class of a multi-class head.** The user decides its score rule in the graph review.
6. **`published`.** The lineage value is `null` until the verdict of the batch-conversion check of
   phase 2b ([Lineage](../../features/export-chain.md#lineage)).
7. **Small corrections.** Phase 2a step 1 runs `skellytracker-eps status` before an install. The
   OpenMMLab page says where the HumanArt YOLOX configs are.

## Reason

- Item 1: the mmcv builds stop at torch 2.4, and `mmdeploy` 1.3.1 conflicts with each `onnx` that
  has a Python 3.13 build. The user chose the known old stack in a container over a stack built on
  Python 3.13. The host checks keep one ONNX Runtime for each result. The user ruled that the rule
  applies to each future exporter.
- Item 2: the user ruled: a converter of the library is the reference of that library. A converter
  of our own is a new source of defects.
- Items 3 and 4: onnxconverter-common 1.16.0 gave `/Cast_2` a float16 output with `to=FLOAT` on
  the calculated YOLOX prior grid. ONNX Runtime 1.30.0 refused the file on `cuda` and `trt-rtx`.
  The user ruled: fix the source (the priors became a constant buffer). Later, `model_batch_convert`
  failed on 3 of 4 new b3 files: a float Constant `[3, 8400]` from `zeros_like`, and the
  `value_info` of the converter. No step of phase 2a converted a batch, so each gate of phase 2a
  passed.
- Item 6: step 5 of phase 2a asked for `true` or `false`, and the check that decides it is in
  phase 2b.

## Evidence

- OpenMMLab-Exporter, branch `v2`: ADR-NE8G (the prior buffer), ADR-1MZ7 (the fp16 chain and
  `published: null`), ADR-CD9M (the argmax person score and the scalar zero), commits a7222ce,
  deb0d6f and 251b827. After the fixes, the four b3 files convert to the batches 1, 2 and 6 with a
  maximum difference of 0.0, and the fp16 files have 0 nodes on the CPU EP on the two GPU EPs.
- Trial in the container, on the CPU, ONNX Runtime 1.30.0 of skellytracker: maximum absolute
  difference at batch 1 and 3: RTMW `l-256` SimCC 7.9e-6 (gate 0.01), YOLOX `m` boxes 0.0012 px
  (gate 0.05), scores 1.9e-6 (gate 0.0001).

## Alternatives rejected

- **Python 3.13.18 in each environment** (the rule before). It had no verified route for
  OpenMMLab.
- **onnxconverter-common as the default for each library.** The user ruled for the native method.
