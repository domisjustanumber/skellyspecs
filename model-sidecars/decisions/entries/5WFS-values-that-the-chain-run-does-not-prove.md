# 5WFS — Workflow change: a value that the chain run does not prove

**Status:** proposed, 2026-12-26 (skellyspecs session).

## Decision

This entry changes item 9 of
[ADR-BJ1D](BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md). That item
says: each negative control must fail in one part or more, else the result of the chain run is
`fail`, and the reviewer does one control or more again. Each other item of ADR-BJ1D stays.

1. A control that fails in no part does not prove its value. The result of the chain run is
   then `fail`, unless the value is in the list `unproven` of `chain_check`.
2. A value can be in the list only when each of these is true:
   - The upstream source gives the value, at the version that the intake pins. The list cites
     the file and the line. The default of an option counts. "The upstream does not have this
     step" counts when the intake names each step of the upstream that was read.
   - The exporter did not make the value and did not choose it. A constant of a step that the
     export put into a graph, and a value that is not the value of the upstream source, are
     never in the list.
   - The control ran in each part that uses the value, and the list has its quantities. A
     value with no control run is never in the list.
   - When the control changes the final output of one input or more, the intake gives the
     number of those inputs, and the median and the 95 % point of the run and of the control
     on them. These numbers are not a gate.
   - The user accepted the value by its name, with these numbers.
3. The reviewer does the control of each value of the list again, and reads its source line.
4. `chain_check` has the required key `unproven`, which can be `[]`. The Final verdict table of
   the intake lists each value of it. `parity_format` stays 2: no program release read the
   value.
5. Two kinds of value are not values that the run must prove, and have no control: a value
   with no other form that loads, and a value that cannot change the compared output (a
   label, a skeleton edge, a value of a node after the compared port). The intake names the
   check that each one has in place of a control.

[A chain reference](../../model-addition-workflow/parity.md#a-chain-reference),
[Manifest](../../model-addition-workflow/parity.md#manifest) and
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files)
hold the text.

## Reason

- **The order.** The rule came after a run. The chain run of the hand models had 52 negative
  controls: 50 failed, and two failed in no part. By item 9 of ADR-BJ1D, the result was
  `fail`. A session then wrote this rule. It was not fixed before the run to which it applies
  first, and the reader must know that.
- A control inside each limit shows that the two forms are equally near to the upstream on
  these inputs, by the limits of the user. The proof that the value is correct on other
  inputs is lost: the source line gives it.
- Without conditions, a weak run can move each control that does not fail into the list and
  get `pass`. The conditions of item 2 and the reviewer of item 3 prevent this.
- The gate keeps its two results (ADR-BJ1D item 10): skellytracker needs one of them. The
  list is in `chain_check` and in the Final verdict table, so that `pass` does not hide it.

## Evidence

Secondary: MediaPipe-Exporter-v2, branch `v2`, which is local: ADR-5XP6 at the commit
`eb43809eda6ac6e4a29e21e187c2e911ff739966`, and ADR-Y6GT and the two sidecar files at the commit
`a3bf880006c863f4807ef38ad9350d806f2adfb5`. This session did not run its scripts and did not
read the upstream lines that they cite.

- The first run (ADR-5XP6): 50 of 52 controls fail. The two others are `clamp_boxes` of the
  palm detector and `square_long` of the node that makes the hand box from the palm.
  - `clamp_boxes: true` in place of `false`: each quantity is inside its limit (the part
    `image` has 2.15 px at the 95 % point, against 2.02 px). 42 of 3,324 frames have a palm
    box over the edge of the image. On these frames, the median is 0.24 px with `false` and
    0.65 px with `true`, and the 95 % point is 3.1 px and 18.1 px.
  - `square_long: false` in place of `true`: no quantity changes.
- After that run, the exporter set two sidecar values to the option values of the upstream:
  `maintain_aspect_ratio: false` of the hand model and `class_agnostic: true` of the palm
  detector. Before, the sidecars had the opposite values. The wrong value of each of the two
  controls is now the opposite one.
- The next run (ADR-Y6GT), with these sidecars: four controls fail in no part, the two of the
  first run and these two. The numbers of these two come from this run only:
  - `class_agnostic: false`: no output changes. The model has one class.
  - `maintain_aspect_ratio: true`: the output of 2,529 frames changes in the part `image`. On
    them, the 95 % point is 2.019 px with `true` and 2.027 px with `false`.
- In that run, `square_long: false` changes 2,535 frames of the part `image`: 2.069 px at the
  95 % point on them, against 2.035 px. Three other controls change no output: they are
  labels or skeleton edges.

## Considered and deliberately not added

| Form | Why it is not added |
|---|---|
| A largest number of values in the list | No source gives a number. Items 2 and 3 limit the list. |
| A gate "the run must be nearer than the control on the inputs that the control changes" | For a value that changes nothing on the inputs, the numbers differ only by chance. |
| A key of `unproven` for the numbers on the inputs that the control changes | The intake has them. A key comes when a program must read them. |

## Consequences

- An exporter adds `unproven` to `chain_check`. Without the key, `tools/parity_check.py`
  refuses the manifest.
- The hand models: four values can be in the list after the user accepts each one by name:
  `clamp_boxes`, `square_long`, `class_agnostic` and `maintain_aspect_ratio`. The numbers of
  the last two come from the next run, not from the run of 52 controls. The user has not
  accepted a value.
- skellytracker: no code reads `chain_check`. The reviewer does each control of the list.

## Alternatives rejected

- A second input set that is fixed before a new run, for example hands at the edge of the
  image: it needs a third part and new limits of the user, and it proves nothing for a value
  that changes no output.
- Only the vectors of the step: they do not prove that the upstream has the same value.
