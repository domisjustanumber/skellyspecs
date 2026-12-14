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
7. Open a PR that adds the file. Give the content of `pipeline.md` in the PR text.
   - Before stage 1.10 of the implementation plan (`specs/sidecar-implementation-plan.md` of
     skellytracker), the place is `tracker-pipelines/examples/` of `skellyspecs`. Add its entry to
     `tracker-pipelines/inventory.yaml`.
   - After stage 1.10, the place is `skellytracker/core/model_zoo/pipelines/` of skellytracker.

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

## What skellytracker does

The maintainer reviews the PR with the skill
`change-pipeline-spec`. skellytracker implements a node type with the skill `implement-pipeline-node`. The
[States](../model-sidecars/model-addition-workflow/hand-over.md#states) and the
[Responses](../model-sidecars/model-addition-workflow/hand-over.md#responses) are those of the
model addition workflow.
