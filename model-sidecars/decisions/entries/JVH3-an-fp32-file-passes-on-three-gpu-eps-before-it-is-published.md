# JVH3 — Workflow change: an fp32 file passes on three GPU EPs before it is published

**Status:** absorbed into [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), [`model-intake.md#batch-conversion-check`](../../templates/model-intake.md#batch-conversion-check), [`score-map.md#fit-procedure`](../../post/keypoint/score-map.md#fit-procedure), 2026-12-30 (absorb at landing; PR: pending). It was accepted on 2026-12-30 (user: the answer of [Reason](#reason); PR: pending). The user confirmed items 1 and 5, and the pass before the publication of item 4. A session wrote the rest. To confirm: the reuse of the fp16 limits (item 2); the batch rule (item 3); that `to run` stops the publication and not the hand-over (item 4).

## Decision

The headings of the status hold the text.

1. The exporter compares each fp32 file on `trt-rtx`, `cuda` and `directml`, on an NVIDIA GPU,
   with the same file on the CPU EP, before the hand-over.
2. The comparison is the one of fp16 with fp32
   ([ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md),
   [ADR-A1C0](A1C0-deciding-eps-and-lost-inputs-of-the-comparison-of-fp16-with-fp32.md)), with
   its limits. Only its rule of one EP for the two files does not apply.
3. A batch has three to nine inputs, and each slot has another input. A b1 file has one slot.
   This rule is for the fp32 comparison only.
4. A file that fails on one of the three EPs is not published. An EP that the exporter cannot run
   is `to run`, which is not a pass. It does not stop the hand-over. It stops the publication.
5. The fp16 checks do not change: `trt-rtx` and `cuda` decide, with `coreml` (item 6), and
   `directml` is a record. A model can have no fp16 file.
6. The status of `coreml` does not change: it stays a deciding EP of the fp16 checks
   ([ADR-S6PW](S6PW-fp16-check-of-a-score-map-on-each-gpu-ep.md) item 5), and it is not one of
   the three EPs of item 1. The user wants passing tests on Core ML and on Linux later. This
   change adds none.

## Reason

- The question to the user on 2026-12-30: "Q152 - Before we publish a model: should these be the
  minimum it has to pass? FP32: correct on TensorRT RTX, CUDA and DirectML, tested on an NVIDIA
  card. FP16, if the model has it: correct on TensorRT RTX and CUDA. DirectML is optional, because
  it uses FP32 by default anyway." The answer: "Q152, yeah, that's good for now. We probably want
  to also have passing tests on core ML and something on the Linux box as well. But this is good
  enough for now."
- No rule said that an fp32 file must give the right values on a GPU EP. The parity gate and the
  batch-conversion check run on the CPU EP. The fp16 comparison runs the two files on one EP, so
  it does not find an EP on which the fp32 file is wrong.
- Item 2: a second set of definitions can become different from the first. The limits find a fault
  that changes many values, as the known fault does.
- Item 3: the known fault is in the later slots only. In a batch of ten or more, one wrong slot is
  10 % of the inputs or less, which the limit of the shares permits.

## Consequences

- An exporter with no Windows system cannot run `directml`. Another person then runs it before the
  publication.
- The rule does not find a fault that only a GPU of another maker has, as the known fault. The
  choice of the EP on such a GPU is a task of the host.

## Evidence

On `directml` with an Intel UHD Graphics 770, fp32 files gave wrong values for the second and the
third input of each batch of three, and right values for the first. skellytracker ADR-F5K4 (Reason)
names two of the files. The task of this change gives five models (secondary: this session ran no
model).

## Alternatives rejected

- `directml` as a deciding EP: it then also stops an fp16 file, which the user did not want.
- Limits of their own for fp32: no measurement gives them.
