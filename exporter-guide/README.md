# Exporter guide

**Status: phases 1 and 2 passed a first rebuild. Phase 3 (accuracy reports and benchmarks) is not
a part of this guide yet.**

This guide tells an agent how to build an exporter, or how to build one again from an empty branch.
An exporter is a repository that exports one or more model families of an upstream library to ONNX,
writes the sidecar of each family, proves parity with the upstream library, and gives the result to
skellytracker as a bundle. A sidecar is one YAML file that describes the runtime contract of one
model family ([sidecar spec](../model-sidecars/README.md)).

Read this file first. It is the only entry point. You need no other context: each page tells what
it is for, when to read it, its steps, its inputs, its outputs and its stop points.

## Status and owner

- A local plan of the user owns the creation of this guide. Git does not track that plan. Do not
  ask for it, and do not use a different draft as a rule. If this guide does not tell you what to
  do, stop and ask the user.
- This repository, `skellyspecs`, owns the guide. It is in `exporter-guide/`
  ([ADR-NRH7](../decisions/entries/NRH7-import-of-the-exporter-guide.md)). It came from
  `specs/draft/exporter-guide/` of skellytracker. The first test run, the rebuild of
  OpenMMLab-Exporter ([OpenMMLab test run](libraries/openmmlab-test-run.md)), passed the end gate
  on 2026-12-08 with two waivers. Phases 1 and 2 are not a draft
  ([ADR-MHY1](../decisions/entries/MHY1-the-exporter-guide-leaves-draft.md)).
- The work of this guide ends at the hand-over and the acceptance gate of skellytracker.

## What applies now

- Each page of this guide applies now. A page that is not written has no rule here yet. Phase 3 is
  such a part.
