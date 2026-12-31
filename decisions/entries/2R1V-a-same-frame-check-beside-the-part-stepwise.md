# 2R1V — Workflow change: a same-frame check beside the part `stepwise`

**Status:** proposed, 2026-12-30 (skellyspecs session; a review of the draft of ADR-DP0T).

## Decision

This entry is a proposal. No normative document states a rule of it. It needs
[ADR-DP0T](DP0T-a-chain-run-with-more-than-one-final-output.md), which permits a final output
with no part `stepwise`. In the stepwise run of ADR-DP0T, each step that reads the port of that
final output gets the output of the pipeline.

The proposed wording, for the item "A final output with no part `stepwise`" of
[A chain reference](../../model-sidecars/model-addition-workflow/parity.md#a-chain-reference):

1. A **same-frame check** is one more stepwise run, beside the part `stepwise`. In it, each
   step of frame `t` that reads the port of a final output with no part `stepwise`, or a port
   on the path from its model to that port, gets the output of the upstream program for frame
   `t`; the entry of `chain_check` names which. The parity script puts that output into the
   form of the port. The steps before that port do not run: no compared value comes from them.
   Each `@prev` input of the other final outputs gets its value as in each stepwise run.
2. A same-frame check compares each other final output whose path reads that port, with the
   pairing rule and the quantities of its part `stepwise`.
3. A same-frame check replaces no part. The part `stepwise` of each other final output runs
   with the output of the pipeline at that port, and it keeps its limits and its result.
4. The user sets one limit for each quantity of a same-frame check before the run. The intake
   cites that decision. A run with no limit of the user is a measurement.
5. A same-frame check confirms no value. A negative control is a run of a part.
6. The chain run is `pass` only when each same-frame check passes.
7. `chain_check` records the check in a key of its own: the port that gets the output of the
   upstream program, and the limits, the measured quantities and the counts of each final
   output that the check compares.
8. A host does the check as a replay of that port in a run on frames in order
   ([Taps](../../tracker-pipelines/taps.md#behaviour) item 3). The pipeline spec must then
   permit a replay on a video: item 5 of that heading and `V-pipeline.taps-3` refuse it. A
   port never has two values on one frame.

The question for the user has three answers.

- Form C, the text that lands with ADR-DP0T: no same-frame check. The user sets the limits of
  the part `stepwise` again, from a run with the output of the pipeline at the port. This
  entry is then `rejected`.
- Form A, this entry: the run with the output of the upstream program at the port is an added
  check. The user then sets two groups of limits for each other final output: the limits of
  its part `stepwise`, which hold the difference of the final output with no part `stepwise`,
  and the limits of the same-frame check, which do not.
- Form B: that run is the part `stepwise` itself, and the chain run has no run with the output
  of the pipeline at the port. Then no part tests a value that only a loop step before that
  port reads, and each such value gives the result `fail` (ADR-DP0T item 5). A pipeline with
  such a value then cannot pass.

## Reason

- The session of the exporter of MediaPipe Holistic reports this fact. The limits that the
  user accepted for the part `stepwise` of the hands and the face ("Q15, yes." in ADR-DP0T)
  were taken with the output of the upstream program at the port of the body, on the same
  frame. That run is not the run that ADR-DP0T item 4 defines. The measurement of that run on the
  full recording is not done. The difference of the body has no limit in a run on frames in
  order, and the part `stepwise` of ADR-DP0T puts it into the quantities of the hands and the
  face.
- Thus the part `stepwise` of ADR-DP0T can fail limits that the same-frame run passes, for a
  cause that is not a mistake of the hand models or the face model.
- A first draft made the same-frame run the part itself, and let the intake say "the exporter
  chose the value" for each value that only a loop step before the port reads. A review found
  a case: a wrong expansion ratio of the box that a node makes from the body points of the
  frame before. The part `image` does not run that node, the same-frame run does not read its
  result, and the chain run passes. A value that passes with no check is the state that
  [ADR-5WFS](../../model-sidecars/decisions/entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)
  item 6 removed.

## Consequences

- With form A, the exporter measures the part `stepwise` of each other final output with the
  output of the pipeline at the port, and the user sets or confirms its limits.
- skellytracker: a replay tap must read a tap of a video run, and the parity script writes the
  files of a tap that no run of the host recorded. The match of `tap.json` with the run
  ([Taps](../../tracker-pipelines/taps.md#behaviour) item 4) needs a rule for such a tap.
- `tools/parity_check.py` gets the new key of `chain_check`. `parity_format` follows the rule
  of [ADR-5F2Q](5F2Q-the-format-number-of-a-parity-file-is-2.md) item 2 at that time.

## Alternatives rejected

- A third kind of value with no control, for the values that only a loop step before the port
  reads: the case of Reason.
- A port with two values on one frame in the host, one for the steps of the same frame and
  one for the `@prev` inputs: the second value reaches no compared value of the run.
- A new source node type in place of the replay tap: a change of the closed node set.
