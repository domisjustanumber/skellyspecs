# 74DC — Workflow change: a pipeline with an `@prev` input is compared stepwise with an upstream program

**Status:** accepted, 2026-12-26 (user: item 1; a session wrote items 2 to 4, which are to confirm).

## Decision

The text is in
[Compare a pipeline with an upstream program](../../contributions.md#compare-a-pipeline-with-an-upstream-program).

1. The user answered "70 agree." to a question on the comparison of the hand pipeline with
   MediaPipe. One condition of the question was: "each frame starts from Google's previous
   result".
2. A stepwise run: on frame `t`, the value of each `@prev` input comes from the final output
   of the upstream program for frame `t - 1`. On the first frame, each `@prev` value is empty.
   A temporal node keeps its own state.
3. The parity script makes the `@prev` value from the output of the upstream program. The
   pipeline intake lists each step. When the upstream program does not give a value that an
   `@prev` input needs, the pipeline has no stepwise run, and its chain run is `to run`.
4. A free run is a measurement. It is not a part of the result of a chain run.

## Reason

- A pipeline with a loop makes the box of frame `t` from its points of frame `t - 1`. A small
  difference of one frame changes the crop of the next frame, and the difference grows. A free
  run then measures the loop and not one frame.
- The rule is here and not in the sidecar workflow: `@prev` is a term of the pipeline spec.
  The rules of the chain run are in the sidecar workflow
  ([ADR-BJ1D](../../../model-sidecars/decisions/entries/BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md)).

## Evidence

- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. With one warp on the two sides, on 4,876 hands: the stepwise run
  has 0 missing, 0 extra and a median of 0.0034 px; the free run has 22 missing, 25 extra and
  a median of 0.1378 px.
- No host of this spec did a stepwise run.

## Consequences

- skellytracker: a test that does a chain run of a pipeline gives each `@prev` value from
  outside the pipeline.

## Open work

- The user confirms items 2 to 4
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
