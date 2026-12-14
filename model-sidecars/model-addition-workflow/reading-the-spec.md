# Read the spec

Read the sidecar spec, the templates and the skills on GitHub, in
[skellyspecs](https://github.com/domisjustanumber/skellyspecs). You need no local copy
([ADR-7MDK](../../decisions/entries/7MDK-exporters-read-and-install-from-github.md)). In an
exporter repo, first do the steps of
[Where to read the spec](../../exporter-guide/sidecars/where-to-read.md).

## The branch

Read the spec at one commit of the branch `main` of the `skellyspecs` repository. That branch has the
newest spec work. skellytracker has no copy of the spec. Take a skellytracker commit from the branch
`dom/sidecars-pipelines-jpegs` of [domisjustanumber/skellytracker](https://github.com/domisjustanumber/skellytracker)
until its upstream PR merges. Then take it from the branch `development` of
[freemocap/skellytracker](https://github.com/freemocap/skellytracker) ([ADR-71ZK](../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)).

## Files

| File | Use |
|---|---|
| [`model-sidecars/README.md`](../README.md) | The only entry point of the spec: the overview, the conventions, the section map (each section ID and its file) and the validation index. Start there. |
| `model-sidecars/format/`, `common/`, `pre/`, `post/` | The section files. They are the normative text of the spec. |
| [`model-sidecars/changelog.md`](../changelog.md) | The summary of changes, the table "Considered and deliberately not added", the `schema_version` history and the spec versions with the open target (the heading "Revisions"). |
| [`model-sidecars/examples/README.md`](../examples/README.md) | The reference examples. They are not upstream evidence. |
| [`model-sidecars/inventory.yaml`](../inventory.yaml) | The provenance of each reference example. |
| [`model-sidecars/templates/model-intake.md`](../templates/model-intake.md) | The template for phase 1. |
| [`model-sidecars/templates/change-proposal.md`](../templates/change-proposal.md) | The template for phase 2. |
| [`.agents/skills/author-sidecar/SKILL.md`](../../.agents/skills/author-sidecar/SKILL.md) | The skill `author-sidecar`: the steps of phase 1 and of the reference-implementation step. |
| [`.agents/skills/propose-sidecar-change/SKILL.md`](../../.agents/skills/propose-sidecar-change/SKILL.md) | The skill `propose-sidecar-change`: the steps of phase 2. |
| [`model-sidecars/model-addition-workflow/README.md`](README.md) | The entry point of this workflow. |
| [`exporter-guide/sidecars/README.md`](../../exporter-guide/sidecars/README.md) | The sidecar part of the draft exporter guide: the rules that only an exporter needs, the block for the exporter `AGENTS.md` and the steps that give the two commits. |
| `decisions/` of skellytracker | The root decision log of skellytracker. |
| [`model-sidecars/decisions/`](../decisions) | The decision log of the sidecar spec. |
| `skellytracker/` of skellytracker | The skellytracker package code. Read it for part 6 of a proposal. Do not import it. |

## The commit of the spec text

Write the `skellyspecs` commit of the spec text that you read in the header of the intake or the
proposal, in the field "skellyspecs commit of the spec text". Write the commit of the skellytracker
package that you ran in the field "skellytracker commit of the package"
([ADR-TS5F](../../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md)). Give
each commit as a full SHA. Do not use a text that is not on GitHub.

## Path bases

A path that starts with `model-sidecars/`, `tracker-pipelines/`, `exporter-guide/` or `tools/` names
a file in the `skellyspecs` repo. A path that starts with `skellytracker/` or `intakes/` names a file in
the skellytracker repo. A path
that starts with `plans/` names a file in your repo. skellytracker keeps its log in `decisions/`.
`skellyspecs` keeps the log of the sidecar spec in `model-sidecars/decisions/`. An exporter repo has `notes/decisions/`. Thus always write the
repo name with the ID of a decision entry: `skellytracker ADR-<ID>` or `<Repo> ADR-<ID>`, for
example `skellytracker ADR-0012`. Add a full-SHA permalink to an
entry of another repo when the entry is on the default branch of that repo. This workflow links
each skellytracker entry. In a file of the exporter, an ID without a repo name is a decision of that
exporter (skellytracker ADR-ESP4).

## Decision entries

The skellytracker decision entries are informative. They give the reasons and the evidence for the
rules. The spec is normative. Read the [Model addition workflow](README.md#model-addition-workflow)
before your first intake. When this workflow or a template cites another entry, read that entry if
its topic applies to your model.

## Section IDs

The spec is split into section files under `model-sidecars/`. The entry point is
[`model-sidecars/README.md`](../README.md). Its section map lists each section ID
and its file (skellytracker ADR-CN15).
The file `model-sidecars/sidecar-spec.md` is a frozen index. Do not start there. The section ID
is the `id` in the front matter of the section file, for example `pre.resize.letterbox`. Each validation rule has a rule ID in the form `V-<section-id>-<n>`,
for example `V-pre.resize.letterbox-1`. When this workflow names a spec heading, it also names the
section ID or the file that holds the heading.

## Vectors

A test vector is a small worked case for the algorithm of one section. The vectors of a section are
in `model-sidecars/vectors/<section ID>.yaml`. If that file does not
exist, the section has no vectors.

## Reference examples are not evidence

The reference examples of the spec
([`model-sidecars/examples/README.md`](../examples/README.md)) show complete sidecars.
[`model-sidecars/inventory.yaml`](../inventory.yaml) records the provenance of each
example. They are not upstream evidence. Do not copy a value from an example into the intake. After
you fill in every row, compare your values with the example of the same family, if one exists. Record
each difference in the intake.

## Links to the spec

In a tracked file outside `skellyspecs`, for example in an exporter, name the spec as
`model-sidecars/README.md` of the `skellyspecs` repo. That file is the entry point. You can
also name a section file under `model-sidecars/`, for example
`model-sidecars/pre/resize-letterbox.md`. Do not cite `model-sidecars/sidecar-spec.md`
(skellytracker ADR-CN15). Do not link to a
URL of a branch. A branch URL breaks when the branch moves or when someone deletes it. Do not link to
the spec with a relative path into a local `skellyspecs` checkout. That path does not resolve on
GitHub or in a different folder layout. It also points into a working tree that is often on a
feature branch. Name the spec in a code span: `model-sidecars/README.md` of the
`skellyspecs` repo.
