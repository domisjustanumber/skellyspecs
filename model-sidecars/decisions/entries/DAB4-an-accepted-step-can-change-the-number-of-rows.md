# DAB4 — Workflow change: an accepted step can change the number of rows of the reference

**Status:** absorbed into [`parity.md#the-comparison-with-the-original`](../../model-addition-workflow/parity.md#the-comparison-with-the-original), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), [`phase-1-intake.md#accepted-near-misses`](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses), [`hand-over.md#session-steps`](../../model-addition-workflow/hand-over.md#session-steps), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (session: a repair of ADR-Z8BV that changes no limit; PR: pending). The user was told of it before the landing, and was not asked. To confirm: items 1 to 6.

## Decision

The headings of the status hold the text.

1. The `__accepted_` arrays can have another number of rows than the `__final_` arrays. The type and
   the columns stay the same.
2. This applies only to a file with `__final_boxes`, and only when an accepted step adds or removes a
   detection.
3. The rows of the two references are paired as in the comparison of fp16 with fp32. The measured
   effect gives the number of rows of one side only.
4. The intake names each of these rows: the image, the class, the box, the score and the accepted
   step that causes it. A row with no name is above the measured effect, and the file fails.
5. The arrays of one item that the gate uses have the same number of rows. `tools/parity_check.py`
   checks this, the type and the columns.
6. The line for a clear difference counts each of these rows. `parity_format` stays 2.

## Reason

- The user was told, 2027-01-01: "the spec has no way to record a different number of boxes. That's a gap in my
  wording, so I'll fix it in the same update, without loosening any limit."
- Before, an `__accepted_` array had the shape of its final array. Thus a file could not hold an
  accepted step that removes one detection, although the step was in each limit.
- Item 4: a number alone can hide a lost detection behind an accepted one.
- The script changes only the named step of the upstream code. Thus a detection that the ONNX file
  or the package loses stays in `__accepted_`, and the gate finds it.

## Consequences

- This entry changes item 5 of
  [ADR-Z8BV](Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md) for the shape only.
- The tool does not read the intake. The reviewer checks item 4.
- Each file that is valid now stays valid.

## Evidence

Secondary, from LibreYOLO-Exporter ADR-D3TV and its gate run of 2027-01-01, 19 images: the detection
files `s`, `l` and `xl` of LibreYOLO26 have one detection fewer than LibreYOLO, of 142, 160 and 167.
The cause is that a row has only the best class of its cell, and LibreYOLO can report two.

## Alternatives rejected

- An empty row, for example of NaN, in place of a removed detection: an added detection has no
  such form, and each reader needs one more rule.
- The number of rows in the acceptance, with no names: see the reason of item 4.
