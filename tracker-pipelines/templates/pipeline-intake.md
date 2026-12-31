# Pipeline intake template

This template uses ASD-STE100 Simplified Technical English.

Copy this file to `pipeline.md` of a local draft, a `pipeline` bundle. Give its content in the PR text. Fill in each part. Delete
these instructions. The workflow is "Pipeline contributions" in `tracker-pipelines/contributions.md`.
"Pipeline bundles" in `model-sidecars/model-addition-workflow/hand-over.md` gives the rules of the file.

## Header

| Field | Value |
|---|---|
| Pipeline | `<pipeline_id>@<source.name>` |
| Exporter repo | `<repo name>` |
| Exporter commit | `<40 hex>` of the pipeline file |
| Spec version | the `schema_version` of the pipeline file |
| Date | YYYY-MM-DD |

## 1. Purpose

One or two sentences: what the pipeline finds, and for which use.

Name each key of the `outputs` block of the file: `wholebody`, `holistic`, `hands` or `boxes`, with its port.
A file has one key or more, and no other key (skellytracker ADR-9HTX).

## 2. Models

One row for each `onnx_model` node.

| Node `id` | `key` | `sidecar_sha256` | `size` | State of the sidecar |
|---|---|---|---|---|
| `<id>` | `<model_id>@<source.name>` | `<64 hex>` | `<size>` | landed, or its model PR |

## 3. Node types

List each node type that the pipeline uses. This is the manifest `sections`. Name each node change that
the pipeline needs, with its issue or its PR.

## 4. Reference run

Optional. Give the input, the command and the files of `run/`. Write `none` when you give no
reference run. After stage 1.10 of the skellytracker implementation plan, a run gate compares the
skellytracker run with `run/`.

## 5. Comparison with an upstream program

Optional. Write `none` when the models of the pipeline have no chain reference
([Compare a pipeline with an upstream program](../contributions.md#compare-a-pipeline-with-an-upstream-program)).

| Item | Value |
|---|---|
| The upstream program, its version and its mode in each part | |
| The stepwise run: the port of each final output of the model chain, and how the script puts that output of the upstream program into its form (row order, point names), or `no @prev input`. For a final output with no part `stepwise`: the value that the upstream program does not give, and each `@prev` input whose value comes from its port and gets the output of the pipeline | |
| Each `@prev` input, with the nodes of the package that make its value from that port | |
| The free run, a measurement: the quantities of each final output, or `not done`. A final output with no part `stepwise` needs its quantities | |

The intake of each model holds the final outputs, the parts, the limits, the measured quantities,
the copy checks, the same-frame check and the negative controls of the chain run.

## 6. Notes and questions to the maintainer

Each question about a rule. Cite the rule by its heading and its file.
