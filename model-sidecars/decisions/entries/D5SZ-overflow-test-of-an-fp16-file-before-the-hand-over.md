# D5SZ — Workflow change: the overflow test of an fp16 file before the hand-over

**Status:** absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), 2026-12-25 (user; PR: pending). Item 6 ended: [ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md) gives the comparison its limits. It was accepted on 2026-12-25 (user: an fp16 file is refused when a value that it computes in fp16 is above half of the fp16 limit, measured in the fp32 run on real inputs; a session and three exporter sessions chose the text on the twins and on the run).

## Decision

The text is in
[Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement).

1. A checked tensor is each tensor with the element type float16 in the fp16 file: each output
   of a node and each initializer. A tensor that stays float32 in the fp16 file is not checked.
2. The twin of a checked tensor is the tensor of the same name in the fp32 file of the same
   size. For the output of a Cast node that the conversion added, it is the tensor that the
   Cast node reads. Where the conversion renamed the output of the last node before a final
   Cast, it is the output of that Cast. The exporter reports each checked tensor with no twin.
3. The exporter runs the fp32 file on the CPU EP, with the graph optimization off and each
   twin as an output, on the input tensors of the items of the parity run, in the environment
   that holds skellytracker.
4. The largest absolute value of each twin must be 32752 or smaller: half of 65504, the largest
   finite float16 number.
5. The exporter records the largest value and its tensor. A file that fails is not handed over
   as it is.
6. The comparison of fp16 with fp32 on a GPU EP stays a record with no limit
   ([ADR-P55N](P55N-fp16-against-fp32-on-a-gpu-ep-before-the-hand-over.md);
   [ADR-2GS8](2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) item 1).

## Reason

- An fp16 file computes each float16 tensor in fp16. A value above 65504 becomes infinity
  there. The fp32 run shows that value with no change of the file.
- The limit is the half because the result changes with the inputs: one size gave 54796 on one
  set of persons and 122514 on another.
- Item 1 exempts a tensor that stays float32. A file that keeps the layer with the large sum
  in float32 has no fault, and its fp32 file still shows the large value.
- Item 3 uses the CPU EP: a GPU EP fuses nodes and does not give each value.

## Evidence

Each item is secondary, from messages of exporter sessions of 2026-12-25.

- OpenMMLab-Exporter (not committed): six sizes of one keypoint family with a fault have
  122514 to 766761, and one has 55683. Healthy files have 255 to 1301, and one has 16326. With
  the layer in float32, the 14 files of the two families of that kind have 209 to 876. The
  conversion keeps the names. Only 3 or 4 float16 tensors have no tensor of the same name:
  outputs of Cast nodes that the conversion adds.
- Ultralytics-Exporter, `ultralytics_exporter/parity/fp16_gpu.py` at
  `41b75c4d350838a92563391f3bc6057748baf3a0` (branch `v2`): 902 and 1177.
- Qualcomm-Exporter, its entry JJ6E (branch `v2`, local): 653 and 255. Its conversion also
  renames the output of the last node before the final Cast.

## Consequences

- The test does not see a sum inside one operator, a value of a fused kernel, or a fault that
  is not an overflow. Halved scores pass it.
- Forms of the comparison of item 6 that the sessions tested, and why each one failed:
  - The limits of `certify` for each item (IoU 0.9, a keypoint within 0.01 of the box
    diagonal, a score margin of 0.1): a limit relative to the box fails healthy files on boxes
    of 5 to 18 px and on rows that the NMS almost ties. "No point over the limit" fails on a
    point with two almost equal peaks, which moves by 71 % of the diagonal. A file with halved
    scores passed when no object had a score from 0.35 to 0.5.
  - A mean score shift of 0.01 with medians of 0.5 px: healthy files have 0.0032 and 0.17, and
    the fault has 0.23. A fault in less than 1 % of the items shows in no statistic, and a
    fault in 9 % only by chance.
  - Shares (5 % of the positions, a score mean of 0.01): the healthy numbers of one detector
    came from a file whose decode ran in float16, so the numbers must be set again.

## Alternatives rejected

- The limit 65504: one size passes on one set of inputs and fails on another.
- The test on a GPU EP: it does not give each value.
