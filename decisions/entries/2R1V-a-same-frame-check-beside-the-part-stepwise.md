# 2R1V — Workflow change: a same-frame check beside the part `stepwise`

**Status:** absorbed into [`parity.md#a-chain-reference`](../../model-sidecars/model-addition-workflow/parity.md#a-chain-reference), [`parity.md#manifest`](../../model-sidecars/model-addition-workflow/parity.md#manifest), [`parity.md#the-gate-on-the-reference-files`](../../model-sidecars/model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`parity_check.py`](../../tools/parity_check.py), 2026-12-30 (absorb at landing; PR: pending). It was accepted on 2026-12-30 (user: the answer of [Reason](#reason), given for one model chain in the session of its exporter; a session wrote the items as rules for each model chain, and they are to confirm; PR: pending). The user confirmed two more points on 2026-12-30 (user: "Q148 yes"): the check confirms no value (item 4), and the reviewer reads the code of the exporter and does not do the check again (item 6). To confirm: the ports of item 1; the key of item 5. It was proposed on 2026-12-30 (skellyspecs session; a review of the draft of ADR-DP0T).

## Decision

The headings of the status state each rule. The entry adds one check to the chain run of
[ADR-DP0T](DP0T-a-chain-run-with-more-than-one-final-output.md), for a chain run that has a
final output with no part `stepwise`.

1. A same-frame check is one more stepwise run, beside the part `stepwise`. In it, each step
   of frame `t` that reads the port of the final output with no part `stepwise`, or a port on
   the path from its model to that port, gets the output of the upstream program for frame
   `t`, in the form of the port that it reads. An `@prev` input of a step that runs, whose
   value comes from that port, gets that output for frame `t - 1`. A step does not run only
   when its result reaches no compared value. When a step that runs reads a point that the
   upstream program does not give, the final outputs on its path have no same-frame check,
   and the intake says so.
2. The check compares each other final output whose path reads one of these ports, with the
   pairing rule and the quantities of its part `stepwise`. A chain run has one same-frame
   check at most. With two or more final outputs with no part `stepwise`, it has none: that
   case needs a spec change.
3. The check replaces no part. The part `stepwise` of each other final output runs with the
   output of the pipeline at that port, and it keeps its limits and its result. The two are
   pass or fail: the chain run is `pass` only when the two pass.
4. The rules of a copy check apply: the user sets the limits before the run, the exporter must
   not leave out a check that has limits, and the check confirms no value. For each final output with no part `stepwise`, the intake
   cites the decision of the user on a same-frame check, or says that the user set no limits.
5. `chain_check` records the check in the optional key `same_frame_check`: the port, the code,
   and the limits, the measured quantities and the counts of each final output that the check
   compares. `parity_format` stays 2, for the reason of ADR-DP0T item 8.
6. Code of the parity script of the exporter gives the steps their value: in a run on frames
   in order, no host can give a port a value of the same frame from files
   ([Taps](../../tracker-pipelines/taps.md#behaviour) item 5). Thus the reviewer reads the
   code and does not do the check again, as for a copy check.

## Reason

- The answer of the user, on 2026-12-30, for the model chain of MediaPipe Holistic: "Yes to
  both tests, those limits, and our own face depth", to "Do you agree to both tests, with these
  limits and our own face depth?" The first test is the part `stepwise` of ADR-DP0T, with the
  output of the pipeline at the port of the body, and with new limits. The second test is the
  same-frame check, with its own limits. The intake of that model chain holds the limits. No
  rule holds one. "Our own face depth" is one of these limits and no rule here: the depth of
  the face keeps the scale of `x`, with no option to copy the scale of the upstream program.
- The session of the exporter reports this measurement, on 3 cameras with 1,108 frames each.
  The parity script of the exporter made it, with the pipeline draft of skellytracker at
  commit db6483c, on the CPU EP, with fp32 files. This repository does not track that script.
  With the output of the pipeline at the port of the body, the distance of a hand has the
  median 0.07 px and the 95 % point 6.4 px. With the output of the upstream program at that
  port, it has 0.07 px and 0.68 px. The difference of the body has no limit in a run on frames
  in order, and the part `stepwise` puts it into the quantities of the hands and the face.
- Thus one group of limits cannot do the two jobs. A limit that permits 6.4 px does not show
  a small mistake of a hand model. A limit near 0.68 px fails the part `stepwise` for a cause
  that is not a mistake of a hand model.
- Item 3: the part `stepwise` stays, because only that part tests a value that a loop step
  before the port reads. A first draft made the same-frame run the part itself. A review found
  a case: a wrong expansion ratio of the box that a node makes from the body points of the
  frame before. The part `image` does not run that node, and the same-frame run does not read
  its result. That value then passes with no check, which is the state that
  [ADR-5WFS](../../model-sidecars/decisions/entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)
  item 6 removed.
- Item 1, the ports before the port of the final output: a step of another final output can
  read the value before a step that the upstream program does, for example a smoothing.

## Consequences

- The Consequence of ADR-DP0T "The user sets the limits of the part `stepwise` of that chain
  again" is done: the answer of Reason sets them.
- skellytracker: when a replay tap can read a tap of a video run, a host can do the check.
  The match of `tap.json` with the run
  ([Taps](../../tracker-pipelines/taps.md#behaviour) item 4) then needs a rule for a tap that
  no run of the host recorded.

## Alternatives rejected

- The same-frame run as the part `stepwise` itself: the case of Reason.
- A third kind of value with no control, for the values that only a loop step before the port
  reads: the same case.
- A port with two values on one frame in the host, one for the steps of the same frame and
  one for the `@prev` inputs: the second value reaches no compared value of the run.
- A new source node type in place of the replay tap: a change of the closed node set.
- A change of the replay tap now: no host can replay a tap on a video.
