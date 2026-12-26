# 1DGM — Workflow change: an accepted near-miss does not block a sidecar

**Status:** proposed, 2026-12-25 (skellyspecs session; no issue). To confirm: the user has not answered.

## Decision

The text is in
[Accepted near-misses](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses),
[Blocking rows](../../model-addition-workflow/phase-1-intake.md#blocking-rows) and
[Final verdict](../../model-addition-workflow/phase-1-intake.md#final-verdict) of phase 1.

1. The verdict of an intake row is a fact about the sidecar against the upstream. An acceptance
   of a difference does not change the verdict: the row stays `near-miss`.
2. An accepted near-miss is a `near-miss` row that cites two things: the decision of the user
   that accepts this difference, by entry and item, and the measured effect of the difference on
   the final outputs, with the evidence.
3. An accepted near-miss is not a blocking row. It gets no proposal to phase 2.
4. The final verdict is `describes` when each row is `exact`, `out of scope` or an accepted
   near-miss, and parity passes. Row G6b does not change. The Final verdict table of the intake
   lists each accepted near-miss.
5. An accepted near-miss of the preprocessing, with a
   [reference on the input tensor](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor),
   is also in `input_check.accepted_differences` of the parity manifest. The two lists agree.
6. Each other accepted near-miss must be a difference with which the parity gate gives a `pass`
   with its limits as they are. A difference that needs a larger limit needs its own decision
   of the user on the gate.
7. Only the user accepts a difference. An entry with no word of the user does not make a row
   accepted.
8. The reviewer makes sure that each accepted near-miss cites a decision of the user and a
   measurement ([Session steps](../../model-addition-workflow/hand-over.md#session-steps)).

## Reason

Two texts did not agree. Phase 1 made each `near-miss` row a blocking row, so a model with one
different detail got no sidecar.
[A reference on the input tensor](../../model-addition-workflow/parity.md#a-reference-on-the-input-tensor)
permits differences of the preprocessing that the user accepted, and it tells the intake to name
them. An exporter reported this conflict. A difference that the user accepted, and whose effect
is measured, needs no spec change: a proposal for it asks the user the same question again.

## Consequences

- A sidecar can have a value that does not describe the upstream exactly. The intake shows each
  such value: the row keeps the verdict `near-miss`, and the Final verdict table lists it.
- The parity gate does not become weaker. Item 6 keeps its limits.
- The reviewer has one more check for a model PR.

## Alternatives rejected

- A new verdict word, `accepted`. A verdict tells how the sidecar compares with the upstream.
  The acceptance is a decision about the row, not a result of the comparison. A new word also
  hides that the detail differs.
- The verdict `exact` with a note. The row is not exact. A reader that counts the `exact` rows
  gets a wrong result, and a known near-miss must not get the verdict `exact`
  ([Near-misses seen so far](../../model-addition-workflow/mapping-hints.md#near-misses-seen-so-far)).
- An acceptance by the exporter. The exporter makes the sidecar, so it cannot also decide that a
  difference of the sidecar is good.

## Open work

- The user accepts or refuses this entry
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
