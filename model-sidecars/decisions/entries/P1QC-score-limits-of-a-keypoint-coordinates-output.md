# P1QC — Workflow change: the parity limits of the score of a `keypoint_coordinates` output

**Status:** absorbed into [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), [`parity_check.py`](../../../tools/parity_check.py), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (user: "Q112 to 118, yes.", to the questions Q112 to Q118 of the design of this change, each with a recommendation that "yes" accepts; PR: pending). [The evidence](../evidence/score-limits-of-a-keypoint-coordinates-output.md#the-questions-and-the-answer) holds each question. [Notes at acceptance](#notes-at-acceptance) tells which items each answer covers. [open-work.md](../open-work.md) lists the points to confirm.

## Decision

The status line gives the places of the text. The entry amends item 9 of
[ADR-4DET](4DET-score-component-of-a-keypoint-coordinates-output.md): the gate judges a
`score` component with the limits of a score, in the raw check and in check 3.

1. `raw_limit` of a `keypoint_coordinates` output with `score` in its `components` is a
   mapping `{keypoint: <number>, keypoint_score: <number>}`. `keypoint` is each value of a
   component that is not `score`. `keypoint_score` is each `score` value. The mapping has
   exactly these two keys: for another value, the gate fails the array file. An output with
   no `score` component keeps one number.
2. `keypoint` has the value that the one number had. `keypoint_score` has the value of a score
   output: 0.0001 with fp32 and 0.002 with fp16.
3. The comparison of fp16 with fp32 on a GPU EP does not change
   ([ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md)): the mean of
   each kind of score is 0.05 or smaller. The `score` component is a score of a keypoint of
   that rule, and the exporter records its mean. The difference 0.106 of the fp16 body
   model on `trt-rtx` is recorded as behaviour of that EP.
4. An array file of a top-down model with the `coordinate` decode has the new array
   `<item key>__final_keypoint_scores`, float32, (P), when the output has `score` in its
   `components`: the score of each keypoint as the upstream library gives it. `final_limit`
   has `keypoint_score` only with that array: the export error of the score, the measured
   value with no margin ([ADR-MJ9R](MJ9R-final-limit-in-the-final-quantity.md)).
5. Check 3 of the gate has the rule of the packed form
   ([ADR-5DVQ](5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md) item 6). It
   applies the missing rule to the stored keypoints with the stored scores. A keypoint that
   is missing on the two sides passes. One that is missing on one side passes only when the
   score of the other side is `keypoint_score` or smaller. The score of each other keypoint
   must be within `keypoint_score` of the stored score.
6. A file of a model of a chain reference has no such array: it has no final array,
   and the chain run compares no score of a keypoint. This stays open work.
7. `parity_format` stays 2. The state of the sidecars and pipelines branches reads 1, and no
   program release read 2
   ([ADR-5F2Q](../../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md)
   item 2;
   [ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
   item 4). The list of the value 2 gets the changes of items 1 and 4.
8. `tools/parity_check.py` checks the form of each value of `raw_limit`, and it requires
   `keypoint_score` of `final_limit` if and only if the file has the array. It does not read
   the sidecar: the gate refuses another value of item 1.

## Reason

- The one number was the limit of a coordinate: 0.05 with fp32 and 1.0 with fp16 for
  `coordinate_space: pixel`. With fp16, each score in `[0, 1]` passed.
- ADR-5DVQ corrected the same defect for a `packed_detections` output, with the keys
  `keypoint` and `keypoint_score`.
- Item 2: a host reads a score against a threshold, and the smallest one in use is 0.1. The
  limit 0.002 is 2 % of it, and 1.0 is 10 times it. The four starting values of `raw_limit`
  are about 10 times the noise between two CPU sessions (skellytracker ADR-T41E): a score in
  another output form is expected to have the same noise; it is not measured.
- Item 3: the raw limit never judges a GPU EP. ADR-V59Y rejected a limit for the largest
  difference of one item, because healthy files fail it.
- Items 4 and 5: the exception needs the score of the stored side. The raw array holds the
  score of the ONNX file, not of the source: an export fault that gives each score as `0`
  then passes as "missing on the two sides".
- Item 7: no parity file that exists has a `score` component, so no file changes
  (Evidence).

## Consequences

- MediaPipe-Exporter writes the mapping for `mediapipe-pose35`, the one model with a `score`
  component. No other exporter changes a file.
- skellytracker, to do: the limit of each kind in step 2 of its model gate, the refusal of
  another form of `raw_limit`, and check 3.

## Evidence

- [The parity limits of a score component](../evidence/score-limits-of-a-keypoint-coordinates-output.md).

## Alternatives rejected

- Keys by the name of a component, for example `{x, y, z, score}`: a second name for
  `keypoint` and `keypoint_score`. In the packed mapping, `score` is the score of a row.
- One number stays valid, as for the packed form: the defect stays.
- A new key beside `raw_limit`: the key set of an item of `files` is exact.
- Check 3 with the stored raw score and no new array: see Reason.
- A limit from the measured GPU values with a margin: such a number is
  above the threshold 0.1.
- `parity_format: 3`: each parity file of three exporters changes for no gain.
- A score quantity of the chain run in this change: the user sets each limit of a chain run.

## Notes at acceptance

- Q112 covers item 1, Q113 item 2, Q114 item 3, Q115 item 4, Q116 the two rules of item 5 on
  a missing keypoint, Q117 item 7 and Q118 item 6.
- The words of the user do not confirm these. A session chose them:
  - The key names of the mapping, and that `keypoint` also holds `z`.
  - That the gate, and not the tool, refuses a `raw_limit` that is not the mapping with the
    two keys, also when no input tensor is equal, and a mapping of another output form.
  - Item 8, for each output form.
  - The name, the type, the shape and the order of the array; that its value is the value
    of the upstream library after its activation, in `[0, 1]`, with no threshold.
  - That `keypoint_score` of `final_limit` is over the items whose instance is present on
    the two sides, and that it includes a keypoint that is missing on one side.
  - In check 3: the last rule of item 5, which only the recommendation of Q115 implies;
    the score `1.0` for a file with no array; no rounding allowance for a score; that a
    depth that is not finite makes a stored keypoint missing; the failure of each item
    when a file with a `score` component has no array.
  - In check 4: a keypoint that is missing on a side has no depth check.
