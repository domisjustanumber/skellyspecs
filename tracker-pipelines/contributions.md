# Pipeline contributions

This file uses ASD-STE100 Simplified Technical English.

This file is the workflow to add a pipeline file or to change a node type of the pipeline spec. It
is the same for an exporter agent and for a human contributor. It is thin: the steps on GitHub are
in [Submit your work](../model-sidecars/model-addition-workflow/submit-your-work.md)
([ADR-S0TT](../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md);
skellytracker ADR-3SF2 item 7;
skellytracker ADR-271H).

## Choose the path

| You want to | Send | Template |
|---|---|---|
| Add a pipeline that uses the current node types | A PR with the pipeline file | [Pipeline intake](templates/pipeline-intake.md) |
| Add a node type, or change the params, the ports or the behaviour of a node type | An issue, then a spec PR with `node.<type>` sections | [Node proposal](templates/node-proposal.md) |
| Change how a model is preprocessed, run or decoded | A sidecar proposal, not a node proposal | [Change proposal](../model-sidecars/templates/change-proposal.md) |

The pipeline spec never defines model processing. An `onnx_model` node only refers to a sidecar
([Pipeline Spec Rules](AGENTS.md)).

## Add a pipeline

1. Read the [pipeline spec](README.md): [Pipeline file](file.md), [Graph](graph.md),
   [Outputs](outputs.md) and the section of each node type that you use.
2. Write `<pipeline_id>.pipeline.yaml`. Set `source.name` to the name of your repo, in lower case.
3. Give each `onnx_model` node its `key` and its `sidecar_sha256`: the SHA-256 of the bytes of the
   sidecar. The model can be landed, or in a model PR that merges first. It can be
   a model of another exporter.
4. If the pipeline needs a node change, open its issue first. Its spec PR merges before your PR.
5. Write `pipeline.md` from the [pipeline intake template](templates/pipeline-intake.md).
6. Run `pack --dry-run` ([Pack a version](../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)).
   [Pipeline bundles](../model-sidecars/model-addition-workflow/hand-over.md#pipeline-bundles)
   gives the rules of the file.
7. Open a PR to `skellytracker` that adds the file in `skellytracker/core/model_zoo/pipelines/`. Its base
   is the branch that [Submit a model](../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-model)
   gives. Give the content of `pipeline.md` in the PR text.

## Change a node type

1. Open the issue ([Open an issue](../model-sidecars/model-addition-workflow/submit-your-work.md#open-an-issue)).
   [Proposal forms](../model-sidecars/model-addition-workflow/hand-over.md#proposal-forms) tells what one
   issue holds.
2. Write `proposal.md` from the [node proposal template](templates/node-proposal.md). `sections`
   lists only `node.<type>` sections. A node change that comes with a sidecar change is two
   issues and two PRs that link to each other.
3. A glue node with an algorithm gives `reference/node_<type>.py` and `vectors/node.<type>.yaml`.
   [Reference implementations](../model-sidecars/model-addition-workflow/reference-implementations.md)
   gives the rules of a reference module. Run `fill` of `tools/make_vectors.py`, then
   `pack --dry-run`.
4. When the issue has the label `direction-ok`, put the change in your clone of `skellyspecs` with
   [Procedure B](../.agents/skills/change-pipeline-spec/SKILL.md#procedure-b-land-an-accepted-node-proposal) of
   `change-pipeline-spec`. The entry is in the [pipeline log](decisions/README.md), with the status
   `proposed`. Then
   [submit the spec change](../model-sidecars/model-addition-workflow/submit-your-work.md#submit-a-spec-change).

From the 2.0.0 pre-release, a node change of the package code comes as a PR to skellytracker
([Patches](../model-sidecars/model-addition-workflow/hand-over.md#patches)).

## Compare a pipeline with an upstream program

Do this when the pipeline copies an upstream program that gives one final output or more of
its model chain, and no input tensor of a model. The models of the pipeline then share one
parity run, the chain run.
[A chain reference](../model-sidecars/model-addition-workflow/parity.md#a-chain-reference) gives
its rules: the final outputs, the parts, the pairing rule, the quantities, the limits, the
negative controls, the copy check, the same-frame check and the result
([ADR-DP0T](../decisions/entries/DP0T-a-chain-run-with-more-than-one-final-output.md);
[ADR-2R1V](../decisions/entries/2R1V-a-same-frame-check-beside-the-part-stepwise.md)).

A pipeline with an `@prev` input has the two parts of the chain run, on the frames of one
recording
([ADR-74DC](decisions/entries/74DC-a-pipeline-with-a-loop-is-compared-stepwise.md)). In the
part `image`, each frame is a single image, and the pipeline runs in the running mode `image`.
In the part `stepwise`, the two sides run on the frames in order, and the upstream program runs
in its mode for a video. The run of the pipeline in that part is a **stepwise run**:

1. On frame `t`, the value of each `@prev` input comes from the final outputs of the upstream
   program for frame `t - 1`. The pipeline does not get its own output of frame `t - 1`. Item 5
   has the one exception.
2. The parity script only puts each final output into the form of the port that holds that
   final output: the rows in the order of the upstream program, with the point
   names of the port. It does no other step. When an `@prev` input names another port, the
   nodes of the package make the value of that port from these values. Thus code of the script
   never does a step that a node of the pipeline file does: a wrong param of such a node
   changes the run. `pipeline.md` names the port of each final output.
3. On the first frame, each `@prev` value is empty, as in each run.
4. A temporal node keeps its own state ([Running](running.md#behaviour) item 5). When the
   package runs a temporal node of the loop a second time on one frame, to make an `@prev`
   value, the node starts from its state before that frame, and the state of the second run goes.
5. When the upstream program does not give a final output in a form that fills its port, the
   pipeline has no stepwise run. The chain run is then not done, and parity is `to run` in the
   intake of each model. The one exception is a final output with no part `stepwise`
   ([A chain reference](../model-sidecars/model-addition-workflow/parity.md#a-chain-reference),
   the item "A final output with no part `stepwise`"; ADR-DP0T). The pipeline then has a
   stepwise run for the other final outputs. In it, each `@prev` input whose value comes from
   the port of that final output gets the output of the pipeline for frame `t - 1`. That item
   says when a value comes from that port: it includes a port before that port whose value
   the nodes cannot make from a final output that has the part `stepwise`. Each
   step of frame `t` that reads that port gets the output of the pipeline for frame `t`, as
   in each run. Each other `@prev` input gets its value as items 1 and 2 say.

Thus a difference on one frame does not change the next frame, and each frame is one
comparison. With the exception of item 5, this is not true for a step that reads the output
of the pipeline: the limits of the other final outputs then include that difference.
A **free run** is a run in which the pipeline gets its own output. Record the
quantities of a free run in `pipeline.md` as a measurement, and in no other file. A free run is
not a part of the chain run: a small difference grows through the loop of the pipeline. A final
output with no part `stepwise` needs the quantities of a free run.

## What skellytracker does

The maintainer reviews the PR with the skill
`change-pipeline-spec`. skellytracker implements a node type with the skill `implement-pipeline-node`. The
[States](../model-sidecars/model-addition-workflow/hand-over.md#states) and the
[Responses](../model-sidecars/model-addition-workflow/hand-over.md#responses) are those of the
model addition workflow.
