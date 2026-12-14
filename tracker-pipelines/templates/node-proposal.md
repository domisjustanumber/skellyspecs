# Node proposal template

This template uses ASD-STE100 Simplified Technical English.

Open the issue of the change first. Then copy this file to `proposal.md` of a local draft, a `proposal`
bundle whose `sections` are only `node.<type>` sections. Fill in each part. Delete these instructions. The workflow is
"Pipeline contributions" in `tracker-pipelines/contributions.md`. "Submit a spec change" in
`model-sidecars/model-addition-workflow/submit-your-work.md` gives the PR.

A node change never changes model processing. A change of preprocessing, inference or decode is a
sidecar proposal. A node change that needs a sidecar change is two issues and two PRs that
link to each other.

## Header

| Field | Value |
|---|---|
| Title | One line |
| Slug | `<slug>` |
| Date | YYYY-MM-DD |
| Exporter repo | `<repo name>`, or `none` |
| Exporter commit | `<40 hex>`, or `none` |
| Sections | `node.<type>`, … |

## 1. Gap

The pipeline that needs the change, and why the current node types cannot express it. Give a
concrete pipeline file, or the part of one.

## 2. Spec change

### 2.1 Sections

Each changed or new section file in `tracker-pipelines/nodes/`.

### 2.2 Params and ports

The params of the node type, with the type, the range, the default, the description and `set_during_run` of
each param. The input ports and the output ports, with their port types. skellytracker makes the
node table from the reference model ("Pipeline Spec Rules" in `tracker-pipelines/AGENTS.md`). Give
the change of `tracker-pipelines/reference/pipeline_config.py` as text.

### 2.3 Behaviour

The new or changed items of the Behaviour heading, in the words of the section.

### 2.4 Validation rules

Each new or changed rule, with its rule ID `V-node.<type>-<n>`.

### 2.5 Changelog row

One row for the summary of changes of `tracker-pipelines/changelog.md`.

## 3. Reference implementation

A glue node with an algorithm: `reference/node_<type>.py`. A node with no algorithm: write `none`.

## 4. Vectors

`vectors/node.<type>.yaml`, with the cases of the change. Run `fill` of `tools/make_vectors.py`
before `pack --dry-run`. A node with no vectors: name the tests that skellytracker adds.

## 5. Evidence

The upstream behaviour that the node follows, for example a MediaPipe graph, with its source and its
version.

## 6. skellytracker implementation proposal

Where the node code goes in `core/pipelines/`, and the tests. From the 2.0.0 pre-release, give the
code as `skellytracker.patch`.

## 7. Pipeline impact

Each pipeline file in `tracker-pipelines/examples/` and in `core/model_zoo/pipelines/` that the change
makes invalid, and the edit of each one.

## 8. Alternatives considered

Each other option, and why you did not use it.
