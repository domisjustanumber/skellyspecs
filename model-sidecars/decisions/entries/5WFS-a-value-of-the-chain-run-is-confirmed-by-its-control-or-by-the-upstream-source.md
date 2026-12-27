# 5WFS — Workflow change: a value of the chain run is confirmed by its control or by the upstream source

**Status:** accepted, 2026-12-26 (user: items 1 to 5; a session wrote the reading of item 1, which is to confirm; PR: pending). On 2026-12-26 the user accepted items 6 to 9, which a session wrote (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists items 6 to 9 of this entry; PR: pending). The fix of the question widens the first kind of value of item 9: a wrong value that loads has no control when the host refuses the run of each part that reads it. It stays accepted: no absorb document of this repository holds the limits of the hand models of items 2 to 4, and the four values of item 5. [A chain reference](../../model-addition-workflow/parity.md#a-chain-reference), which has the fix, [Manifest](../../model-addition-workflow/parity.md#manifest), [Array files](../../model-addition-workflow/parity.md#array-files) and [The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files) state the other rules. [open-work.md](../open-work.md) lists the points that are to confirm.

## Decision

This entry supersedes
[ADR-BJ1D](BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md) in full. Two
sentences of its item 9 change: "Else the result is `fail`." and "The reviewer does each part
again with the package, and one control or more." Items 6 and 7 replace them. Each other rule
of ADR-BJ1D stays. Items 1 to 4 repeat its items 1 to 4. The headings of the status state its
items 5 to 8 and 10, the first sentence of its item 9, and the rules that it kept from
ADR-V2EK. ADR-BJ1D has the reasons and the measurements of these rules.

1. The user answered "71 agree." to "Q71: remove the spec features that only the 2020 hand
   models needed." A session reads this answer as the end of the parity reference on the input
   tensor, with its manifest keys and the gate result `no result`. The user did not name them.
2. The user answered "70 agree." to "Q70: count it as a match if, on your sample recording, the
   typical difference is within 0.1 px, 95% of hands are within 1 px, and missed, extra and
   swapped hands are each 0.5% or less." Conditions of the question: the full recording, the
   pinned OpenCV, each frame starts from Google's previous result, a plain pass or fail, and
   deliberate mistakes that the test must catch.
3. The user answered "76, yes." to "Should depth use the same limits you agreed for position:
   a typical difference within 0.1 px, and 95% of hands within 1 px?"
4. The user answered "in which case, yes." to "Should the hand models have to pass both tests,
   using these limits for the photo test: typical difference within 0.5 px, 95% of hands
   within 3 px, and missing, extra and swapped hands each 1% or less?" The photo test is the
   same recording with each frame as a separate image. For its depth, the user answered "Q5,
   yeah." to "Should depth use the same limits as position here, 0.5 px typical and 95% within
   3 px?"

   Items 2 to 4 are the limits of the hand models only: items 2 and 3 for the part
   `stepwise`, item 4 for the part `image`. No rule of the workflow holds one of them.
5. The chain run has only `pass` and `fail`. Four values of the hand models are confirmed
   from the upstream source: `clamp_boxes`, `square_long`, `class_agnostic` and
   `maintain_aspect_ratio`. The user said "We either need this to pass or not", and answered
   "Yes" to "Are you happy for us to confirm those four settings from Google's code?"
6. One of two checks confirms each value of the chain run. A value that no check confirms
   gives `fail`.
   - The control check: the negative control of the value fails in one part or more.
   - The source check: the value is equal to the value of the upstream source at the pinned
     version, with its file and line. A different value gives `fail`. This check is only for
     a value whose control ran in each part that uses it and failed in no part. It is never
     for a value that the exporter made or chose, or for a constant that the export put into
     a graph. The default of an option counts. "The upstream has no such step" counts when
     the intake names each step that was read.
7. The reviewer does each part again, one control or more, and the control of each value with
   the source check, and reads its source line. Each value of the intake must be in one of
   the groups: a control, a source check, or a value of item 9.
8. `chain_check` has the required key `source_checks`, which can be `[]`. The intake gives the
   number of inputs that such a control changes, with the median and the 95 % point of the
   run and of the control on them. These numbers are not a gate. `parity_format` stays 2.
9. Two kinds of value have no control: a value with no other form that loads, and a value
   that no step before the compared port reads. The intake names the other check of each one.

## Reason

- **The order.** The rule of items 6 to 9 came after a run. The chain run of the hand models
  had 52 negative controls: 50 failed, and two failed in no part. By item 9 of ADR-BJ1D, the
  result was `fail`. The rule was not fixed before the run to which it applies first.
- A control inside each limit shows that the two forms are equally near to the upstream on
  these inputs. It does not show that the value is correct on other inputs: the source line
  shows that. Thus the value is confirmed, and the gate needs no third state.
- The conditions of item 6 prevent that a weak run moves each control that does not fail to
  the source check: the exporter cannot be the source of the value.

## Evidence

Secondary: MediaPipe-Exporter-v2, branch `v2`, which is local: ADR-5XP6 at the commit
`eb43809eda6ac6e4a29e21e187c2e911ff739966`, and ADR-Y6GT and the two sidecar files at the commit
`a3bf880006c863f4807ef38ad9350d806f2adfb5`. This session did not run its scripts and did not
read the upstream lines that they cite.

- The first run (ADR-5XP6): 50 of 52 controls fail. The two others are `clamp_boxes: true` and
  `square_long: false`. With `clamp_boxes: true`, 42 of 3,324 frames change: on them, the
  95 % point is 18.1 px, against 3.1 px with `false`.
- After that run, the exporter set `maintain_aspect_ratio: false` and `class_agnostic: true`,
  the option values of the upstream. The next run (ADR-Y6GT) has four controls that fail in
  no part: the two of the first run and the opposite values of these two.

## Alternatives rejected

- A list `unproven` of `chain_check`, with an acceptance by the user for each value by name:
  the draft of this entry. The user asked "Why is not proven an option coming back?": it is
  a third state between `pass` and `fail`, which the user removed before.
- A second input set, fixed before a new run: it needs a third part and new limits, and it
  proves nothing for a value that changes no output.
