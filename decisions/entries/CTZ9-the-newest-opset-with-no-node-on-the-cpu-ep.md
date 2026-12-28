# CTZ9 — Workflow change: an exporter uses the newest opset that leaves no node on the CPU EP

**Status:** absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), [`export-chain.md#rules`](../../exporter-guide/features/export-chain.md#rules), 2026-12-28 (user; PR: pending). It was accepted on 2026-12-28 (user: an exporter tests that each node runs on the GPU for `cuda` and `trt-rtx`, because a newer opset can move nodes to the CPU; a session chose the text, the fp32 files and the order of the steps).

## Decision

The text is in
[Opset and GPU placement](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).
The [exporter guide](../../exporter-guide/features/export-chain.md#rules) repeats it for `cuda` and `trt-rtx`.

1. An exporter uses the newest opset that leaves no node on the CPU EP on `cuda` and on `trt-rtx`.
   The text before said: the newest opset that the tools support.
2. The check is on each fp32 file and each fp16 file. The text before named only the fp16 files.
3. When a node is on the CPU EP, the exporter tries each older opset in turn before it changes the graph.
   It exports the upstream model again. The text before said: a newer opset.
4. The intake records each opset that the exporter tried, with its count for each EP.
5. An exporter can keep an older opset for another reason, and records it.
6. When no change removes the node, the exporter measures the time of each form that it tried and keeps
   the fastest one.
7. On each other GPU EP, also `coreml`, the count is a record.
8. An exporter that cannot run `cuda` or `trt-rtx` uses opset 20 or older and writes `to run`.

This entry replaces the items 1 to 4 of skellytracker ADR-NPX6.

## Reason

- An EP can have no kernel for the new version of an operator. ONNX Runtime then runs the node on the
  CPU, or expands it into shape steps that run on the CPU. The outputs stay correct, so no other check
  of the workflow shows it. Only the time shows it.
- Item 2: a missing kernel for an operator version can affect the two precisions. YOLO26 and the ResNet have the same
  count in both.
- Item 3: the export tool can write other operators at another opset, for example InstanceNormalization
  in place of GroupNormalization. A conversion of the ONNX file keeps the operators.

## Evidence

ONNX Runtime 1.30.0, NVIDIA GeForce RTX 3070, driver 610.88, `decisions/scripts/ctz9_cpu_nodes.py`.

- YOLO26 `n` detector, batch 3, fp32 and fp16, exported again at each opset with the adapter of
  Ultralytics-Exporter (torch 2.15.0, onnx 1.22.0), on `cuda`, 2026-12-28: 0 nodes on the CPU EP at the opsets
  18, 19, 20 and 21, and 3 (`MaxPool`) at 22 and 23. The upstream code names 19 as the first bad opset:
  this model does not show it.
- Secondary, DeepLabCut-Exporter ADR-3Q1M (branch `v2`): a ResNet-50 has 107 nodes on the CPU EP on `cuda` at
  opset 23 (106 shape steps of GroupNormalization and one `MaxPool`), and 0 at opset 20. Three images took
  66 ms and 28 ms with fp16. On `trt-rtx`, each file has 0 (`plans/graph-review-heatmap.md` of that repository, also for HRNet, which has 0 on `cuda` at opset 23).
- Secondary, a message of the DeepLabCut-Exporter session of 2026-12-28, the same model: 107 nodes at opset 22
  and 106 at opset 21. With GroupNormalization written as InstanceNormalization, 54 nodes at opset 23 took
  422 ms, more than the 107 nodes (ADR-3Q1M has about 415 ms). Thus the count does not give the cost.
- Secondary, Qualcomm-Exporter ADR-8FR9 (branch `v2`): two hand models have 4 and 9 `MaxPool` nodes on the CPU EP
  on `cuda` at opset 23, and 0 at opset 21.

## Consequences

- A new ONNX Runtime can add a kernel. The newest good opset of a model can then change.
- An exporter with no NVIDIA GPU cannot confirm its opset for `cuda` and `trt-rtx`.

## Alternatives rejected

- One fixed opset for all exporters: the limit is different for each model. HRNet has 0 nodes on the
  CPU EP at opset 23, and a ResNet does not.