- [`sidecars/README.md`](sidecars/README.md) gives what is normative in the sidecar part.
- If a page of this guide and a file of the
  [model addition workflow](../model-sidecars/model-addition-workflow/README.md) do not agree,
  the workflow is correct, except where a page names a user ruling that replaces a workflow line
  ([known open items](sidecars/known-open-items.md#open-items-of-this-guide)). Tell the user about
  each other disagreement.
- The skellytracker 2.0.0 pre-release is not published today
  (stage 1.11 (`specs/sidecar-implementation-plan.md` of skellytracker)). Until
  it is published, your exporter uses the package of the checkout
  ([Run the skellytracker tools](sidecars/README.md#run-the-skellytracker-tools)).
- The exporter environment runs Python 3.13.18. An older Python is allowed only in an export
  container that obeys [Environment](features/environment.md#rules).

## Read order

1. This file.
2. [Role, sources and limits](guide/role-and-limits.md).
3. [The phases](phases/README.md).
4. The page of your current phase. It names each other page that a step needs.

## The phases

| Phase | Page | Ends at |
|---|---|---|
| 1. Bootstrap | [Phase 1: bootstrap](phases/phase-1-bootstrap.md) | Gate 1: the repository, the agent files, the decision log and the toolchain pass their checks. |
| 2a. Export | [Phase 2: export](phases/phase-2-export.md) | The final ONNX files, after the graph review of the user. |
| 2b. Sidecar and hand-over | [Phase 2: sidecar and hand-over](phases/phase-2-sidecar-and-hand-over.md) | The end gate: each bundle has a final response of the skellytracker session. |
| 3. Accuracy and benchmarks | not written | Not a part of this guide yet. |

## Files

| File | Content |
|---|---|
| [`guide/role-and-limits.md`](guide/role-and-limits.md) | Your role, the sources and their order, the hard limits, the stop points, unknown facts |
| [`guide/repository-layout.md`](guide/repository-layout.md) | The folders of an exporter and the boundary to skellytracker |
| [`guide/final-report.md`](guide/final-report.md) | The report to the user at the end of each phase |
| [`guide/acceptance.md`](guide/acceptance.md) | The "Done when" items of each phase, as an index |
| [`phases/`](phases/README.md) | The phases, their steps and their gates |
| [`features/`](features/environment.md) | One page for each feature: [environment](features/environment.md), [export chain](features/export-chain.md), [graph review](features/graph-review.md), [sidecars](features/sidecars.md), [agent files and decision log](features/agent-files-and-decision-log.md) |
| [`scaffold/`](scaffold/kit-values.md) | Files to copy into the exporter: [kit values](scaffold/kit-values.md), [project rules](scaffold/agents-md-project-rules.md), [`.gitignore` lines](scaffold/gitignore-additions.txt), [`pyproject.toml`](scaffold/pyproject.phase1.toml), [graph review template](scaffold/graph-review-template.md) |
| [`libraries/`](libraries/openmmlab.md) | Facts of one upstream library: [OpenMMLab](libraries/openmmlab.md), and its [test run](libraries/openmmlab-test-run.md) |
| [`sidecars/README.md`](sidecars/README.md) | The sidecar part: how to use it, the block for the exporter `AGENTS.md`, the "Sidecars" section and the dependency on skellytracker |
| [`sidecars/where-to-read.md`](sidecars/where-to-read.md) | The steps that check the two checkouts and the skellytracker branch |
| [`sidecars/known-open-items.md`](sidecars/known-open-items.md) | The known open items: what an existing exporter owes, and the open items of this guide |

## Add a model or request a spec change

To add a model, or to request a change to the sidecar spec, follow the
[model addition workflow](../model-sidecars/model-addition-workflow/README.md). It is the same
process for an exporter agent, a human contributor and a skellytracker session. It holds the rules
for the sidecar files, the validation, the publishing, parity and the hand-over. This guide does not
repeat them. It gives the order of the steps and links each rule.

To add a pipeline file, or to change a node type of the pipeline spec, follow
[Pipeline contributions](../tracker-pipelines/contributions.md).

## Paths

- The skellytracker checkout must be in `../freemocap/skellytracker` from the root of your repo,
  on the branch `dom/sidecars-pipelines-jpegs`
  ([Where to read the spec](sidecars/where-to-read.md#where-to-read-the-spec)).
- The `skellyspecs` checkout must be in `../freemocap/skellyspecs`, on the branch `main`. It holds this guide, the
  sidecar spec, the pipeline spec and the skills.
- Read this guide in that checkout:
  `../freemocap/skellyspecs/exporter-guide/`. Read its files as normal files. Then
  the relative links resolve.
- Do not change a file of a checkout. The only exception: the new version folders of your own
  bundles in `intakes/` ([Hand-over bundles](../model-sidecars/model-addition-workflow/hand-over.md)).

### After the move

The sidecar spec, the pipeline spec, the skills and this guide are in the repository `skellyspecs`
([ADR-NRH7](../decisions/entries/NRH7-import-of-the-exporter-guide.md)). The pages of this guide, of
the model addition workflow and of the skills give each of their paths in the checkout
`../freemocap/skellyspecs`.

- The package, `intakes/` and `tools/intake_gate.py` are in skellytracker. A page gives their paths
  in the checkout `../freemocap/skellytracker`.
- `tools/intake_bundle.py`, `tools/make_vectors.py` and `tools/sidecar_refs.py` are in
  `skellyspecs`. skellytracker has no copy. The command lines of the pages run them in the
  checkout `../freemocap/skellyspecs`, and give `intakes/` of skellytracker as `--root`.
- The checkout steps of [Where to read the spec](sidecars/where-to-read.md#where-to-read-the-spec)
  check the two checkouts. The commit of the spec text is the commit of the `skellyspecs` checkout.
  A record of a run gives two commits: the skellyspecs commit of the spec text and the skellytracker
  commit of the package ([ADR-TS5F](../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md)).
  If a step of this guide does not agree with these paths, stop and ask the user.
