# Graph review

Read this page in phase 2, steps 3 and 4. A graph change changes the graph that the intake
describes, so the review comes before the intake. You read each raw graph, you write what you find,
and the user decides each change.

## Rules

- The user decides each graph change. You propose. You do not change a graph without a decision
  entry that records the decision of the user.
- Read the graph of each raw export: each size, each precision and each batch that you exported: the
  verification batches, and `dynamic` when you exported it. The batch form that you publish is not
  chosen yet ([Export chain](export-chain.md#rules)). Read the graph with
  `onnx.load(path, load_external_data=False)` when you only need the structure.
- Record what
  [Mapping hints](../../model-sidecars/model-addition-workflow/mapping-hints.md#mapping-hints-for-phase-1)
  asks for in its parts "Graph" and "NMS inside the graph":
  - the input name, dtype, layout and dims, static or dynamic;
  - each output name, dtype and shape;
  - the I/O dtype of each precision;
  - normalization or other preprocessing inside the graph (Sub, Div or Mul near the input);
  - NMS or TopK near the outputs, with the IoU threshold, the score threshold and the row caps.
- skellytracker runs the NMS of a detector in NumPy on the host. The pipeline builds no NMS
  session (skellytracker ADR-8F6E). A graph
  that holds an NMS tail is a finding. Propose the option to end the graph before the NMS.
- The opset is a finding when you did not try each newer opset that your export tool and the ONNX
  Runtime of skellytracker both support, or when a newer one also leaves no node on the CPU EP
  ([Opset and GPU placement](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement)).
- A node of an fp32 file or an fp16 file on the CPU EP, when the session runs on `cuda` or `trt-rtx`,
  is an exporter defect
  ([ADR-CTZ9](../../decisions/entries/CTZ9-the-newest-opset-with-no-node-on-the-cpu-ep.md)).
  When you can run a GPU EP in phase 2, record it as a finding. Else write `to run`.
- Convert each b3 file to the batches 1, 2 and 6 with `model_batch_convert` of
  `skellytracker/core/detectors/generic/`, and run each result one time on the CPU EP. A failure is
  a finding ([Export chain](export-chain.md#rules)). The batch-conversion check of phase 2b still
  gives the verdict. This check finds a defect before the final files
  ([ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)).
- Do not change the math of the model, except by a change that the user approved. Do not add
  preprocessing to the graph. Do not add a decode to the graph, except a step of the exception
  "A decode step in the graph" ([Export chain](export-chain.md#rules)).

## Each finding

For each finding, write these items in the review:

1. **Evidence.** The command that you ran, and the node names or the tensor names.
2. **Options.** Each option, also "no change".
3. **Effect.** The effect of each option that phase 2 can measure: the output names and shapes, the
   maximum difference of the outputs on the same input tensor, the node count. An effect that needs
   an accuracy run (for example AP) is not measured in this guide. Write `to run` for it.
4. **Recommendation.** One option, with the reason.

## Procedure

1. Copy [the template](../scaffold/graph-review-template.md) to
   `plans/graph-review-<family>.md` in your repo.
2. Fill in one section for each family and one row for each finding.
3. **Stop.** Give the review to the user. Ask one question for each finding.
4. Record each decision of the user as a decision entry of your log, with the evidence of the
   finding. The review in `plans/` is not evidence: the entry holds the evidence.
5. Change the export chain for each approved change. Export again. Do the determinism check of
   [Export chain](export-chain.md#rules).
6. Read the new graph. Check that each approved change is in it and that no other change is in it.
   Count the nodes on the CPU EP again.

## Done when

- Each family has a review with a row for each finding.
- Each graph change has a decision entry with the decision of the user.
- The final graph has only the approved changes.
