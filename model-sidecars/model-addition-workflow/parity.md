# Parity

Parity compares the sidecar path with the upstream library on real images. Phase 1 (step 5) and
phase 2 (part 5) use these rules.

The sidecar path is your host implementation of each section (in an exporter, the host
implementation of the exporter). It does the
preprocessing and the decode exactly as the sidecar declares. Write it from the spec text. In phase 2,
the reference implementation of the proposal replaces the missing spec feature.

- If a section has test vectors, your host implementation must first pass each numeric case of each
  mode that the model uses. [Payload](hand-over.md#payload) gives the `not used` cases.
- If a reference implementation of the section exists, use it or match it.
- If no reference implementation of the section exists, your plan must include the
  reference-implementation step (see
  [Reference implementations](reference-implementations.md#reference-implementations)).

Do these steps:

1. Set the gate of each compared quantity before the run. Record each gate and its source
   (skellytracker ADR-JAA4).
   - Use your own gate or a numeric floor of the upstream. Your own gate is an accuracy gate, for
     example AP, OKS, or a count of outliers above a fraction of the ROI size. A numeric floor is,
     for example, the float32 noise of the upstream computation. Another example is the change that
     the export error of step 3 causes in the quantity.
   - You can also set a gate from a measurement of the sidecar path before the run. This is a
     measured gate. Record the values of the measurement and the factor. Commit the script of the
     measurement, as step 6 says.
   - A measured gate is a pass gate only when both of these are true:
     - you cannot calculate a floor for the quantity, for example because the upstream gives only
       the output of the full chain. Write the reason;
     - a negative control in the same run fails the gate. A negative control is the run with a wrong
       value of the changed quantity, for example the old value of a changed field.
   - Otherwise a measured gate is a control. A control does not prove parity.
   - Each quantity that the intake or the proposal changes must have a pass gate. If you cannot set
     a pass gate yet, write `to run` for that gate. Give the reason.
   - If you replace a gate after a measurement, record the old gate, the measurement and the reason.
   - A gate that you set after the run is not a gate of that run.
   - If the scope changes after the run, the result of that run stays. A new result needs a new run.
     Set its gates before that run.
2. Use the standard parity image set. [`parity-images.yaml`](parity-images.yaml) lists its images
   and the cases of each image ([ADR-Z6JT](../../decisions/entries/Z6JT-standard-parity-image-set.md)).
   - Run each image of the set. Use no other dataset image.
   - For a top-down `keypoint_detector` model, a person of an image is each annotation of the file
     `annotations` of the list with the category `person`, `iscrowd` 0 and a box with a width and
     a height above 1, in the order of the annotation ID.
   - Each branch of each section that the sidecar uses must run on at least one image. Calculate
     the branches from the formulas of the spec. For a resize, the branches are source sizes where
     the scaled size has a fractional part below 0.5, above 0.5 and equal to 0.5, a size with an
     odd pad gap, a portrait image, a landscape image, a downscale and an upscale. For a detector,
     they include an image with no detection and an image with several detections.
   - When no image of the set reaches a branch, make an image from images of the set, with an
     operation of [Manifest](#manifest). Record the reason for each made image.
   - When also no made image reaches the branch, stop. Tell the user the branch. A new image of
     the set needs a decision entry of `skellyspecs`.
   A branch that no real image can reach, for example a score `<= 0`, a tie or a NaN of a decode,
   needs no image. Name the branch and its coverage: the vector cases of the section that your host
   passes, or a committed check that runs crafted inputs through the upstream code and compares your
   host bit for bit
   ([ADR-R6J9](../decisions/entries/R6J9-test-time-steps-and-unreachable-branches.md)).
3. Measure the export error. Give the tensor of the upstream preprocessing to the ONNX file. Compare
   its outputs with the outputs of the upstream model on the same tensor. The export error must
   pass [the comparison with the original](#the-comparison-with-the-original), when it applies to
   the model.
4. Compare the preprocessed input. Compare the tensor of the sidecar path with the tensor of the
   upstream preprocessing. Give the maximum absolute difference for each image. Expect 0. If it is
   not 0, find the cause and write it. If the cause is a property of the model or of the upstream
   code, the row of that property is not `exact`. If the cause is outside both (for example two
   different OpenCV versions), remove it, or give its maximum and its cause.
5. Compare each final output of each role of the sidecar. The section of the role defines its final
   outputs (skellytracker ADR-JAA4).
   - the row count of each image;
   - for the `object_detector` role: the boxes, the scores and the classes, with box AP or per-row
     box differences;
   - for the `keypoint_detector` role: the keypoints and the keypoint scores, with OKS or per-point
     differences. A point of a crop-only group is a keypoint of this comparison, with per-point
     differences only: OKS is for landmarks of the subject
     ([Crop-only groups](../post/keypoint/landmark-schema.md#crop-only-groups));
   - for another role: each final output that the section of the role defines.

   Compare an output with coordinates in source-image coordinates, after the unprojection. Compare
   an output without coordinates as the model gives it, for example the score and the label of each
   class. The upstream can give no value for a final output, for example the points of a crop-only
   group when the upstream gives only the box that it makes from them. Then compare the first later
   output that the upstream gives. Write which output you compared.

   A model with both roles needs both comparisons. A keypoint metric does not check the boxes.
   Compare each result with the change that the export error of step 3 causes in the same
   quantity. Use the unit of that quantity, for example pixels for a keypoint. The error above that
   change comes from the sidecar path.
6. Commit the parity script in your repo, so that a commit can be cited. A script that is
   only in the local `plans/` folder or only in a bundle is not evidence. Use the folder of your repo for evidence
   scripts.
7. If you cannot run the check, or if you cannot commit the script, write `to run` as the result.
   Give the reason. Describe the script and its gates. You can write the numbers of a run without a
   commit, but they are not evidence.
8. Unless the fields give `batch_forced` or `no_static_reason`, the
   [batch-conversion check](batch-conversion-check.md#batch-conversion-check) of phase 1 (step 1b) is the
   parity check of the generated batch artifacts
   (skellytracker ADR-JAA4). Its tolerance is in the authoring guidance of
   [`common.batch_conversion`](../common/batch-conversion.md#authoring-guidance). Do not make the
   tolerance larger.

If the upstream has no Python API (for example, it runs only in C++), take the reference output from
the upstream runtime itself, for example from a build of the upstream that writes its tensors. Do not
use your own copy of the upstream algorithm as the reference. If you cannot run the upstream, the
result is `to run`.

## The comparison with the original

This comparison makes sure that an exported model file is not clearly different from the upstream
model, and it makes each deviation visible
([ADR-NHS9](../decisions/entries/NHS9-an-upper-limit-for-the-export-error.md)).
It judges the export error of step 3 of [Parity](#parity). It gives the package no margin: the
package must agree with `final_limit`, as [the gate](#the-gate-on-the-reference-files) says. It
does not apply to a model with SimCC outputs or to a model of a chain reference. They keep their
own limits.

1. **fp32.** Each value of `final_limit` must be 0.05 px or smaller for a position, and 0.001 or
   smaller for a score. A depth has no limit here.
2. **fp16.** The fp32 file of the same size must pass this comparison, also when you do not publish
   it. A kind of value is the box, the keypoint or one kind of score. For each kind, the 95 % point
   must be 1.0 px or smaller for a position, and 0.01 or smaller for a score.
   - Make the pairs as
     [the comparison of fp16 with fp32](validation-and-publishing.md#opset-and-gpu-placement) does,
     and put the values of the items of all dataset images together. Leave out each made image: you
     choose these images, and easy ones lower the 95 % point. Item 1 uses all images.
   - Measure a position as `final_limit` does: on the final values, after the unprojection and the
     clamp, with the difference in model-input pixels. A pair gives one box value: the largest
     difference of its four coordinates. A keypoint gives the larger difference of `x` and `y`. A
     detection of one side only is one value above each limit for its box and one for its score, and
     its keypoints are not compared. A keypoint of one side only is one value above each limit for
     its position and one for its score.
   - The 95 % point is the smallest number that at least 95 % of the values do not exceed: with
     140 values, the 133rd.
   - When the 95 % point of a kind is above its limit, measure the drift of that kind: run the
     upstream model in float16 and in float32 on the tensors of step 3, with the upstream decode
     and a committed script. Use the CPU with one thread, or a GPU when the CPU cannot run it. Use
     the float16 mode of the upstream library. If it has none, change each float weight and each
     float input. The 95 % point of the file must then be at most two times the 95 % point of the
     drift. You can measure the drift after the file, because the file cannot change it.
   - The drift replaces the limit only for a kind that is above its limit. Each other kind keeps
     its limit, also when its drift is larger.
   - A drift that you cannot measure, that is not finite or that is a clear difference (item 3) is
     no drift: the limit of the kind stays, and the file fails.
3. **Clear difference.** Compare the results of each fp32 file and each fp16 file with the
   `__final_` values: the unchanged values of the upstream model in float32. The results of the file
   include each accepted step of item 4. They must be in the limits of scores, detections and
   keypoints of the comparison of fp16 with fp32, over the dataset images and also over all images,
   with the positions of item 2. For an official model, no drift and no acceptance changes this.
   There is one exception, for the score of a row
   ([ADR-110M](../decisions/entries/110M-item-3-compares-the-same-score-of-the-upstream.md)):
   - When an acceptance names another score of the upstream as the score of the row, compare the
     score of the row with that same score of the upstream, for the same row of `__final_`.
   - This is permitted only for a score that the upstream code itself uses to keep or to order its
     detections. The intake cites the file and the line of that use. No other number of the
     upstream model is permitted.
   - Each box, each keypoint, each other score and each detection of one side only stay compared
     with the `__final_` values.
4. **Accepted difference.** When an
   [accepted near-miss](phase-1-intake.md#accepted-near-misses) makes the gate give a `fail`,
   calculate the final values again with the upstream code, and with the value of the sidecar for
   each step that an acceptance names
   ([ADR-Z8BV](../decisions/entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md)).
   With two or more such steps, use all of these values in one calculation. Each other step stays
   the upstream step. Decode the ONNX outputs of step 3 in the same way. Use no code of the package,
   except to make the input tensor of the sidecar path.
   - A step after the network: start from the raw outputs of the upstream model.
   - A step before the network: run the upstream model on the input tensor of the sidecar path, and
     do step 3 again on that tensor. Compare it with the input tensor of the upstream, the two after
     the normalization. Multiply each difference by the divisor of the upstream normalization on the
     0-255 scale, for example `255 * std`. Each result must be 0.05 or smaller.
   - No difference between `__accepted_` and `__final_` can be above the measured effect that the
     acceptance names. With two or more steps, this is the effect of all steps together.
   - For another score of the upstream (item 3), the effect is the mean and the largest difference
     between that score and the score that the upstream reports, over all images. It permits no
     difference of another value (ADR-110M).
   - An accepted step can add or remove a detection
     ([ADR-DAB4](../decisions/entries/DAB4-an-accepted-step-can-change-the-number-of-rows.md)).
     Pair the rows of `__accepted_` and `__final_` as
     [the comparison of fp16 with fp32](validation-and-publishing.md#opset-and-gpu-placement) does.
     The effect gives the number of rows of one side only. The intake names each of these rows: the
     image, the class, the box, the score and the accepted step that causes it. A row that the
     intake does not name is above the effect, and the file fails. Item 3 also counts each row.
   - Store the result as the `__accepted_` arrays ([Array files](#array-files)). Items 1 and 2,
     `final_limit` and the gate use it. Item 3 uses the `__final_` values, with its one exception.

Do not hand over a file of an official model that fails. For a model of another publisher, that
publisher decides, and the model card says that the file fails and by how much
([Accepted near-misses](phase-1-intake.md#accepted-near-misses) says which model is official). Do
not make a limit larger.

## A chain reference

A model chain is two or more models of one pipeline: the input of each model but the first
comes from an output of another model of the chain. Two models can get their input from one
model. A model chain is not an upstream chain of a model, which is a
term of [phase 1](phase-1-intake.md#accepted-near-misses). An upstream program is the upstream
library as its public interface runs it. Use a chain reference only when these two conditions are
true
([ADR-BJ1D](../decisions/entries/BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md);
[ADR-DP0T](../../decisions/entries/DP0T-a-chain-run-with-more-than-one-final-output.md)):

- The upstream program runs the model chain on a source image, and it gives no input tensor of
  a model of the chain. Thus no model of the chain can have the upstream tensor of step 3 or
  the comparison of step 4. The upstream program gives one final output or more.
- The user accepted this reference for the models. The intake row cites that decision.

A **final output** is a value that the two sides give for one input: an output of the upstream
program, and the port of the pipeline file that holds that output. The model of a final output
is the model of the chain whose decode gives the instances and the keypoints of the port. A
final output can come from a model that is not the last model of the chain. These rules apply
(ADR-DP0T):

- A final output has one port. It is the last port on the path from the model to a delivered
  output of the pipeline for which these three conditions are true:
  - Each instance and each keypoint of that output of the upstream program is in the port.
    The port can have other points, for example the points of a crop-only group.
  - No node between the model and the port joins these instances with the instances of
    another output of the upstream program.
  - Each node between the model and the port does a step that the upstream program does
    before it gives that output. Example: the upstream program gives the output after a
    smoothing. Then the port is after the node of that smoothing.
- When this rule gives one port for two or more outputs of the upstream program, these outputs
  are one final output. `upstream_output` names each one, and the class of an instance says
  which output holds it.
- Two cases have no rule: a final output for which this rule gives two ports or more, and a
  port whose instances come from two or more models of the chain. The model chain then needs
  a spec change ([Submit a spec change](submit-your-work.md#submit-a-spec-change)).
- A node can be after the port of a final output, on the path to a delivered output, and on
  the path to the port of no final output. Each value of such a node is a value of the second
  kind of the item "Values with no control": the intake names the test that compares it.
  That test compares the delivered output with the values of the ports of the final outputs,
  on an input of the chain run.
- Each output of the upstream program that a port of the pipeline file holds is a final output
  of the chain run. The intake lists each output of the upstream program in each mode of the
  run. For each one, it names the port, or it gives the reason that no port holds it. The
  exporter must not leave one out.
- Each model of the model chain is on the path from the source image to the port of one final
  output or more.
- Each final output has its own pairing rule, its own quantities and its own limits. A model
  chain with one final output is the simple case of each rule below, and it has no other rule.

The models of the model chain share one parity run: the chain run. For these models, the rules
below replace three rules above: the tensor of step 3, the comparison of step 4 and the outputs
of step 5.

- **The two sides.** The upstream side is the upstream program on the source image. The sidecar
  path is the pipeline: each model of the model chain with its sidecar, and each node of the
  pipeline file between them. The intake names the pipeline file and its SHA-256.
- **A copy is not a reference.** Code of the exporter is not a reference: the upstream side of
  each comparison is the upstream program. A copy of an algorithm of the upstream by the
  exporter is permitted only for a measurement and for a copy check (the item "The copy
  check"). A measurement is not a part of the result.
- **Step 3.** Each model keeps its own export error check. The ONNX file and the upstream model
  get the same tensor: an input tensor of the sidecar path.
- **Step 4.** The upstream program gives no input tensor, so the run compares no tensor. The
  negative controls below replace the comparison.
- **Parts.** The chain run has one part or two parts. A part is one run of the two sides on its
  inputs. In a part, each final output has its own quantities and its own limits, and the part
  has one result.
  - The part `image`: each input is a single image. The pipeline runs in the running mode
    `image`, and the upstream program runs in its mode for single images. Each instance of
    this part comes from the first model of the model chain. Each chain run has this part,
    for each final output.
  - The part `stepwise`: only for a pipeline with an `@prev` input. The two sides run on the
    frames of a recording, in order, and the run of the pipeline is a stepwise run
    ([Compare a pipeline with an upstream program](../../tracker-pipelines/contributions.md#compare-a-pipeline-with-an-upstream-program)).

  A pipeline with an `@prev` input has the two parts, on the frames of one recording, for each
  final output: in the part `image`, each frame is a single image. The one exception is the
  item "A final output with no part `stepwise`". The part `stepwise` alone does not test the
  path from the first model. In that part, an instance of frame `t` comes from the first model
  only when the upstream side has no such instance on frame `t - 1`. On the recording of the
  measured model chain, these are 227 of 4,876 instances: fewer than the 5 % that a 95 % point
  does not see. `chain_check.inputs` names each file of the recording with its SHA-256. The
  standard parity image set has no frames in order, so step 2 does not apply to these inputs.
- **A final output with no part `stepwise`.** In a pipeline with an `@prev` input, the
  output of the upstream program can fill the port of a final output only in part: an
  `@prev` input needs a value of that port that the upstream program does not give. Example:
  the port also holds the points of a crop-only group, and the upstream program gives only
  the other points. A node makes the box of the next frame from the points of that group.
  Then the pipeline has no stepwise run: the chain run is not done, and parity is `to run`
  ([Compare a pipeline with an upstream program](../../tracker-pipelines/contributions.md#compare-a-pipeline-with-an-upstream-program),
  item 5). There is one exception (ADR-DP0T). The loop steps of a final output are these
  steps on the path to its port: each node that makes the value of an `@prev` input, each
  temporal node, and each step that chooses between the first model and the frame before.
  That final output has no part `stepwise`, and the chain run is done, when these three
  conditions are true:
  - The user accepted the chain run with no part `stepwise` for that final output. The intake
    cites that decision.
  - One final output or more of the chain run has the part `stepwise`. Thus a model chain with
    one final output cannot use the exception.
  - Each loop step of that final output is also on the path to the port of a final output
    that has the part `stepwise`. In a run on frames in order, a path can go through an
    `@prev` input that gets the output of the pipeline.

  With the exception, these rules apply:
  - The part `image` is the only part of that final output. It compares that final output on
    each frame of the recording.
  - `no_stepwise` of that final output in `chain_check` gives the reason: the value that the
    upstream program does not give, and each `@prev` input whose value comes from that port.
    The value of an `@prev` input comes from that port when the input names that port, a
    port whose value the nodes make from that port, or a port on the path from the source
    image to that port whose value the nodes cannot make from a final output that has the
    part `stepwise`.
  - In the stepwise run, each of these `@prev` inputs gets the output of the pipeline for
    frame `t - 1`
    ([Compare a pipeline with an upstream program](../../tracker-pipelines/contributions.md#compare-a-pipeline-with-an-upstream-program),
    item 5). Each step of frame `t` that reads the port gets the output of the pipeline for
    frame `t`, as in each run.
  - Each other final output keeps the part `stepwise` with its limits, also when a step on its
    path reads the port of that final output.
  - Through that final output, no limit tests a value that one of its loop steps reads. The
    intake lists each of these values. The negative control of each one runs in the part
    `stepwise`, through the quantities of the other final outputs.
  - The exporter does a free run of the pipeline on the frames of the recording, and records
    the quantities of that final output in `pipeline.md`. They are a measurement: no limit
    applies to them, and they are not a part of the result. The free run of each other final
    output stays optional: its part `stepwise` has limits, and its quantities in that part
    hold the difference of the steps that it reads.
- **Step 5.** Each part compares each final output of the model chain on each input: the
  instances, and for each pair of instances the keypoints in source pixels. When the sidecar of
  the model of a final output has `keypoint.geometry: 3d`, the part also compares `z` of that
  final output. When an instance of a final output has one of two or more classes, for example
  from a `binary_class` output, the part also compares the class of that final output.
- **Pairing rule.** A pairing rule says which instance of the sidecar path pairs with which
  instance of the upstream side on one input, for one final output. An instance is in one pair
  at most. The rule names the quantity that it compares, the limit of that quantity for a
  pair, and the order in which it makes the pairs. Each final output has its pairing rule.
  Fix each rule before the run, and record it in `chain_check` of the manifest. Do not change
  it after the run: the counts of the run change with the rule.
- **Quantities.** The distance of a pair is the largest distance between a keypoint of the one
  side and the same keypoint of the other side, in source pixels. The depth distance of a pair
  is the largest absolute difference of `z` of a keypoint. Each part gives these quantities
  for each final output, over all its inputs:
  - `median` and `p95`: the median and the 95 % point of the distance, over the pairs;
  - `depth_median` and `depth_p95`: the same two values of the depth distance, when the part
    compares `z` of that final output;
  - `missing`: the number of instances of the upstream side with no pair, divided by the
    number of instances of the upstream side;
  - `extra`: the number of instances of the sidecar path with no pair, divided by the same
    number;
  - `other_class`: the number of pairs whose two sides have different classes, divided by the
    same number, when the part compares the class of that final output.

  A part compares a final output only when, in that part, the upstream side has one instance
  or more of that final output, and the part has one pair or more of it. If not, the chain
  run is not done, and parity is `to run` (ADR-DP0T). `counts` of the part in `chain_check`
  records the number of instances of each side and the number of pairs. Thus `missing` is
  `(upstream - pairs) / upstream`, and `extra` is `(sidecar - pairs) / upstream`.
- **Limits.** The user sets one limit for each quantity of each final output in each part
  before the run. The parts can have different limits, and the final outputs can have
  different limits. A limit of this kind is not a `final_limit`: a `final_limit`
  is an export error with no margin, and a limit of a model chain is the difference that the
  user permits between two programs. The intake cites the decision of the user with its
  numbers, and `chain_check.final_outputs` of the manifest holds them. Each quantity of a
  final output in a part needs its limit: also `depth_median` and `depth_p95` when the part
  compares `z`, and `other_class` when it compares the class. While the user has not set a
  limit of a final output in a part, the chain run is not done, and parity is `to run` in the
  intake.
- **Negative controls.** The intake lists each value of the chain run: each value of a
  sidecar or of the pipeline file, and each constant of a step that the export put into the
  graph of a file. Examples are a rotation target, a border mode, a divisor of the depth and
  the anchors of a box decode. For each one, the run has a negative control: a part of the
  run with a wrong value. For a constant of a graph, the exporter makes a file with the wrong
  constant. A control fails in a part when one or more quantities of one final output or more
  are above their limits in that part. A part tests a value only when, in that part, a step
  that reads the value runs, and a value that the part compares comes from the result of
  that step. The result can go through an `@prev` input that gets the output of the
  pipeline. A control counts only in a part that tests its value: do the control in such a
  part. A value on the path from the first model needs the part `image`, when few instances
  of the part `stepwise` use that path. A value that no part tests has no control check and
  no source check. The result is then `fail`, unless the value is of one of the two kinds of
  the item "Values with no control" (ADR-DP0T).
- **The two checks of a value.** One of two checks confirms each value of the list. A value
  that no check confirms gives the result `fail`
  ([ADR-5WFS](../decisions/entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)).
  1. The control check: the negative control of the value fails in one part or more.
  2. The source check: compare the value with the value that the upstream source gives, at
     the version that the intake pins. When the two are equal, the value is confirmed. When
     they are different, the result of the chain run is `fail`.

  The source check is only for a value whose control ran in each part that tests the value
  and failed in no part. These rules apply to it:
  - A value with no control run cannot have the source check.
  - A value that the exporter made or chose, and a constant of a step that the export put
    into a graph, cannot have the source check.
  - `source_checks` of `chain_check` has the value, each quantity of each final output of its
    control in each part where the control ran, and the file and the line of the upstream
    source. The default of
    an option counts as the value of the source. When the value says that the upstream does
    not have a step, the intake names each step of the upstream that was read, with its
    lines.
  - When the control changes a final output of one input or more, the intake gives the
    number of those inputs, and the median and the 95 % point of the distance of the run and
    of the control on them. These numbers are information: no limit applies to them.
- **Values with no control.** Two kinds of value have no negative control. The first kind
  has no other form that the host runs: the host refuses each other value. The host
  refuses a value when it does not load the file. It also refuses a value when it loads
  the file and then refuses the run of each part that reads the value
  ([ADR-5WFS](../decisions/entries/5WFS-a-value-of-the-chain-run-is-confirmed-by-its-control-or-by-the-upstream-source.md)).
  A part that does not read the value is not a control of it. Example: a wrong `@prev`
  input of a node loads, the host refuses the part `stepwise`, and the part `image` has
  no earlier frame. The second kind is a
  value that no step on the path from the source image to the port of a final output reads,
  for each final output: a label, a skeleton edge, or a value of a node that is on the path
  to the port of no final output. A node that makes the value of an `@prev` input is on the
  path to each port that its result reaches on a later frame. A control that ran and
  changed no output on these inputs does not make its value a value of this kind: such a
  value has the source check. A value of the two kinds is not in `controls` and not in
  `source_checks`. For each one, the intake names the check that it has in place of a
  control: the rule that refuses the other form, the error with which the host refuses
  the run, or the test that compares the value.
- **The copy check.** A copy check is one more comparison with the upstream side, for one
  final output in one part. The chain run has a copy check only when the user set its limits.
  It shows the cause of a difference. Example: the copy makes the crop of each model with
  the crop method and the image library of the upstream program. Then the copy check shows
  a mistake of the conversion of a model, and the part of the sidecar path also shows the
  difference of the two image libraries. These rules apply (ADR-DP0T):
  - The upstream side is the upstream program, as in each part. The other side is the copy
    path: the sidecar path, in which code of the exporter does one step or more in place of
    the steps of the sidecar path. This code is a copy of the algorithm of the upstream
    program for these steps. The copy path runs the ONNX file of each model of the model
    chain. Each step that the copy does not replace is the step of the sidecar path.
  - The copy is never the upstream side, and it replaces no step of the upstream program.
  - A copy check has the inputs, the mode of the upstream program, the pairing rule and the
    quantities of its final output in its part. It needs one instance or more of the
    upstream side and one pair or more, as a part does. In the part `stepwise`, the copy
    path gets each value of frame `t - 1` as the sidecar path gets it.
  - A copy check does not replace a part. Its final output must have that part, and the part
    keeps its run, its limits and its result.
  - The user sets one limit for each quantity of a copy check before the run, and the intake
    cites that decision with its numbers. A run of a copy with no limit of the user is a
    measurement. It is not a copy check.
  - When the user set the limits of a copy check, the chain run has that copy check. The
    exporter must not leave it out.
  - A copy check passes when each of its quantities is at its limit or below it.
  - A copy check confirms no value. A negative control is a run of the sidecar path in a
    part.
  - `copy_check` of `chain_check` records the copy: each step that the copy does, the file
    and the lines of the upstream source that give that step, the step of the sidecar path
    that it replaces, and the path of the code of the copy in the exporter repository. It
    also holds the limits, the measured quantities and the counts of each copy check.
- **The same-frame check.** A same-frame check is one more comparison with the upstream
  side, for a chain run that has one final output with no part `stepwise`. In the part
  `stepwise`, the quantities of each other final output whose path reads that port hold the
  difference of that final output, which has no limit in a run on frames in order. A
  same-frame check compares these final outputs without that difference. A chain run has one
  same-frame check at most. A chain run with two or more final outputs with no part
  `stepwise` has none: a same-frame check for it needs a spec change
  ([Submit a spec change](submit-your-work.md#submit-a-spec-change)). These rules apply
  ([ADR-2R1V](../../decisions/entries/2R1V-a-same-frame-check-beside-the-part-stepwise.md)):
  - The run is a stepwise run with these changes. The replaced ports are the port of the
    final output with no part `stepwise`, and each port on the path from its model to that
    port.
    - Each step of frame `t` that reads a replaced port gets the output of the upstream
      program for frame `t`. That output has the form of the port that the step reads, as
      in a stepwise run.
    - An `@prev` input of a step that runs, whose value comes from the port of that final
      output, gets the output of the upstream program for frame `t - 1`.
    - A step does not run only when its result reaches no compared value. A step on the
      path to that port whose result another final output also reads, for example a box
      that two models read, runs as in the part `stepwise`.
    - A step that runs can read a point of a replaced port that the upstream program does
      not give. Then the final outputs on the path of that step have no same-frame check,
      and the intake says so.
  - The check compares each other final output whose path reads a replaced port, and no
    other one. Each one has the inputs, the mode of the upstream program, the pairing rule
    and the quantities of its part `stepwise`.
  - A same-frame check does not replace the part `stepwise` of a final output that it
    compares. That part keeps its run with the output of the pipeline, its limits and its
    result.
  - These rules of a copy check apply to a same-frame check with no change: the instances
    and the pairs that it needs, the limits of the user, a run with no limit of the user,
    a check that the exporter must not leave out, when it passes, and that it confirms no
    value.
  - In a run on frames in order, no host can give a port a value of the same frame from
    files ([Taps](../../tracker-pipelines/taps.md#behaviour) item 5). Thus code of the
    parity script gives these steps their value, and each step that runs is the step of
    the sidecar path.
  - `same_frame_check` of `chain_check` records the check: the port of the final output with
    no part `stepwise`, the path of that code in the exporter repository, and the limits,
    the measured quantities and the counts of each final output that the check compares.
- **Environment.** An image library can give another pixel with another version. The manifest
  records the package of the image library with its full version, and the upstream program
  with its version and its mode in each part.
- **Result.** A part passes when each quantity of each final output of that part is at its
  limit or below it. The result
  of the chain run is `pass` when each part passes, each copy check and each same-frame
  check passes, and one of the two checks confirms each
  value. Each other result is `fail`. The result has no third value. A chain run that is not
  done has no result: parity is then `to run` in the intake.
- **The record.** The exporter does the chain run and records it in the intake and in
  `chain_check` of the manifest of each model of the model chain. The reviewer does each part
  again with the package, and one negative control or more
  ([The gate on the reference files](#the-gate-on-the-reference-files), step 4). The reviewer
  does not do a copy check or a same-frame check again. In a copy check, code of the exporter
  does a step. In a same-frame check, code of the exporter gives a step its value. The
  reviewer reads that code.
- **A model of two or more model chains.** Each model chain has its own chain run, with a control
  or a source check for each of its values. The manifest of the model has the `chain_check` of one
  of these model chains. When a later pipeline uses the model, its manifest does not change. The
  `chain_check` of each model chain must be in the manifest of one of its models or more. The
  intake of the model names each other model chain: its pipeline file, the model whose manifest
  has its `chain_check`, and its result.

## Reference files

A `model` bundle can hold the folder `parity/`: the output of the parity run, as data. The model
gate of skellytracker compares the package with these files
(skellytracker ADR-T41E).

- `parity/parity.yaml` is the manifest.
- `parity/<size>.<precision>.npz` is the array file of one published size and precision, for
  example `m.fp32.npz`. Write it with `numpy.savez_compressed`. It must be 512 KiB or smaller
  ([ADR-5NVK](../decisions/entries/5NVK-parity-array-file-limit-512-kib.md)). It
  holds only numeric arrays. A reader loads it with `allow_pickle=False`.
- The folder holds no other file. Do not put an image or an ONNX file in it.
- `pack --dry-run` of `tools/intake_bundle.py` checks the manifest keys and each array file.
- Use the images of your parity run. Do not make a second image list.

### Manifest

```yaml
parity_format: 2
exporter: <exporter repo>
commit: <40 hex>                  # the commit of the script
script: <path of the parity script in the exporter repo>
upstream: {library: <name>, version: <version>}
chain_check:                      # only with a chain reference
  models: [<model_id>, ...]       # each model of the model chain, one time: a model is after each model that gives its input
  pipeline: <the pipeline file and its SHA-256>
  inputs: <the images or the recording of the chain run, with the SHA-256 of each file>
  environment: <the upstream program, its version and its mode in each part, and the package of the image library with its full version>
  final_outputs:                  # one final output or more
    <port>:                       # the port that holds the final output: `<node id>.<port name>` of the pipeline file
      model: <model_id>           # the model of this final output
      upstream_output: <each output of the upstream program that the run compares with the port>
      pairing: <the pairing rule: its quantity, its limit and the order of the pairs>
      depth: <true or false>
      class: <true or false>
      parts:
        image:                    # each final output has this part
          limit: {median: <number>, p95: <number>, missing: <number>, extra: <number>}
          measured: {median: <number>, p95: <number>, missing: <number>, extra: <number>}
          counts: {upstream: <integer>, sidecar: <integer>, pairs: <integer>}
        stepwise:                 # only for a pipeline with an `@prev` input
          limit: {median: <number>, p95: <number>, missing: <number>, extra: <number>}
          measured: {median: <number>, p95: <number>, missing: <number>, extra: <number>}
          counts: {upstream: <integer>, sidecar: <integer>, pairs: <integer>}
      # only in place of the part `stepwise`:
      no_stepwise: <the value that the upstream program does not give, and each `@prev` input whose value comes from this port>
  copy_check:                     # only when the user set the limits of a copy check
    copied: <each step that the copy does, the file and the lines of the upstream source that give it, and the step of the sidecar path that it replaces>
    code: <the path of the code of the copy in the exporter repo>
    final_outputs:
      <port>: {<part>: {limit: {<quantity>: <number>}, measured: {<quantity>: <number>}, counts: {upstream: <integer>, sidecar: <integer>, pairs: <integer>}}}
  same_frame_check:               # only when the user set the limits of a same-frame check
    port: <the port of the final output with `no_stepwise`: the steps that read it get the output of the upstream program>
    code: <the path of the code of the check in the exporter repo>
    final_outputs:
      <port>: {limit: {<quantity>: <number>}, measured: {<quantity>: <number>}, counts: {upstream: <integer>, sidecar: <integer>, pairs: <integer>}}
  controls:
    - value: <a value of a sidecar or of the pipeline file, or a constant of a graph>
      wrong: <the wrong value of the control>
      measured: {<port>: {<part>: {<quantity>: <number>}}}
  source_checks:                  # [] when each control fails
    - value: <as in controls>
      wrong: <the wrong value of the control>
      measured: {<port>: {<part>: {<quantity>: <number>}}}
      source: <the file and the line of the upstream source that gives the value>
onnx_runtime: <version>           # the ONNX Runtime of the raw values
seed: <integer>
images:
  - key: <image key>              # a dataset image
    source: coco-val2017
    id: <image ID in the dataset>
    sha256: <64 hex>              # of the bytes of the image file
    stop_gap: true
  - key: <image key>              # a made image
    made: {op: <operation>, from: [<image key or dataset image ID>, ...], <numbers of the operation>}
    pixels_sha256: <64 hex>       # of the bytes of the decoded image: uint8, BGR, (H, W, 3), C order
    stop_gap: true
files:
  - path: <size>.<precision>.npz
    sha256: <64 hex>
    raw_limit: {<output name>: <number>}    # or `<output name>: {<kind>: <number>}`: see `raw_limit` below
    final_limit: {box: <number>, score: <number>}    # `object_detector`
    inputs: {<item key>: <64 hex>}
```

- `parity_format` is the number of the format of the reference files. It increases by one when
  the keys or the arrays of the reference files change, or change their meaning, after a program
  release read the old number
  ([ADR-18SZ](../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md);
  [ADR-5F2Q](../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md)).
  A checker refuses each other value. The value 2 holds these changes against 1:
  - the value of `raw_limit` of a `packed_detections` output can be a mapping from the kind of a
    column to its limit
    ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md));
  - the arrays `<image key>__final_row_keypoints` and `<image key>__final_row_keypoint_scores`,
    and the keys `keypoint` and `keypoint_score` of `final_limit` (ADR-5DVQ);
  - only the 100 rows with the highest score for a model with both roles and packed keypoints, and
    for an `object_detector` model with a `class_logits` output
    ([ADR-5RHF](../decisions/entries/5RHF-parity-rows-of-a-model-with-class-logits.md));
  - the optional key `chain_check`, for the models of a chain reference
    ([ADR-BJ1D](../decisions/entries/BJ1D-a-chain-reference-replaces-the-reference-on-the-input-tensor.md));
  - the arrays, the limits and the gate of a top-down model with the `coordinate` decode
    (ADR-BJ1D);
  - for a `keypoint_coordinates` output with `score` in its `components`: the mapping of
    `raw_limit`, the array `<item key>__final_keypoint_scores` and the key `keypoint_score` of
    `final_limit`
    ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md));
  - in `chain_check`: the key `final_outputs` in place of `pairing`, `final_output` and
    `parts`, the key `counts` of a part, the measured values of a control for each final
    output, and the optional key `copy_check`
    ([ADR-DP0T](../../decisions/entries/DP0T-a-chain-run-with-more-than-one-final-output.md));
  - in `chain_check`: the optional key `same_frame_check`
    ([ADR-2R1V](../../decisions/entries/2R1V-a-same-frame-check-beside-the-part-stepwise.md));
  - the optional arrays `<item key>__accepted_<name>`
    ([ADR-Z8BV](../decisions/entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md)),
    also with another number of rows than the final arrays (ADR-DAB4).

  The six last changes, and the 100 rows of a model with a `class_logits` output, do not increase
  the value: no program release read the value 2 (ADR-18SZ item 4).
  A file of the value 2 that has none of them does not change.
- `chain_check` is optional. When it is present, the model is a model of a
  [chain reference](#a-chain-reference), and the manifest of each model of the model chain has
  the same `chain_check`. The one exception is a model of two or more model chains: its manifest
  has the `chain_check` of one of them.
  - `models` has two models or more, and each model one time. A model is after each model
    that gives its input. The last model is the `model` of one final output or more.
  - `final_outputs` has one key for each final output: its port, as `<node id>.<port name>` of
    the pipeline file. A key matches `^[a-z][a-z0-9_-]*\.[a-z][a-z0-9_]*$`: a
    [port reference](../../tracker-pipelines/graph.md#fields) with no `@prev`. A model chain
    with one final output has one key
    ([ADR-DP0T](../../decisions/entries/DP0T-a-chain-run-with-more-than-one-final-output.md)).
  - `model` of a final output is a model of `models`: the model of that final output.
  - `upstream_output` of a final output names each output of the upstream program that the
    port holds.
  - `depth` of a final output is true when the chain run compares `z` of that final output.
    `class` is true when it compares the class of that final output.
  - `parts` of a final output has the key `image`. It has the key `stepwise` only for a
    pipeline with an `@prev` input. It has no other key.
  - `no_stepwise` is only for a final output with no part `stepwise`
    ([A final output with no part `stepwise`](#a-chain-reference)). It is a string: the
    reason. When the pipeline has an
    `@prev` input, each final output has the part `stepwise` or the key `no_stepwise`, and
    never the two, and one final output or more has the part `stepwise`. When the pipeline has
    no `@prev` input, no final output has one of the two.
  - `limit` of a part has the keys `median`, `p95`, `missing` and `extra`. It has
    `depth_median` and `depth_p95` when `depth` of its final output is true, and not when it
    is false. It has `other_class` when `class` of its final output is true, and not when it
    is false. Each value is a finite number of 0 or more.
  - `measured` of a part has the keys of its `limit`, and each value is the value of the run:
    a finite number that must not be above its limit.
  - `counts` of a part has the keys `upstream`, `sidecar` and `pairs`: the number of
    instances of that final output on the upstream side and on the sidecar path, and the
    number of pairs, over all inputs of the part. Each value is an integer of 1 or more, and
    `pairs` is not above `upstream` or `sidecar`. `missing` of `measured` is
    `(upstream - pairs) / upstream`, and `extra` is `(sidecar - pairs) / upstream`. Write
    these two values with four decimal places or more: each one must be within 0.00005 of
    its formula, which is one half of the fourth decimal place.
  - `copy_check` is optional: it is present only with a copy check
    ([The copy check](#a-chain-reference)). Its `final_outputs` has one key or more of
    `final_outputs`. The value of each has one key or more of the `parts` of that final
    output: a copy check does not replace a part. Each of these has a `limit` and a
    `measured` with the keys of the `limit` of that part of that final output, and the
    `counts` of the copy check, with the rules of `counts` of a part. The values of `limit` are the limits of the user for the
    copy check, and no value of `measured` is above its limit.
  - `same_frame_check` is optional: it is present only with a same-frame check
    ([The same-frame check](#a-chain-reference)). `port` is the key of a final output that
    has `no_stepwise`. `final_outputs` has one key or more of `final_outputs`, and each one
    is a final output that has the part `stepwise`. The value of each has a `limit` and a
    `measured` with the keys of the `limit` of that part, and `counts`, with the rules of a
    copy check in that part. A `chain_check` with two or more final outputs that have
    `no_stepwise` has no `same_frame_check`.
  - `controls` has one item or more. `measured` of a control has one key or more of
    `final_outputs`. The value of each has one key or more of the `parts` of that final
    output. The value of each of these is a mapping with one or more keys of the `limit` of
    that part. One or more values of the control must be above their limits.
  - `source_checks` is a list, and it can be empty: it has one item for each value with the
    source check ([The two checks of a value](#a-chain-reference)). `measured` of an item has
    the form of `measured` of a control, with each key of the `limit` of each part that it
    names. When it names a part, it names that part for each final output that has the part.
    No value is above its limit. The `value` of an item is not the `value` of
    an item of `controls` or of another item of `source_checks`.
  - Each other value is a string.
- No image goes into a bundle or into git. The manifest names each image. The reviewer gets a
  dataset image from its local copy of the dataset, and it makes a made image.
- A dataset image of the manifest must be an image of [`parity-images.yaml`](parity-images.yaml),
  with the `id` and the `sha256` of that list. Each image of `from` of a made image must be an
  image of that list. `pack --dry-run` of `tools/intake_bundle.py` checks this rule.
- `stop_gap: true` marks an image that is not a frame of a freemocap recording. The standard set
  is a stop-gap. A set of frames that freemocap records replaces it as a new version of
  `parity-images.yaml`. Then a new model PR gives the new images. The format does not change.
- A made image has one of these operations. Each resize is `cv2.resize` with `INTER_AREA`.
  - `flat`, with `size: [w, h]` and `value`: each value of the image is `value`.
  - `crop`, with `box: [x1, y1, x2, y2]`: the rows `y1` to `y2 - 1` and the columns `x1` to
    `x2 - 1` of the one image of `from`.
  - `resize`, with `size: [w, h]`: the one image of `from`, resized to `size`.
  - `hconcat`, with `height`: each image of `from`, resized to the height `height` and the width
    `round(w * height / h)`, side by side in the order of `from`.
  - `vconcat`, with `width`: each image of `from`, resized to the width `width` and the height
    `round(h * width / w)`, one below the other in the order of `from`.
- An item is one image of a model whose `role` includes `object_detector`, or one person of a
  top-down `keypoint_detector` model. The key of a person is `<image key>_<name>`. For a top-down
  model with the `coordinate` decode, an item is one ROI of one image, with a key of the same
  form ([Array files](#array-files)). `inputs` lists the
  items in the order of the run. Each value is the SHA-256 of the bytes of the input tensor of the
  item: the tensor of your host preprocessing, in the `input.dtype` of the precision, with no batch
  axis, in C order. Each item of `inputs`, and no other key, has each array of its form in the
  array file: the gate does not look at an image that `inputs` does not list.
- `raw_limit` gives, for each output, the largest permitted difference of a raw value. Use 0.05
  for a box output in pixels and 0.0001 for a score output with fp32. Use 1.0 and 0.002 with fp16.
  Use 0.01 for a SimCC output. For a box output and for a `keypoint_coordinates` output, use the
  value in pixels, divided by the factor that changes the space of the output to model-input pixels:
  1 for `pixel`, the larger side of the model input for `normalized_01`, and half of that side for
  `normalized_11`. The space is `object.decode.box_space` for a box output, and
  `keypoint.decode.coordinate_space` for a `keypoint_coordinates` output
  ([ADR-H5VC](../decisions/entries/H5VC-raw-limit-of-a-normalized-box-output.md)). Use the value of a score output for an output with the
  semantic `crop_score` or `binary_class` (ADR-BJ1D). Write a different value only with a
  measurement, and give the measurement in the intake. `raw_limit` compares the package with the
  stored outputs of the same ONNX file. It is not a limit for the comparison with the upstream
  model.
- For a `packed_detections` output, the value of `raw_limit` can be a mapping from the kind of a
  column to its limit: `{box: <number>, score: <number>, keypoint: <number>,
  keypoint_score: <number>}`. `box` is the four box columns. `score` is the column of
  `object.decode.score_field`. `keypoint` is each `x` and `y` column of a packed keypoint, and
  `keypoint_score` is each `score` column of a packed keypoint. The mapping has one key for each
  kind that the output has. Use the box values above for `box` and `keypoint`, and the score
  values above for `score` and `keypoint_score`. A column of no kind uses the smallest limit of
  the mapping. One number is also valid: it is then the limit of each column of the output
  ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
- For a `keypoint_coordinates` output with `score` in its `components`, the value of
  `raw_limit` is a mapping from the kind of a value to its limit:
  `{keypoint: <number>, keypoint_score: <number>}`. `keypoint` is each value of a component
  that is not `score`: `x`, `y` and `z`. `keypoint_score` is each `score` value. The mapping must
  have exactly these two keys. Use the value of a `keypoint_coordinates` output above for `keypoint`, and the
  value of a score output above for `keypoint_score`: 0.0001 with fp32 and 0.002 with fp16. One
  number is not valid for this output: it gives the limit of a coordinate to each score, and
  with `coordinate_space: pixel` and fp16 each score in `[0, 1]` then passes. An output with no
  `score` component keeps one number. A mapping is valid only for a `packed_detections`
  output and for this output
  ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
- `final_limit` of an `object_detector` gives the export error of step 3 for this size and
  precision, measured in the final quantity: `box` in model-input pixels and `score`. Run the
  upstream decode on the ONNX outputs of the upstream tensors, and compare the result with the
  upstream final values. An export error of the raw outputs does not show a change of the row that
  the NMS keeps. `final_limit` is the measured value, with no margin
  ([ADR-MJ9R](../decisions/entries/MJ9R-final-limit-in-the-final-quantity.md)).
  Do not add the rounding allowance of [the gate](#the-gate-on-the-reference-files) to it.
  The measured `score` includes each row that the export error moves across `min_score`: only
  one side keeps such a row. To measure it, compare its score with the score of the same row of
  the other side before the score threshold ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
  `final_limit` of a `keypoint_detector` is
  `{bins: 1, outlier_fraction: 0.15}`, unless your parity run set a different measured gate with
  its negative controls.
- `final_limit` of a model with both roles and packed keypoints has `box` and `score`, as an
  `object_detector` has. It also has `keypoint`: the export error of the keypoint coordinates in
  model-input pixels, measured as `box` is. It has `keypoint_score`, measured as `score` is, only
  when the array file has the keypoint scores. The `final_limit` of a `keypoint_detector` does
  not apply to this model ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
- `final_limit` of a top-down model with the `coordinate` decode has `keypoint`: the export
  error of `x` and `y` in model-input pixels, over the items whose instance is present on the
  two sides. It has `depth` only with `keypoint.geometry: 3d`: the export error of `z`, in
  `keypoint.decode.depth_unit`. It has `crop_score` and `binary_class` only when the sidecar has
  the output: the export error of that value over each item. It has `keypoint_score` only when
  the array file has `<item key>__final_keypoint_scores`: the export error of the score of a
  keypoint, over the items whose instance is present on the two sides. The measured value
  includes a keypoint that is missing on one side: compare the two scores before the missing
  rule. Such a keypoint is not in `keypoint` and not in `depth`
  ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
  Each one is the measured value,
  with no margin (ADR-MJ9R). `bins` and `outlier_fraction` do not apply to this model (ADR-BJ1D).
- Do not round a value of `final_limit` down. Write each digit of the measured value, or round
  the value up: a limit below the measured value fails the file that gave it.
- `final_limit` must also pass
  [the comparison with the original](#the-comparison-with-the-original). With `__accepted_` arrays,
  measure it against them (item 4 of that heading).

### Array files

The raw values come from the ONNX file of the size and the precision, on the CPU EP of ONNX
Runtime, with the input tensor of `inputs`. The final values come from the upstream library on the
same image. Take each one directly from the upstream code: do not calculate it back from another
value. The array file of a model of a [chain reference](#a-chain-reference) has no final
array, and its `final_limit` is `{}`: the upstream program gives no final value for the
input tensor of an item (ADR-DP0T).
`<output name>` is a name of `outputs[].name` of the sidecar. The values of `seed` come
from `numpy.random.default_rng(seed)`.

For each image of an `object_detector` model:

| Array | Content |
|---|---|
| `<image key>__raw_rows` | int32. The 100 rows with the highest score, then 200 other rows chosen with `seed`. With 300 rows or fewer, each row. For a model with both roles and packed keypoints, and for an `object_detector` model with a `class_logits` output: only the 100 rows with the highest score, also when the output has 300 rows or fewer, and each row when it has 100 rows or fewer. The score of a row of `class_logits` is its highest class score: the largest value of all class columns, after the activation of the sidecar. Rows with the same score go in the order of their index, the lower index first ([ADR-5RHF](../decisions/entries/5RHF-parity-rows-of-a-model-with-class-logits.md)). |
| `<image key>__raw_<output name>` | The values of the output at these rows. |
| `<image key>__final_boxes` | float32, (K, 4). The boxes of the upstream library, `xyxy`, in source pixels, with the `min_score` of the sidecar. |
| `<image key>__final_scores`, `<image key>__final_classes` | float32 and int32, (K). |

For each image of a model with both roles and packed keypoints, the arrays of an
`object_detector` model and these arrays ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)):

| Array | Content |
|---|---|
| `<image key>__final_row_keypoints` | float32, (K, P, 2). The keypoints of the upstream library for the K rows of `<image key>__final_boxes`, in the order of these rows. Each row has `x` and `y` of its P points, in source pixels, in the order of `keypoint.point_names`. The values are the final values of the upstream library, after its clamp when it has one. A point that the upstream library does not give is NaN. |
| `<image key>__final_row_keypoint_scores` | float32, (K, P). The score of each keypoint. The file has this array only when the keypoints have a score source ([Decoded keypoints](../post/keypoint/schema.md#decoded-keypoints)). |

The raw keypoint values are columns of the `packed_detections` output. The array
`<image key>__raw_<output name>` of that output holds them, with no other array. A model with a
packed `z` needs a proposal for its arrays.

For each person of a top-down `keypoint_detector` model with SimCC outputs:

| Array | Content |
|---|---|
| `<person key>__box` | float32, (4). The input box, `xyxy`, in source pixels. |
| `<person key>__peak_bin_<output name>` | int32, (K). The first bin with the largest value, for each keypoint. |
| `<person key>__peak_value_<output name>` | float32, (K). The value at that bin. |
| `<person key>__final_keypoints`, `<person key>__final_scores` | float32, (K, 2) in source pixels and (K). The output of the upstream library. |

And one time for each SimCC output of the file:

| Array | Content |
|---|---|
| `sample_index_<output name>` | int64. Indices chosen with `seed` into the output of all persons, stacked in the order of `inputs` and flattened in C order. The outputs share 4096 indices equally. |
| `sample_value_<output name>` | float32. The values at these indices. |

For each item of a top-down `keypoint_detector` model with the `coordinate` decode (ADR-BJ1D):

| Array | Content |
|---|---|
| `<item key>__roi` | float64, (5). The ROI `(c_x, c_y, w, h, rotation)` that the crop gets, before `crop_policy`: source pixels, and radians ([Affine crop](../pre/resize-affine-crop.md#behaviour)). It replaces `<person key>__box`, which has no rotation. |
| `<item key>__raw_<output name>` | float32. Each value of the output for the item, with no batch axis. An output with one value for each crop gives an array with no axis. |
| `<item key>__final_keypoints` | float64, (P, 2). `x` and `y` of the upstream, in source pixels, in the order of `keypoint.point_names`. |
| `<item key>__final_depth` | float32, (P). Only with `keypoint.geometry: 3d`. `z` of each point as the upstream model gives it, before each conversion. |
| `<item key>__final_keypoint_scores` | float32, (P). Only when the `keypoint_coordinates` output has `score` in its `components`. The score of each keypoint as the upstream library gives it, in `[0, 1]`, with no threshold, in the order of `keypoint.point_names`. When the upstream model gives a raw value, the author applies the activation of the upstream library to it ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)). |
| `<item key>__final_crop_score`, `<item key>__final_binary_class` | float32, no axis. Only when the sidecar has the output. The value of the upstream model, with no threshold. |

- `<item key>__accepted_<name>` is optional, for each model that has final arrays. It takes the place
  of the final array `<item key>__final_<name>`, for example `__accepted_boxes` of `__final_boxes`.
  It has the type and the columns of that array, and each item has it. It holds the reference with
  the accepted differences
  ([The comparison with the original](#the-comparison-with-the-original), item 4). The final array
  stays the value of the upstream library
  ([ADR-Z8BV](../decisions/entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md)).
- The number of rows of `__accepted_<name>` can be different from `__final_<name>` only in a file
  with `__final_boxes`, and only when an accepted step adds or removes a detection. Then each final
  array of the file has its `__accepted_` array. The arrays of one item that the gate uses
  always have the same number of rows. In each other file, the two arrays have the same shape
  ([ADR-DAB4](../decisions/entries/DAB4-an-accepted-step-can-change-the-number-of-rows.md)).
- The final values come from the upstream library on the crop of the ROI of the item. A file
  of a model of a chain reference has `__roi` and the raw arrays only.
- The author gives the ROIs of the items: the output of an instance source on the images of the
  set, for example a detector and the box rule of its pipeline. The intake names the source and
  its version. A stored ROI is data. The gate does not run the instance source.
- `__roi` and `__final_keypoints` are float64. A float32 rotation changes the crop. A float32
  position in source pixels has a rounding error above the rounding allowance of the gate. Give
  float64 values to the upstream code that maps a position to source pixels. The float32
  arrays of the other forms do not change.
- The file holds no decision on a crop score, a class or a depth: it holds the value of the
  upstream model. The gate applies the rule of the sidecar to the two sides
  ([Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class);
  [Depth](../post/keypoint/schema.md#depth)). Thus the final arrays also have values for an item
  whose instance is not present.
- `<item key>__final_keypoint_scores` holds the scores of the stored side. A file has it when
  the `keypoint_coordinates` output has `score` in its `components`
  ([ADR-4DET](../decisions/entries/4DET-score-component-of-a-keypoint-coordinates-output.md)),
  and not for another output: a `keypoint_coordinates` output with no `score` in its
  `components` has no score source. The array holds no decision on a score: the gate applies
  the missing rule to the two sides. A file of a model of a chain reference has no such
  array: it has no final array, and the chain run compares no score of a keypoint
  ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).

A model of another role or with another output form needs a proposal for its arrays. A model
with SimCC outputs and a `crop_score` or `binary_class` output also needs one: no array of this
text holds these two outputs for it.

### The gate on the reference files

The reviewer does these steps in skellytracker for each array file. The package runs on the CPU EP.
It uses the thread count of the run that gave `final_limit`. The intake gives this count.

The gate gives each array file one of two results: `pass` or `fail`. A check of an item, a row
or a keypoint passes or fails, as the steps say.

- `fail`: one or more checks of the steps fail, or the reviewer compared no item.
- `pass`: each other case.

The acceptance gate of a model PR needs a `pass` for each array file
([Phase 3](phase-3-skellytracker.md)).

1. Get each image. A dataset image must have the `sha256` of the manifest. A made image must have
   the `pixels_sha256` of the manifest. Another OpenCV build can give other pixels for a resize.
   The reviewer reports such an image as "image not reproduced" and does not use it. The result
   is `fail` when the reviewer can use fewer than half of the images.
2. For each item, compare the SHA-256 of the input tensor of the package with `inputs`.
   - Equal: each raw value of the package must be within `raw_limit` of the stored value. With
     a mapping of `raw_limit`, each value has the limit of its kind. For a
     peak, the value of the package at the stored bin must be within `raw_limit` of the stored
     value.
   - Not equal: the reviewer reports "raw check not run: input differs" for the item. No check
     fails by this. A crop of two OpenCV builds can differ.
   - The form of `raw_limit` ([Manifest](#manifest)). For a `keypoint_coordinates` output
     with `score` in its `components`, `raw_limit` must be a mapping with exactly the keys
     `keypoint` and `keypoint_score`. For an output that is not this one and not a
     `packed_detections` output, `raw_limit` must be one number. If not, this step fails
     for the array file, also when no input tensor is equal
     ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
3. Compare the final output of the package with the final values, for each item. A file of a
   model of a chain reference has no final value: step 4 replaces this step for it. An array
   `__accepted_<name>` takes the place of `__final_<name>` in this step. The reviewer also makes
   sure that the file passes
   [the comparison with the original](#the-comparison-with-the-original), with the values of this
   step.
   - Rounding allowance: the upstream library computes a final coordinate in float32, and the
     package computes it in float64 ([Precision](../pre/interpolation.md#precision)). Thus the
     check of a coordinate permits one float32 step at the model input size more than the
     limit. The rounding allowance is `spacing(float32(max(T_w, T_h)))` in model-input pixels:
     the distance from the larger side of the model input to the next float32 number. It is
     `2^-15` (0.000030517578125) for a larger side from 256 to 511, `2^-14` (0.00006103515625)
     from 512 to 1023, and `2^-13` (0.0001220703125) from 1024 to 2047. It is a fixed value: it
     is not a field of `parity.yaml`, and it is not a part of `final_limit`. A score has no
     rounding allowance ([ADR-2XB7](../decisions/entries/2XB7-rounding-allowance-of-the-final-check.md)).
   - `object_detector`: pair each stored row with the package row of the same class that has the
     largest IoU. Each box coordinate must be within `box` plus the rounding allowance, times the
     resize scale of the image,
     and each score within `score`. A row that only one side keeps passes in two cases: its score
     is within `score` of `min_score` or of `nms.score_threshold`; or its IoU with a kept box can
     be on the other side of `nms.iou_threshold` when each coordinate of the two boxes moves by at
     most `box`. Apart from the rounding allowance, there is no other margin.
     With `nms.method: weighted`, the rows of the two sides are the rows after the merge. The
     IoU of the second case is then that of two first rows of clusters before the merge,
     because the merge reads these boxes: the first row of the cluster of the row that one side
     keeps, and the first row of another cluster. The reviewer takes them from the candidates
     of the package. For a row that only the stored side keeps, look at the candidates of the
     package whose IoU with that row is above `nms.iou_threshold`. The first row is the one of
     them whose score is nearest to the stored score: the merge keeps the score of its first
     row. The candidate with the largest IoU is not always the first row. Example with the
     threshold 0.3: the candidates `[0, 0, 10, 10]`, `[2, 0, 12, 10]` and `[4, 0, 14, 10]` with
     the scores 0.9, 0.85 and 0.85 are one cluster. Its row is `[1.961538, 0, 11.961538, 10]`
     with the score 0.9. The second candidate has the largest IoU with that row, and the first
     candidate is the first row. A pair has no other allowance when a candidate is in its
     cluster on one side only: each value must be in its limit (ADR-BJ1D).
   - A model with both roles and packed keypoints: do the `object_detector` check. Then compare
     the keypoints of each pair of a stored row and a package row. First apply the missing rule
     of [Decoded keypoints](../post/keypoint/schema.md#decoded-keypoints) to the stored
     keypoints, with the score `1.0` when the file has no score array. A keypoint that is missing
     on the two sides passes. A keypoint that is missing on one side passes only when the score
     of the other side is `keypoint_score` or smaller: the export error can move such a score to
     `0`. With no score array, a keypoint that is missing on one side fails. Each coordinate of
     each other keypoint must be within `keypoint` plus the rounding allowance, times the resize
     scale of the image, and its
     score within `keypoint_score`. The keypoints of a row that only one side keeps are not
     compared: the `object_detector` check decides that row.
   - `keypoint_detector`: compare the bin index of the two sides on each axis of the SimCC
     output, as integers. The package has the bin index of its decode
     ([SimCC decode](../post/keypoint/decode-simcc.md#behaviour)). A stored final value is in
     source pixels: apply the exact inverse of the unprojection of the person and of the
     coordinate rule of the SimCC decode, in float64, and round the result to the nearest
     index. A result that is more than 0.01 from an integer is not a bin of the output: the
     check of that item fails. A keypoint is an outlier when the two indices differ by more than `bins` on an axis,
     or when only one side gives it. Thus a float rounding does not make an outlier of a
     difference of exactly `bins` ([ADR-DF79](../decisions/entries/DF79-the-keypoint-gate-compares-whole-bins.md)). The median over the persons of the fraction of outliers must be `outlier_fraction` or
     smaller. There is no rule for the largest distance: one changed bin inside the export error
     can move a keypoint far.
   - A top-down `keypoint_detector` with the `coordinate` decode (ADR-BJ1D): each compared item
     must pass each of these checks. There is no median and no fraction of outliers.
     1. Crop score. The crop score of the package must be within `crop_score` of
        `__final_crop_score`. The stored result is the result of the crop score rule of
        [Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class)
        on `__final_crop_score`: present or not present. The package must give the instance
        with the stored result: for an instance that is not present, each keypoint of the
        package is a missing keypoint. Exception: when `__final_crop_score` is within
        `crop_score` of `keypoint.decode.min_crop_score`, each of the two results of the
        package passes. With no crop score output, each instance is present.
     2. Class. The value of the package must be within `binary_class` of
        `__final_binary_class`. For an instance that is present on the two sides, the class
        that the package gives must be the result of the class rule of that heading on
        `__final_binary_class`. Exception: when `__final_binary_class` is within
        `binary_class` of `0.5`, each of the two classes passes.

        `decision_passes` of `tools/parity_check.py` is the rule of the decisions of checks 1
        and 2.
     3. `x`, `y` and the score of each keypoint, when the instance is present on the two
        sides. The exception of check 1
        is the only case where an instance is present on one side only: the gate then does
        not do checks 3 and 4 for the item. First apply the missing rule of
        [Decoded keypoints](../post/keypoint/schema.md#decoded-keypoints) to the stored
        keypoints, with the score of `__final_keypoint_scores`, or with the score `1.0` when
        the file has no such array. With `keypoint.geometry: 3d`, a value of `__final_depth`
        that is not finite also makes the stored keypoint missing. A keypoint that is
        missing on the two sides passes. A keypoint that is missing on one side passes only
        when the score of the other side is `keypoint_score` of `final_limit` or smaller:
        the export error can move such a score to `0`. With no
        score array, a keypoint that is missing on one side fails. For each other keypoint,
        map the positions of the two sides to model-input pixels with the
        exact inverse of the unprojection of the item, in float64: for `affine_crop`, this is
        the warp matrix `M` of the item. Each difference of `x` and of `y` must be within
        `keypoint` of `final_limit` plus the rounding allowance. The comparison is in model-input pixels,
        because an ROI can have a rotation: a limit for each axis of the source image is then
        wrong. With a score array, the score of each such keypoint must be within
        `keypoint_score` of the stored score. A score has no rounding allowance. When the
        `keypoint_coordinates` output has `score` in its `components` and the file has no
        `__final_keypoint_scores`, this check fails for each item
        ([ADR-P1QC](../decisions/entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md)).
     4. Depth, when the instance is present on the two sides. Apply the conversion of
        [Depth](../post/keypoint/schema.md#depth) to `__final_depth`, in float64. Each
        difference from `z` of the package must be within `depth`. A depth has no rounding
        allowance. A keypoint that is missing on one side or on the two sides in check 3 has
        no depth check: `z` of a missing keypoint is NaN.

     The gate takes `keypoint.decode.min_crop_score`, the names of `keypoint.binary_class` and
     `keypoint.decode.depth_unit` from the sidecar. Thus checks 1, 2 and 4 prove that the
     package applies the rules of the sidecar, and that the export error changes no value by
     more than its limit. They do not prove these three values of the sidecar. The intake
     gives the source of each of these values, and
     [Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class)
     says how the author finds the class names.
4. A chain reference: do the chain run again, with the package as the sidecar path
   ([A chain reference](#a-chain-reference)). Use the pipeline file, the inputs, the pairing
   rules and the limits of `chain_check`, and the upstream program and the image library in the
   versions of `environment`. Do each part of each final output of `final_outputs`, one
   negative control or more of
   `controls`, and the control of each item of `source_checks`. Read the source line of each
   item of `source_checks`. Compare the values that the intake lists for the chain run with
   `chain_check`: each one is in `controls`, in `source_checks`, or among the values that the
   intake names with their other check. Do the run one time for the model chain, not one time
   for each model. Compare
   `chain_check` with the files
   ([ADR-DP0T](../../decisions/entries/DP0T-a-chain-run-with-more-than-one-final-output.md)):
   - Each key of `final_outputs` is the port that the rule of a final output gives, and
     `upstream_output` names each output of the upstream program that the port holds.
   - The intake lists each output of the upstream program in each mode of the run. Each one
     has its port in `final_outputs`, or the intake gives a reason that no port holds it, and
     the pipeline file agrees with that reason.
   - `model` of a final output is the model whose decode gives the value of that port. Each
     model of `models` is on the path to the port of one final output or more. The model of
     each `onnx_model` node on the path to the port of a final output is a model of `models`.
   - `depth` of a final output is true when the sidecar of its `model` has
     `keypoint.geometry: 3d`. `class` is true when an instance of that final output has one
     of two or more classes.
   - When the pipeline file has an `@prev` input, each final output has the part `stepwise`
     or the key `no_stepwise`. When it has none, no final output has one of the two.
   - For each `no_stepwise`: the intake cites the decision of the user for that final
     output, and the output of the upstream program does not fill the port. Each loop step
     of that final output is on the path to the port of a final output that has the part
     `stepwise`, and the intake lists each value that these loop steps read. `pipeline.md`
     has the quantities of that final output in the free run. In the stepwise run of the
     reviewer, each `@prev` input whose value comes from that port gets the output of the
     pipeline.
   - For `copy_check`: the intake cites the decision of the user with the limits, and the
     limits of `copy_check` are the limits of that decision. Each copy check of a decision
     that the intake cites is in `copy_check`. The reviewer does not do a copy check again:
     the copy path has code of the exporter. The reviewer reads that code and the source
     lines that `copied` names.
   - For each final output with `no_stepwise`: the intake cites the decision of the user on
     a same-frame check, or it says that the user set no limits for one. For
     `same_frame_check`: the limits are the limits of that decision, and a same-frame check
     of a decision that the intake cites is in `same_frame_check`. The intake names each
     port that gets the output of the upstream program: `port`, or a port on the path from
     the model to `port`. `final_outputs` has each other final output whose path reads one
     of these ports, and no other one. The one exception is a final output for which the
     intake names a step that reads a point that the upstream program does not give. The
     reviewer does not do the check again, and reads the code
     ([ADR-2R1V](../../decisions/entries/2R1V-a-same-frame-check-beside-the-part-stepwise.md)).

   The result of each array file of the model chain is `fail` in
   each of these cases: a quantity of a final output in a part of this run is above its
   limit, a part of this run has no instance of the upstream side or no pair for a final
   output, the control of
   the reviewer fails in no part, a value of the intake is in none of the three groups,
   `chain_check` does not agree with the files, or the reviewer did not do this run. It is
   also `fail` in each of these cases for an item of `source_checks`: its control is above a
   limit, no part tests its value, its source does not give the value, or the exporter made or chose the value. It is
   also `fail` in each of these cases for `copy_check`: the code does a step in place of the
   sidecar path that `copied` does not name, the code is not a copy of the source lines
   that `copied` names, or the code changes the upstream side. It is also `fail` in each of
   these cases for `same_frame_check`: the code gives a step a value that is not the output
   of the upstream program in the form of its port, the code does a step in place of the
   sidecar path, or the code changes the upstream side.
5. The reference files do not check a GPU EP. `certify` compares each GPU EP with the CPU run of
   the package, with the thresholds of the EP catalog. The exporter compares each fp16 file with
   its fp32 file on a GPU EP, and each fp32 file on a GPU EP with the CPU EP, before the hand-over
   ([Opset and GPU placement](validation-and-publishing.md#opset-and-gpu-placement)).

The model PR puts `parity/` in `skellytracker/tests/sidecar/fixtures/parity/<model_id>/` of the
skellytracker repository, with no change ([Submit a model](submit-your-work.md#submit-a-model)).
