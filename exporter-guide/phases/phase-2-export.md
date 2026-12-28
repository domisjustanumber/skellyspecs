# Phase 2: export

Do this phase after [gate 1](phase-1-bootstrap.md#gate-1). It sets up the upstream library, makes
the raw exports, gets the decisions of the user on the graph changes and makes the final ONNX files
of each family. It writes no sidecar yet.

Inputs: the scope entry of phase 1, the upstream library, the checkpoints.

Outputs: the final ONNX files of each family in the export root, a lineage record for each file,
and a decision entry for each source and each graph change.

For a family of OpenMMLab, read [OpenMMLab](../libraries/openmmlab.md) first. For a rebuild of an
OpenMMLab exporter, do the trial of the [test run](../libraries/openmmlab-test-run.md) before
step 1.

## Steps

1. **Source and environment.** For each family, do
   [Source of a family](../features/environment.md#source-of-a-family). Make the export environment
   ([Environments](../features/environment.md#environments)).
   - **Stop** when the upstream library does not run on Python 3.13 and you find no other route.
     A container needs the approval of the user ([Environment](../features/environment.md#rules)).
   - **Stop** when no upstream call gives the reference output of the model.
   - On a system with an NVIDIA GPU, run `skellytracker-eps status`. Install each EP pack that is
     not ready: `skellytracker-eps install cuda` and `skellytracker-eps install trt-rtx`. The graph
     review uses them for the GPU placement finding
     ([Graph review](../features/graph-review.md#rules)).
   - Record the source of each family and the environments as decision entries.
2. **Raw export.** Write the export code in the adapter of each family
   ([Repository layout](../guide/repository-layout.md#folders)). Export each size and each precision
   at the verification batches 1, 2, 3 and 6, at the newest opset that leaves no node on the CPU EP
   ([Export chain](../features/export-chain.md#rules)). Find that opset with one size at batch 3
   first, then confirm it on each file. Write the files in a scratch folder. Do not
   change the graph yet.
3. **Graph review.** Do steps 1 and 2 of the
   [graph review procedure](../features/graph-review.md#procedure) for each family.
4. **Graph decisions.** Do steps 3 to 6 of the
   [graph review procedure](../features/graph-review.md#procedure).
   - **Stop.** Give the review to the user. The user decides each finding.
   - Continue with a family only after the user decided each finding of that family. Another family
     can continue.
5. **Final files.** Run the export chain for each family into the export root, with the approved
   changes. Do the determinism check. Write the lineage record of each file
   ([Lineage](../features/export-chain.md#lineage)). Commit the export code and the lineage
   records. Do not commit an ONNX file.
6. **Report.** Write the [final report](../guide/final-report.md) of this phase.

## Done when

- Each family has its source entry and a strict load of each checkpoint passed.
- The user decided each finding of the graph review, and each graph change has its entry.
- Each size and precision has its final files at the verification batches, with equal SHA-256 in
  two exports, and a lineage record.
- The export code is committed. No ONNX file is in git.
