# 110M — Workflow change: the line for a clear difference compares the same score of the upstream

**Status:** absorbed into [`parity.md#the-comparison-with-the-original`](../../model-addition-workflow/parity.md#the-comparison-with-the-original), [`phase-1-intake.md#accepted-near-misses`](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses), [`hand-over.md#session-steps`](../../model-addition-workflow/hand-over.md#session-steps), [`validation-and-publishing.md#publishing`](../../model-addition-workflow/validation-and-publishing.md#publishing), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: "Q175,176,177 yes", to three questions, one of them for this change; PR: pending). The user confirmed item 1. The user was told item 2 before the answer. A session wrote the rest. To confirm: items 3 to 6.

## Decision

The headings of the status hold the text.

1. An accepted difference can name another score of the upstream as the score of the row. The line
   for a clear difference then compares the score of the row with that same score of the upstream.
2. This is permitted only for a score that the upstream code itself uses to keep or to order its
   detections.
3. The intake cites the file and the line of that use. The reviewer opens the line.
4. Each box, each keypoint, each other score and each detection of one side only stay compared with
   the upstream as it is.
5. The measured effect of this acceptance is the mean and the largest difference between the two
   scores of the upstream, over all images. It permits no difference of another value.
6. The model card names the two scores and gives the two numbers of item 5.

## Reason

- The question, 2027-01-01: "When you've accepted that we report a different score from the original,
  can the check compare that score with the same score inside the original model?" The user was also
  told: "the rule should only allow a score the original model itself uses to keep or rank people."
  The answer: "Q175,176,177 yes".
- Before, the check compared two different quantities. It then measured the accepted choice, and not
  a fault of the file.
- Item 2: with each number of the upstream permitted, an author could name one that agrees with a
  wrong output. Item 4 finds a score that keeps other detections.

## Consequences

- This entry changes item 4 of
  [ADR-NHS9](NHS9-an-upper-limit-for-the-export-error.md) for the score of a row only. Its limits
  stay. It adds a case to item 10 of
  [ADR-Z8BV](Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md).
- The check does not show that the accepted score is a good score. The acceptance and the model card
  are for that.
- The evidence of ADR-NHS9 found no clear difference for the pose files of LibreYOLO26. Its
  reference had the class score, and not the score that LibreYOLO reports. Thus that result is a
  result of this rule, and not of the rule of that day.

## Evidence

- LibreYOLO 1.10.0, `libreyolo/postprocess/libreyolo26.py`, the function that decodes the outputs: it
  keeps a candidate only when its class score is above the limit, and it gives the class score to
  the NMS. After the NMS, it calculates the joined score
  `class ** (1 - w) * quality ** w`, removes the rows below the same limit, and reports it.
- Secondary, from LibreYOLO-Exporter ADR-D3TV, 2027-01-01, 19 images: the mean difference between the
  class score of the row and the reported score is 0.10 to 0.12, and the largest is 0.36. The limit
  is 0.05, so each of the 10 pose files failed. No person is missing or extra, and no keypoint moves.
  Each other check passes. No run with the new text exists yet.

## Alternatives rejected

- A larger limit for the score: it also hides a damaged score output of each model.
- No score check for such a model: a damaged score output then has no line for a clear difference.
- The joined score in the row: it gives about two times the detections (LibreYOLO-Exporter
  ADR-D3TV).
