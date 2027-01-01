# Z8BV — Workflow change: who accepts a known difference, and what the gate does with it

**Status:** absorbed into [`phase-1-intake.md#accepted-near-misses`](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses), [`phase-1-intake.md#final-verdict`](../../model-addition-workflow/phase-1-intake.md#final-verdict), [`parity.md#the-comparison-with-the-original`](../../model-addition-workflow/parity.md#the-comparison-with-the-original), [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`validation-and-publishing.md#publishing`](../../model-addition-workflow/validation-and-publishing.md#publishing), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: the answers of [Reason](#reason); PR: pending). The user confirmed items 1 to 3, the first sentence of item 4 and the first sentence of item 6. A session wrote the rest. To confirm: the second and the third sentence of item 4; items 5 and 7 to 10; the rest of item 6.

## Decision

The headings of the status hold the text.

1. An official model: the author explains and measures the difference, and the FreeMoCap team
   accepts or rejects it in the review.
2. A model that another publisher publishes from their own source: the publisher decides. Their
   paperwork shows the difference and its size.
3. A private import: nobody accepts. The limits of the plugin decide.
4. The check applies the accepted difference to the two sides, and compares the rest with the
   normal strict limits. To do this, the author calculates the reference again with the upstream
   code and the value of the sidecar for each step that an acceptance names. `final_limit` keeps no
   margin.
5. The final arrays stay the values of the upstream library. The changed reference has its own
   arrays, `__accepted_<name>`.
6. "Official" means a Hugging Face repository that the FreeMoCap team owns, also the experimental
   one. The team accepts also when a member of the team is the author. An agent never accepts.
7. For an official model, these cannot be accepted: a clear difference, a `gap`, a difference with
   no known cause, and a different number of detections with no explanation.
8. A difference of the input tensor can be accepted only when each value is within 0.05 on the
   0-255 scale. The comparison is after the normalization, so it also finds a wrong mean or divisor.
9. The model card of a published model lists each deviation from the upstream model.
10. No difference between `__accepted_` and the final arrays is above the measured effect that the
    acceptance names. Thus an accepted step does not hide another fault.

## Reason

- The question, 2027-01-01: "Are you happy for the FreeMoCap team to accept known differences for
  official models, and for other publishers to decide for their own?" Its table had three rows:
  items 1, 2 and 3. It also gave the first sentence of item 4.
- The answer of the user: "Oh, yeah, good point. Yes, free mocap team accepts rules for the models
  that we publish to the official Hugging Face repositories. Everyone else can accept their own."
- The later question: "Does the experimental Hugging Face repo count as official?" The answer of
  the user: "Q173 yes".
- The user, on the purpose: "to make sure that the exported model is not wildly different from the
  original model, and people are aware of any deviations that happen." Item 9 is for the second
  part.
- Before, an accepted difference above the limit of the gate stayed a blocking row
  ([ADR-1DGM](1DGM-an-accepted-near-miss-does-not-block-a-sidecar.md) item 8). The acceptance had
  no effect there.
- The reference has the same step as the sidecar. Thus each other fault of the package is above a
  limit with no margin, and it fails.

## Consequences

- This entry changes items 8 and 11 of ADR-1DGM. That entry also rejected "An acceptance by the
  exporter". For a publisher of their own model, this is now permitted.
- Each acceptance that an intake has now stays valid.
- The changed reference can copy an error of the sidecar. Thus the reviewer reads the script
  ([A model PR](../../model-addition-workflow/hand-over.md#session-steps)).

## Evidence

[The measurement](../evidence/export-error-of-four-model-families.md), 2027-01-01:

- LibreYOLO26, 10 files in fp32, 19 images: the largest difference of a position is 0.499 px before
  and 0.004 px after the change of one step, the scale.
- RF-DETR, 4 sizes, 14 images: the input tensors differ by 0.0133 or less on the 0-255 scale. In
  fp32, a box then moves by 0.037 px or less, and a score changes by 0.00037 or less. The sigmoid of
  the score rounds in another way, by 0.00000012 or less. Thus one model can have two accepted
  steps.

## Alternatives rejected

- A larger limit for the model: it also hides each other fault up to that size.
- The steps of the package on the outputs for the upstream tensor: the array file cannot hold these
  outputs.
