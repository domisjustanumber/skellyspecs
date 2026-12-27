# 1DGM — Workflow change: an accepted near-miss does not block a sidecar

**Status:** absorbed into [`phase-1-intake.md#verdicts`](../../model-addition-workflow/phase-1-intake.md#verdicts), [`phase-1-intake.md#accepted-near-misses`](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses), [`phase-1-intake.md#blocking-rows`](../../model-addition-workflow/phase-1-intake.md#blocking-rows), [`phase-1-intake.md#final-verdict`](../../model-addition-workflow/phase-1-intake.md#final-verdict), [`hand-over.md#session-steps`](../../model-addition-workflow/hand-over.md#session-steps), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry; PR: pending). The answer covers each item, also item 10, which the text marks "To confirm". A session wrote the entry on 2026-12-25.

## Decision

The text is in
[Accepted near-misses](../../model-addition-workflow/phase-1-intake.md#accepted-near-misses),
[Blocking rows](../../model-addition-workflow/phase-1-intake.md#blocking-rows) and
[Final verdict](../../model-addition-workflow/phase-1-intake.md#final-verdict) of phase 1.

1. The verdict of an intake row is a fact about the sidecar against an upstream chain. An
   acceptance of a difference does not change the verdict: the row stays `near-miss`.
2. A model can have two upstream chains: the origin of the weights and the parity reference, the
   library that `upstream` of the parity manifest names. Each `near-miss` row names its chain.
   With one upstream, the two chains are the same. A row is `exact` only when it agrees with
   each chain. A row that differs from the two chains needs an acceptance for each difference.
3. An accepted near-miss is a `near-miss` row that cites three things: the decision of the user,
   by entry and item; the measured effect on the final outputs; and primary evidence of the
   upstream value.
4. The words of the user, or the question that they answer, name the model, the property, the
   two values and the measured effect. An acceptance of a class of differences does not make a
   row accepted. An acceptance for one model is not cited for another model.
5. The measurement gives the number of inputs that reach the difference. For a branch that no
   image reaches, it gives the effect on a constructed input.
6. An accepted near-miss is not a blocking row. It gets no proposal to phase 2.
7. The final verdict is `describes` when each row is `exact`, `out of scope` or an accepted
   near-miss, and parity passes. Row G6b does not change. The Final verdict table of the intake
   lists each accepted near-miss.
8. One limit applies only to a difference against the parity reference: the parity gate gives
   a `pass` with its limits as they are. If the gate fails because of the difference, the row is blocking. A larger limit needs
   its own decision of the user on the gate.
9. The gate does not see a difference against a chain that is not the parity reference. Its
   only evidence is the measurement that the row cites.
10. To confirm: a value of a field that the spec has, when "Considered and deliberately not
    added" holds the value, is a `near-miss`, and the user can accept it. This narrows the text
    that called each item of that list a gap. A property with no section and no field, or one
    that the spec calls out of scope, stays a `gap`, and a `gap` cannot be accepted.
11. Only the user accepts a difference. An entry with no word of the user does not make a row
    accepted.
12. The reviewer checks the chain, the parts of items 3 to 5 and the two limits
    ([Session steps](../../model-addition-workflow/hand-over.md#session-steps)).

## Reason

Two texts did not agree. Phase 1 made each `near-miss` row a blocking row, so a model with one
different detail got no sidecar.
The parity text of that date had a reference on the input tensor, which permitted differences of
the preprocessing that the user accepted, and it told the intake to name them
([ADR-BJ1D](BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md) removed that reference). An exporter reported this conflict. A difference that the user accepted, and whose effect
is measured, needs no spec change: a proposal for it asks the user the same question again.

## Consequences

- A sidecar can have a value that does not describe the upstream exactly. The intake shows each
  such value: the row keeps the verdict `near-miss`, and the Final verdict table lists it.
- The parity gate does not become weaker. Item 8 keeps its limits.
- A difference against the origin of the weights, when the parity reference is another chain,
  has no gate: the measurement of the row is its only proof.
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
