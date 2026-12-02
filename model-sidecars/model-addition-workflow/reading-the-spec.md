# Read the spec

Read the sidecar spec, the templates and the skills in a `skellyspecs` checkout. Read them only. In
an exporter repo, first do the checkout steps of
`../freemocap/skellyspecs/exporter-guide/sidecars/where-to-read.md`.

## The branch

Read the spec on the branch `main` of the `skellyspecs` repository. That branch has the newest
spec work. skellytracker has no copy of the spec. In a local checkout, examine the branch with
`git -C <checkout> branch --show-current`. If it gives a different branch, do not use that text.
Tell the user or the maintainers the name of the branch. The skellytracker checkout holds
`intakes/` and the package. It must be on the branch `dom/sidecars-pipelines-jpegs` until its
upstream PR merges. Then its branch is `development` ([ADR-71ZK](../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)).

## Files

| File | Use |
|---|---|
| `../freemocap/skellyspecs/model-sidecars/README.md` | The only entry point of the spec: the overview, the conventions, the section map (each section ID and its file) and the validation index. Start there. |
| `../freemocap/skellyspecs/model-sidecars/format/`, `common/`, `pre/`, `post/` | The section files. They are the normative text of the spec. |
| `../freemocap/skellyspecs/model-sidecars/changelog.md` | The summary of changes, the table "Considered and deliberately not added", the `schema_version` history and the spec versions with the open target (the heading "Revisions"). |
| `../freemocap/skellyspecs/model-sidecars/examples/README.md` | The reference examples. They are not upstream evidence. |
| `../freemocap/skellyspecs/model-sidecars/inventory.yaml` | The provenance of each reference example. |
| `../freemocap/skellyspecs/model-sidecars/templates/model-intake.md` | The template for phase 1. |
| `../freemocap/skellyspecs/model-sidecars/templates/change-proposal.md` | The template for phase 2. |
| `../freemocap/skellyspecs/.claude/skills/author-sidecar/SKILL.md` | The skill `author-sidecar`: the steps of phase 1 and of the reference-implementation step. |
| `../freemocap/skellyspecs/.claude/skills/propose-sidecar-change/SKILL.md` | The skill `propose-sidecar-change`: the steps of phase 2. |
| `../freemocap/skellyspecs/model-sidecars/model-addition-workflow/README.md` | The entry point of this workflow. |
| `../freemocap/skellyspecs/exporter-guide/sidecars/README.md` | The sidecar part of the draft exporter guide: the rules that only an exporter needs, the block for the exporter `AGENTS.md` and the checkout steps. |
| `../freemocap/skellytracker/decisions/` | The root decision log of skellytracker. |
| `../freemocap/skellyspecs/model-sidecars/decisions/` | The decision log of the sidecar spec. |
| `../freemocap/skellytracker/skellytracker/` | The skellytracker package code. Read it for part 6 of a proposal. Do not import it. |

## The commit of the spec text

Write the `skellyspecs` commit of the spec text that you read in the header of the intake or the
proposal, in the field "skellyspecs commit of the spec text". Write the commit of your
skellytracker checkout in the field "skellytracker commit of the package"
([ADR-TS5F](../../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md)). Get a
commit with `git -C <checkout> rev-parse HEAD`. `<checkout>` is the folder of your
`skellyspecs` checkout, for example `../freemocap/skellyspecs`. Then run
`git -C <checkout> status --porcelain`. If it lists a file that you read, write
`+ uncommitted changes` after the commit.

## Path bases

A path that starts with `model-sidecars/`, `tracker-pipelines/`, `exporter-guide/` or `tools/` names
a file in the `skellyspecs` repo. Read it in your `skellyspecs` checkout, for example
`../freemocap/skellyspecs/`. A path that starts with `skellytracker/` or `intakes/` names a file in
the skellytracker repo. Read it in your skellytracker checkout, for example
`../freemocap/skellytracker/`. A path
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
`../freemocap/skellyspecs/model-sidecars/README.md`. Its section map lists each section ID
and its file (skellytracker ADR-CN15).
The file `model-sidecars/sidecar-spec.md` is a frozen index. Do not start there. The section ID
is the `id` in the front matter of the section file, for example `pre.resize.letterbox`. Each validation rule has a rule ID in the form `V-<section-id>-<n>`,
for example `V-pre.resize.letterbox-1`. When this workflow names a spec heading, it also names the
section ID or the file that holds the heading.

## Vectors

A test vector is a small worked case for the algorithm of one section. The vectors of a section are
in `../freemocap/skellyspecs/model-sidecars/vectors/<section ID>.yaml`. If that file does not
exist, the section has no vectors.

## Reference examples are not evidence

The reference examples of the spec
(`../freemocap/skellyspecs/model-sidecars/examples/README.md`) show complete sidecars.
`../freemocap/skellyspecs/model-sidecars/inventory.yaml` records the provenance of each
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
