# Phase 1: can the current spec describe the model?

Fill [`model-sidecars/templates/model-intake.md`](../templates/model-intake.md). The result is the
file `intake.md` of a `model` bundle ([Hand-over bundles](hand-over.md#payload)). The skill
`author-sidecar` gives the order of the steps.

1. List every property of the runtime contract of the model. Use three sources:
   - the ONNX graph: each input and each output;
   - the upstream preprocessing pipeline: each transform step, in order;
   - the upstream postprocessing: each decode step, in order.

   An upstream step that does nothing for this model is also a row. The row gives the evidence that
   the step does nothing.

   The runtime contract starts at the inputs of the model: the source image, and the box or
   the ROI for `affine_crop`. It ends at the decoded outputs in source-image coordinates. An upstream step
   before or after the contract is also a row, with the verdict `out of scope`.

   The `license` block is not a part of the runtime contract. Also write its rows: the license of
   the weights and of each dataset that made the weights (`common.license`;
   skellytracker ADR-7F6X).

   **Step 1b: batch-conversion check.** Do this step right after step 1, before step 2
   (skellytracker ADR-JAA4).
   - The check runs by default. Export each size and each precision at the verification batches 1,
     2, 3 and 6. Use the same commit and the same settings. Only the batch changes. b6 is
     verification-only: you never publish it.
   - A forced fallback form (`batch_forced`) or a model that cannot export a static graph
     (`no_static_reason`) can skip a part of the check. [Publishing](validation-and-publishing.md#publishing)
     gives these rules and the dynamic check (V6)
     (skellytracker ADR-JAA4;
     skellytracker ADR-ESP4).
   - Write input B with your writer code, and run the `batch` sub-command of `skellytracker/tests/repo_tools/intake_gate.py`
     ([Batch-conversion check](batch-conversion-check.md#batch-conversion-check)).
   - The result is the evidence of row G6b. It fills the section "Batch conversion check" of the
     intake. Step 3 gives the verdict of row G6b.
2. For each row, write:
   - the property;
   - the upstream evidence (see [Rules](rules.md#rules));
   - the section ID (the `id` in the front matter of the section file);
   - the sidecar value;
   - a verdict.
3. Give each row one of the verdicts of [Verdicts](#verdicts). In each row that is not `exact`,
   write what differs or what is missing.
4. Continue as follows. Do a blocking row before an `unverified` row
   ([Blocking rows](#blocking-rows)):
   - A blocking row: go to phase 2 for that row (the skill `propose-sidecar-change`). A blocking
     near-miss is a gap. Do this also when other rows are `unverified`. List those rows in the final
     verdict.
   - Row G6b is `gap` (the verdict `does not convert`): leave `batching.batch_conversion` out of the
     sidecar, and publish a fallback form (b1 or `dynamic`). Do step 5 when no row is blocking. Also go to phase 2 for a new conversion profile. The
     model can still get the verdict `describes`.
   - An `unverified` row: get the missing evidence. Then give the row its verdict.
   - An `out of scope` row: write no proposal. Tell the user about the row when you stop. The user
     decides if the spec must describe such steps.
5. If no row is blocking:
   - Your sidecar writer code writes the sidecar (see [Sidecar YAML](sidecar-files.md#sidecar-yaml) and
     [Path](sidecar-files.md#path)). Do not write the sidecar by hand.
   - If you cannot change the writer code yet, write the exact YAML in the section "The sidecar" of
     the intake. It is a draft. A draft is never a spec example.
   - If a row is `unverified`, use the value that you expect for that row. Do not change the writer
     code for that row. Mark each result that depends on the row as provisional.
   - Choose the published batch artifacts as
     [Publishing](validation-and-publishing.md#publishing) says.
   - Run the numeric vector cases of each section that the model uses through your host code.
     Record `pass`, `fail` or `no vectors` for each section in `vector-runs.yaml` of the `model`
     bundle. [Payload](hand-over.md#payload) gives the cases that are host runs
     (skellytracker ADR-ESP4).
     Do this also when a reference module of the section already exists.
     When your ONNX host is the skellytracker package, you have no host code. Then skip this
     item and write no `vector-runs.yaml`
     ([ADR-GNN5](../../decisions/entries/GNN5-no-vector-runs-file-when-the-package-is-the-host.md)).
   - Walk the validation checklist (see
     [Validation](validation-and-publishing.md#validation)).
   - Prove parity (see [Parity](parity.md#parity)).
6. Write the final verdict ([Final verdict](#final-verdict)).

## Verdicts

These verdicts apply to each row of the intake
(skellytracker ADR-ESP4):

- `exact`: the section describes the property with these values, against each upstream chain of
  the model ([Accepted near-misses](#accepted-near-misses)). A row that agrees with one chain
  and differs from the other chain is a `near-miss`.
- `near-miss`: the spec has a section and a field for the property, but no value describes the
  property exactly. A detail differs, for example the rounding, the pixel centres, the arithmetic
  precision, the order of steps or the threshold comparison. A detail that the spec does not define
  is also a near-miss when it changes the output for some input. A name or a path changes no
  tensor and no decoded output, so its row is never a `near-miss`. The verdict is a fact about the
  sidecar against an upstream chain. An acceptance of the difference does not change it: the row stays
  `near-miss`, and it never becomes `exact` ([Accepted near-misses](#accepted-near-misses)).
- `gap`: the spec has no section and no field for the property, for example an
  activation of a keypoint score. A property that the spec calls out of scope is also a gap. So is a
  property with no section and no field that the spec lists in "Considered and deliberately not
  added" ([`model-sidecars/changelog.md`](../changelog.md)). A value of a field that the spec
  has, when that list holds the value, is a `near-miss`: a field holds the property, and no value
  of the field describes the upstream.
- `unverified`: you do not have the evidence for a verdict. Name the missing evidence in the row. If
  you expect a verdict, write it there too.
- `out of scope`: the step is before or after the runtime contract of this model. Examples: a step
  that makes the box from the outputs of another model, a gate that decides if the model runs, or a
  choice that uses an earlier frame. These steps are also `out of scope`
  ([ADR-R6J9](../decisions/entries/R6J9-test-time-steps-and-unreachable-branches.md)):
  - a test-time augmentation that runs the runtime contract more than once and combines the
    results, for example the flip test of mmpose;
  - a value that the upstream decode computes in addition to the final outputs of the role, when the
    sidecar does not declare it and it changes no final output, for example the keypoint visibility
    of mmpose.

  The row cites the evidence and tells which of the two steps it is.

To choose between `near-miss` and `gap`, find the section and the field that hold the property. If
no section and no field hold it, the verdict is `gap`. If a field holds it but none of its values
describes the upstream, the verdict is `near-miss`.

[Rules](rules.md#rules) gives the verdict of a row with a value that the exporter chooses.

A model must have a known license of its weights (`V-common.license-5`). If research finds no
license of the weights, write `unknown` in row LC2 and the verdict `gap`. Such a model gets no
sidecar (skellytracker ADR-V8FK).
[Near-misses seen so far](mapping-hints.md#near-misses-seen-so-far) lists the known near-misses.

## Accepted near-misses

A model can have two upstream chains
([ADR-1DGM](../decisions/entries/1DGM-an-accepted-near-miss-does-not-block-a-sidecar.md)):

- The origin of the weights: the upstream code that the weights come from.
- The parity reference: the library that `upstream` of the parity manifest names
  ([Manifest](parity.md#manifest)).

When a model has one upstream, the two chains are the same chain, and each rule below applies to
it. Each `near-miss` row names the chain that its difference is against. A row that differs from
the two chains says so, and it gives the two differences. Each of the two differences needs its
own acceptance: the words of the acceptance name each one, and each one follows the rules of its
chain.

An accepted near-miss is a `near-miss` row whose difference is accepted by the person that
"Who accepts" below names. A `gap` row cannot be an accepted near-miss. The row cites these three
things:

- The acceptance of this difference: the entry and its item, or the review comment, which hold the
  words of that person. These words, or the question that they answer, name five things:
  the model, the property, the value of the upstream, the value of the sidecar and the measured
  effect. The models of one hand-over that share the property can be named together. One
  question can list more than one difference. A decision that accepts a class of
  differences, for example each step with an effect below the parity tolerance, does not make a
  row accepted. An acceptance for one model is not cited for another model.
- The measured effect of the difference on the final outputs, with the evidence. The row gives
  the number of inputs of the measured set that reach the difference, and the effect on these
  inputs. When no image of the set reaches the difference, for example a score that is equal to
  a threshold, or a resize filter that only a small image uses, the row gives the effect on a
  constructed input that reaches it. The row says that the input is constructed.
- Primary evidence of the upstream value, from the source of the chain that the row names
  ([Rules](rules.md#rules)). A secondary source alone does not make the row accepted.

**Who accepts**
([ADR-Z8BV](../decisions/entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md)):

- An official model is in a Hugging Face repository that the FreeMoCap team owns, also the
  experimental one. The author explains and measures the difference. The FreeMoCap team accepts or
  rejects it in the review, also when a member of the team is the author.
- For a model that another publisher publishes, that publisher decides. Their intake or model card
  shows the difference and its size.
- A private import needs no acceptance.

An agent never accepts a difference. These differences cannot be accepted for an official model: a
`gap`; a difference with no known cause; a different number of detections with no explanation; and a
[clear difference](parity.md#the-comparison-with-the-original).

Two kinds of accepted difference need more in the intake:

- The score of the row is another score of the upstream. The upstream code must use that score to
  keep or to order its detections. Cite the file and the line of that use, and give the mean and the
  largest difference from the score that the upstream reports
  ([ADR-110M](../decisions/entries/110M-item-3-compares-the-same-score-of-the-upstream.md)).
- The accepted step adds or removes a detection. Name each of these rows: the image, the class, the
  box, the score and the step that causes it
  ([ADR-DAB4](../decisions/entries/DAB4-an-accepted-step-can-change-the-number-of-rows.md)).

An accepted near-miss is not a blocking row, and it gets no proposal to phase 2. The sidecar has
the accepted value. For a difference against the parity reference, the gate applies the difference
to the reference, and its limits stay as they are
([The comparison with the original](parity.md#the-comparison-with-the-original), item 4; ADR-Z8BV).
When the gate then gives a `fail`, the accepted difference does not explain the full deviation: the
row is a blocking row.

The parity gate compares the package with the parity reference. Thus the gate does not see a
difference against a chain that is not the parity reference, and item 4 of
[The comparison with the original](parity.md#the-comparison-with-the-original) does not apply to
it. The only evidence of such a difference is the measurement that the row cites.

## Blocking rows

A blocking row is a `near-miss` or `gap` row other than row G6b and other than an
[accepted near-miss](#accepted-near-misses). Row G6b with the verdict `gap`
(`does not convert`) only leaves `batching.batch_conversion` out of the sidecar. It also sends a
new-profile proposal to phase 2. A blocking row comes before an `unverified` row: go to phase 2 for
it, also when other rows are `unverified`. Row LC2 with an unknown license of the weights is the
exception: write no proposal. Stop and tell the user. The steps of this file use this term
(skellytracker ADR-ESP4).

## Final verdict

Write one final verdict for the model
(skellytracker ADR-ESP4):

- `describes`: every row is `exact`, `out of scope` or an
  [accepted near-miss](#accepted-near-misses), and parity passes. Row G6b can also be `gap`
  (step 4).
- `does not describe`: a row is blocking, also when other rows are `unverified`.
- `pending`: no row is blocking, but a row is `unverified` or parity is `to run`.

If parity fails, you missed or misjudged a property. Go back to step 1 and find it. Until you find
it, the verdict is `pending`. When an accepted difference does not explain the full deviation, that
row is a blocking row ([Accepted near-misses](#accepted-near-misses)), and the verdict is
`does not describe`. Do not make the tolerance larger to pass.

The Final verdict table of the intake lists each accepted near-miss. It also gives the notes and
questions to the maintainer.
