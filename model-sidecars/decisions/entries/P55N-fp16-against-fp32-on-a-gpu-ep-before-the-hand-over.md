# P55N — Workflow change: an exporter compares fp16 with fp32 on a GPU EP before the hand-over

**Status:** superseded by [V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: the question of item 1; a session chose the words "each GPU EP
that it can run" and items 2 to 5).

## Decision

The text is in
[Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).

1. Before the hand-over, the exporter compares each fp16 file with the fp32 file of the same
   size on each GPU EP that it can run.
2. The inputs are the input tensors of the items of the parity run: real images or crops, not
   zeros and not random values.
3. The run uses the package and its EP pack, in the environment that holds skellytracker. It is
   not a run of the environment of the upstream library, because it runs ONNX files
   ([ADR-9FK6](../../../exporter-guide/decisions/entries/9FK6-onnxruntime-in-a-second-export-environment.md)).
4. The fp16 file passes on an EP when its run passes the raw comparison and the final check of
   the gate on the reference files against the fp32 run of that EP, with the `raw_limit` and
   the `final_limit` of the fp16 array file. The check has no new limit.
5. The intake records the EP key, the inputs, the largest and the median difference, and the
   result.
6. An fp16 file that fails is not handed over as it is.

## Reason

- The batch-conversion check, the parity run and the gate on the reference files use the CPU
  EP. `certify` compares a GPU EP with the CPU run, after the hand-over. An fp16 defect that only
  a GPU EP shows thus passes each check of the exporter.

## Evidence

- Secondary, from a trial of an OpenMMLab-Exporter session, which is not committed there yet:
  the fp16 files of one keypoint family overflow in a normalization layer, where a sum of
  squares is above the largest fp16 number, 65504. On `cuda` and `trt-rtx`, the raw scores of
  two sizes are wrong for each of 600 persons: the mean is 0.29 and 0.26, against 0.52 and 0.53
  with fp32. One size is wrong for about 9 % of the persons, and one for less than 1 %. The
  `batch` check and the parity run showed nothing.

## Consequences

- Each exporter adds the run to its phase 2 and fills in the two rows of the intake.
- Session choice, not asked: item 4 uses the raw comparison and the final check. The final check
  of a `keypoint_detector` has no limit for a score, so the final check alone does not show the
  defect of the Evidence. The user can replace item 4 with one limit for the decoded outputs.

## Alternatives rejected

- A new limit for the difference of fp16 and fp32: the user did not give one.
- The run in `certify` only: the file is then handed over, and a model PR is open, before the
  defect shows.
