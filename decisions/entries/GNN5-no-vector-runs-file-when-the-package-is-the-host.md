# GNN5 — No `vector-runs.yaml` when the skellytracker package is the ONNX host

**Status:** accepted, 2026-12-02 (user: agreed to the rule before the rebuild of OpenMMLab-Exporter).

## Decision

1. A contributor whose ONNX host is the skellytracker package writes no `vector-runs.yaml`. It
   skips the vector run of step 5 of
   [Phase 1](../../model-sidecars/model-addition-workflow/phase-1-intake.md#phase-1-can-the-current-spec-describe-the-model)
   and step 9 of the skill `author-sidecar`.
2. Its `model` bundle does not close the Gate item `vectors` of a section
   ([Payload](../../model-sidecars/model-addition-workflow/hand-over.md#payload)).
3. The header of its intake names the package commit, in the field "skellytracker commit of the
   package" ([ADR-TS5F](TS5F-two-commit-fields-skellyspecs-and-skellytracker.md)).
4. A contributor with host code of its own writes the file, as before.

## Reason

- `vector-runs.yaml` reports that the host code of the contributor passes the numeric vector cases
  of the spec. Each run names `function: <file>::<function>` in the repository of the contributor,
  and `commit` is a commit of that repository.
- An exporter that is built with the exporter guide has no host code: the package of skellytracker
  does the preprocessing and the decode. It has no function and no commit to write.
- The workflow did not say what such an exporter writes. The guide told the agent to stop and ask.

## Evidence

- `tools/intake_bundle.py`: a `model` bundle requires only `intake.md`. `verify` and `pack` check
  `vector-runs.yaml` only when the manifest lists it.

## Alternatives rejected

- **Run the vector cases against functions of the package.** That tests skellytracker from the
  exporter, and the keys `exporter` and `commit` of the file then mean a different repository.
  The tests of the package are the place for that run.
- **Write each section as `function: none`, `result: no vectors`.** That value says that the
  section has no vector file. It is false for a section with vectors.
