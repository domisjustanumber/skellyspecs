# 74DC — Workflow change: a pipeline with an `@prev` input is compared stepwise with an upstream program

**Status:** absorbed into [`contributions.md#compare-a-pipeline-with-an-upstream-program`](../../contributions.md#compare-a-pipeline-with-an-upstream-program), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: item 1; a session wrote items 2 to 5). On 2026-12-26 the user accepted items 2 to 5 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?"; the question lists this entry; PR: pending).

## Decision

1. The user answered "70 agree." to a question on the comparison of the hand pipeline with
   MediaPipe. One condition of the question was: "each frame starts from Google's previous
   result".
2. A stepwise run: on frame `t`, the value of each `@prev` input comes from the final output
   of the upstream program for frame `t - 1`. On the first frame, each `@prev` value is empty.
   A temporal node keeps its own state.
3. The parity script only puts the final output of the upstream program into the form of the
   port that holds the final output of the model chain. When an `@prev` input names another
   port, the nodes of the package make its value from that port. Code of the script does no
   step of a node. The pipeline intake names the port.
4. When the upstream program does not give its final output in a form that fills the port, the
   pipeline has no stepwise run. The chain run is then not done, and parity is `to run`.
5. A free run is a measurement, recorded only in the pipeline intake. It is not a part of the
   chain run.

A pipeline with an `@prev` input also has the part `image` of the chain run. That rule is in
the sidecar workflow
([ADR-BJ1D](../../../model-sidecars/decisions/entries/BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md)).

## Reason

- A pipeline with a loop makes the box of frame `t` from its points of frame `t - 1`. A small
  difference of one frame changes the crop of the next frame, and the difference grows. A free
  run then measures the loop and not one frame.
- Item 3: a script that makes the box of the next frame with its own code replaces a node of
  the loop. A wrong param of that node, for example its `expand_ratio`, then passes the run.
- The rule is here and not in the sidecar workflow: `@prev` is a term of the pipeline spec.

## Evidence

- Secondary: MediaPipe-Exporter-v2 ADR-JFX7, read at the commit
  `78e0584a04b9dddda9041de3d9e81dd182f687ca` of its branch `v2`, which is local. This session
  did not run its scripts. With one warp on the two sides, on 4,876 hands: the stepwise run
  has 0 missing, 0 extra and a median of 0.0034 px; the free run has 22 missing, 25 extra and
  a median of 0.1378 px.
- The script of that run makes the box of the next frame with its own code (its ADR-23N0, at
  the commit `66765a137dc6245b7b53851cb75d040b78f30086`: "The script, not the package, does
  the tracked box"). It is thus not a stepwise run of item 3.
- No host of this spec did a stepwise run.

## Consequences

- skellytracker: a test that does a chain run of a pipeline gives the final output of the
  upstream program to the port that holds the final output of the model chain, and runs each
  node of the loop.
