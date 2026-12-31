# DP0T — Workflow change: a chain run with more than one final output

**Status:** absorbed into [`parity.md#a-chain-reference`](../../model-sidecars/model-addition-workflow/parity.md#a-chain-reference), [`parity.md#manifest`](../../model-sidecars/model-addition-workflow/parity.md#manifest), [`parity.md#array-files`](../../model-sidecars/model-addition-workflow/parity.md#array-files), [`parity.md#the-gate-on-the-reference-files`](../../model-sidecars/model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`contributions.md#compare-a-pipeline-with-an-upstream-program`](../../tracker-pipelines/contributions.md#compare-a-pipeline-with-an-upstream-program), [`parity_check.py`](../../tools/parity_check.py), 2026-12-30 (absorb at landing; PR: pending). It was accepted on 2026-12-30 (user: the three answers of [Reason](#reason), given for one model chain in the session of its exporter; a session wrote items 1 to 9 as rules for each model chain, and they are to confirm; PR: pending). Also to confirm: the reviewer does not do a copy check again (item 6); a count of 1 is enough (item 3); the rule of the port (item 2).

## Decision

The headings of the status state each rule. The entry changes rules that
[ADR-5WFS](../../model-sidecars/decisions/entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)
keeps from ADR-BJ1D, and item 4 of
[ADR-74DC](../../tracker-pipelines/decisions/entries/74DC-a-pipeline-with-a-loop-is-compared-stepwise.md).

1. A chain reference needs that the upstream program gives no input tensor of a model of the
   model chain. The condition "it gives only its final output" goes. A model can give the
   input of two models.
2. A final output is an output of the upstream program that a port of the pipeline file holds.
   The chain run compares each one. Its port is the last port, before a join with another
   output, that holds its instances and keypoints after each step that the upstream program
   does before it gives the output. Two outputs with one port are one final output. Two ports,
   or a port of two models, need a spec change. The intake lists each output of the upstream
   program with its port, or with the reason for none. Each model on the path to a final
   output is a model of the chain.
3. Each final output has its own pairing rule, quantities and limits in each part. A part
   passes when each quantity of each final output passes. A control fails in a part when a
   quantity of one final output is above its limit. A part compares a final output only with
   one upstream instance or more and one pair or more. If not, parity is `to run`.
4. A final output has no part `stepwise` when the output of the upstream program does not fill
   its port, the user accepted this for that final output, another final output has the part,
   and each loop step of that final output is on the path to a final output with the part. In
   the stepwise run, each `@prev` input whose value comes from that port gets the output of
   the pipeline. The intake lists the values that these loop steps read. The exporter records
   the quantities of a free run of that final output, with no limit. With no decision of the
   user, parity stays `to run`.
5. A part tests a value only when a step that reads the value runs in it, and a compared value
   comes from the result of that step. A control counts only in such a part. A value that no
   part tests gives `fail`, unless it is one of the two kinds of value with no control.
6. A copy check is one more comparison of one final output in one part. Code of the exporter,
   a copy of steps of the upstream program, does these steps in place of the steps of the
   sidecar path. The copy is never the upstream side. The check exists only with limits of the
   user, and the exporter must not leave out a check that has them. It replaces no part and
   confirms no value. The chain run is `pass` only when each copy check passes. The manifest
   records the copied steps with their source lines, the replaced steps and the code. The
   reviewer reads the code and does not run it.
7. `chain_check` has `final_outputs`, a mapping from the port of a final output to its record,
   in place of `pairing`, `final_output` and `parts`. Each part has `counts`. `measured` of a
   control names the final output and then the part. A source check names each final output
   of a part. A model chain with one final output has one key, and no other form. The manifest
   of a model of two chains has the `chain_check` of one, and its intake names the other.
8. `parity_format` stays 2
   ([ADR-18SZ](18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md) item 4):
   no program release read the value 2.
9. The array file of a model of a chain reference still has no final array: the upstream
   program gives no final value for the input tensor of an item.

## Reason

- The answers of the user, on 2026-12-30, for the model chain of MediaPipe Holistic. Its
  upstream program gives the body, the two hands and the face. The body comes from a model
  before the other models.
  - "Q14, yes." The question asked for two checks: one "With MediaPipe's own cropping, to
    catch conversion mistakes", and one "With SkellyTracker's cropping, to catch mistakes in
    the real pipeline", each with limits.
  - "Q15, yes." to "Should Holistic's hands and face use your existing hand limits for video?"
    The session of the exporter took these limits in a run with the output of the upstream
    program at the port of the body. That run is not the run of item 4.
  - "Q1, yes." to "So can the photo test decide pass or fail for the body, while we run the
    video and write down the differences without a pass mark?" The question said that the
    body cannot start each frame from the answer of the upstream, "because MediaPipe keeps
    the two points we'd need to itself."

  The intake of that model chain holds its limits. No rule holds one.
- Item 1: steps 3 and 4 need the tensor. An output of an earlier model is one more final
  output: the run compares more.
- Item 2: with no such rule, an exporter can leave out the output that fails, or name a port
  before a node that the run then does not test.
- Item 3: a final output with no instance gives 0 for each quantity.
- Item 4: with the output of the pipeline in these `@prev` inputs, the loop steps run in the
  part `stepwise` of the other final outputs. A model chain with one final output keeps the
  rule of before.
- Item 5: a control that cannot fail in a part proves nothing.
- Item 6: the limits of the sidecar path hold the difference of two image libraries, so they
  cannot show a small mistake of a conversion.

## Consequences

- MediaPipe-Exporter writes the manifests of its hand models again.
- skellytracker: the chain run of the gate reads `final_outputs`. Its stepwise run keeps the
  output of the pipeline at a port that the call does not name.
- The user sets the limits of the part `stepwise` of that chain again, from a run of item 4
  ([ADR-2R1V](2R1V-a-same-frame-check-beside-the-part-stepwise.md)).

## Alternatives rejected

- A second form for several final outputs: two forms of one record.
- An empty `@prev` input in the stepwise run: no part reads that loop.
- The output of the upstream program at that port in the part `stepwise`: no part then tests
  a value that only a loop step before the port reads (ADR-2R1V).
- A copy check in place of a part: it does not test the nodes and the image library of a host.
