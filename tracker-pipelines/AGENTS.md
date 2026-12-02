# Pipeline Spec Rules

These rules apply to work on the pipeline spec: the pipeline config format, its
node types, its examples and its reference implementations
(skellytracker ADR-3SF2).
The root [`AGENTS.md`](../AGENTS.md) also applies.
The decision log of the pipeline spec is in [`decisions/`](decisions/README.md). Read it with the
root log.

- The pipeline spec is a draft. The decisions of the design are in the root log of skellytracker:
  start at skellytracker ADR-7NY2.
- The files of this folder are normative. The folder `reference/` holds the reference modules of
  the spec. The spec tools are in the root `tools/`. Run `uv run --group specs pytest tools/tests`
  for their tests.
- The pipeline spec never defines model processing. Preprocessing, inference and postprocessing of a
  model are in the [sidecar spec](../model-sidecars/README.md). A change of model processing is a
  sidecar proposal.
- The pipeline spec links to a sidecar definition. It must not restate it
  (skellytracker ADR-88WQ item 7).
- The Pydantic reference model in `reference/` is the source of the JSON Schema and of the node
  tables. Do not edit the schema or a node table by hand. Run the tool that makes them.
- Each node type has one params model with a type, a range, a default, a description and `set_during_run`
  for each param, and its ports.
- The glue nodes are a closed set. A pipeline file runs no user code
  (skellytracker ADR-AD33). A new node type is a
  spec change.
- A pipeline file or a node change comes through [Pipeline contributions](contributions.md). The
  skill [`change-pipeline-spec`](../.claude/skills/change-pipeline-spec/SKILL.md) lands it
  (skellytracker ADR-271H).
- An entry whose files are all in `tracker-pipelines/` goes in [`decisions/`](decisions/README.md). An
  entry with files in another module goes in the [root log](../decisions/README.md).
