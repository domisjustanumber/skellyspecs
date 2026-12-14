# Model addition workflow

Use this workflow for each new model. Use it also to request a change to the sidecar spec. This
workflow is also called the "new-model workflow".

The workflow is the same for each contributor: an exporter agent, a human contributor or a
skellytracker session. An exporter is a repo that makes ONNX files and writes their sidecars.
You do not need an exporter repo to follow this workflow.

The [sidecar spec](../README.md) is normative for the meaning of a sidecar. This workflow is
normative for the process: it tells how to apply the spec to a new model, and how to request a spec
change. It does not change the meaning of the spec. If this workflow and the spec do not agree, the
spec is correct. This workflow is not a section of the spec. It has no front matter, no section ID and no rule IDs.

## Files of the workflow

- [Read the spec](reading-the-spec.md): the files to read, the section IDs, the vectors and the links
  to the spec.
- [Rules](rules.md): the evidence rules and the stop rule.
- [Sidecar files](sidecar-files.md): Independence, Sidecar YAML, Path.
- [Validation and publishing](validation-and-publishing.md): Validation, Opset and GPU placement,
  Publishing, `source` and hashes.
- [Batch-conversion check](batch-conversion-check.md): the `batch` sub-command, its inputs, steps,
  verdicts and output.
- [Phase 1: can the current spec describe the model?](phase-1-intake.md)
- [Parity](parity.md)
- [Mapping hints for phase 1](mapping-hints.md)
- [Phase 2: propose a spec change and its implementation](phase-2-proposal.md)
- [Phase 3: what skellytracker does next](phase-3-skellytracker.md)
- [Reference implementations](reference-implementations.md)
- [Reference examples](reference-examples.md): the procedure that adds a spec example or replaces one
- [Submit your work](submit-your-work.md): the clones, the issue, the local checks and the PRs
- [Hand-over bundles](hand-over.md): the content of the local draft, its check, and the review of a PR

## Phases

Do phase 1 and phase 2, and [submit your work](submit-your-work.md). The maintainer does phase 3, and
accepts or refuses each change.

Two skills give the steps of phase 1 and phase 2. They use the rules of this workflow:

- [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md):
  phase 1 and the reference-implementation step.
- [`propose-sidecar-change`](../../.agents/skills/propose-sidecar-change/SKILL.md): phase 2.

Read each skill file in `skellyspecs`. Do its steps in order.

## Paths and words

- [Path bases](reading-the-spec.md#path-bases) gives the repository of each path in a code span.
- `<skellyspecs>` and `<skellytracker>` in a command line are the paths of your clones of the two
  repositories. Only the local checks and the PRs need them
  ([Make the two clones](submit-your-work.md#make-the-two-clones)).
- "The maintainer" is the user of `skellyspecs` and skellytracker, or an agent that works for that user.
  Some pages say "a skellytracker session" for this agent.
- "Your repo" is the git repo that holds your sidecar writer code, your host implementation and your
  parity scripts. In an exporter, it is the exporter repo.
- The templates and the skills say "the exporter" and "the exporter repo". If you are not an
  exporter, read "you" and "your repo".
- Links between the workflow files are relative.
- In the workflow and in the draft exporter guide, each file starts with one `#` title. Each file
  must stay small. A `README.md` lists the files of its folder.

## Stages

In the spec-build stage, the contributors add models, find gaps, propose spec changes and implement
each section on their host side. The skellytracker package code does not change. In the
implementation stage, skellytracker implements each section in the order that the models need it.
In the steady state, each spec change is specified and then implemented in skellytracker and in
the exporters in the same cycle.

## Hand-over

A spec change starts as a GitHub issue and lands with a PR to `skellyspecs`. A model lands with a PR to
skellytracker. [Submit your work](submit-your-work.md) gives the steps
([ADR-S0TT](../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md)).
A [bundle](hand-over.md) is only the local draft that the checks read. Write one `model` bundle for each
family, and one `proposal` bundle for each contract unit. No one reads the `plans/` folder of your repo.

## Files that you commit

Commit these files in your repo: the sidecar writer code, the host implementation of each section,
and the parity scripts. The intake and the proposals cite their commits. The fields file of each bundle
gives the commit of your repo in `source_commit`.

## Inputs

Get these inputs before you start:

- the ONNX files of every size and precision. A family needs the [verification batches](../common/batch-conversion.md#authoring-guidance),
  unless it forces a fallback form or the model cannot export a static graph
  ([Publishing](validation-and-publishing.md#publishing);
  skellytracker ADR-JAA4). Add the `dynamic` export
  if you plan to publish it;
- the upstream inference config;
- the upstream preprocessing code and postprocessing code;
- one reference output of the upstream library on a known image;
- the upstream definition of the keypoint convention (its points and their groups), when the
  convention is not in the registry `skellytracker/core/model_zoo/landmark_schemas/`
  ([Landmark schema](../post/keypoint/landmark-schema.md#behaviour);
  skellytracker ADR-23F5);
- the license of the weights, the upstream training config, and the config of each checkpoint
  that the training started from (`common.license`).

If an input is missing, do not stop. Write `missing` for it in the intake. Use the best secondary
source for the rows that need the input, and give each of these rows the verdict `unverified`. A
`near-miss` row or a `gap` row can rest on a secondary source (see "Rules"). When you stop, tell the
user which inputs are missing.

## A contributor with no git repo

If your code has no git repo yet, no commit exists. Follow these rules:

- Write `none (no git repo)` in each commit cell, and in `source_commit` of the fields file.
- Write `to run` as each parity result. A script without a commit is not evidence.
- In a vector file, write `unverified: <reason>` in place of `verified_against`.
- The intake and the proposals are allowed, but they are not complete. Complete them when the
  repo exists and the commits exist.

## In an exporter repo

These rules apply only to an agent or a person in an exporter repo:

- Read the sidecar part of the draft exporter guide first. Its entry point is
  [`exporter-guide/sidecars/README.md`](../../exporter-guide/sidecars/README.md). Follow its heading
  "How to use this guide".
- Before each sidecar task, do the steps of
  [Where to read the spec](../../exporter-guide/sidecars/where-to-read.md). They give the two
  commits.
- Change a file of `skellyspecs` or of skellytracker only on a branch of a fork of the user, as
  [Submit your work](submit-your-work.md) says. Each push needs the word of the user.

## Decisions

The decisions behind this workflow are in the [root decision log](../../decisions/README.md) and
the [spec decision log](../decisions/README.md) of skellytracker.
