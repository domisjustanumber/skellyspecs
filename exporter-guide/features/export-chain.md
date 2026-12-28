# Export chain and lineage

Read this page in phase 2, steps 2 to 5. It gives the rules of the raw export, the files that each
family needs and the record of where each file comes from.

## Rules

- **The export chain.** For each size, the chain is: the strict load of the checkpoint, the raw
  export, each graph change that the user approved
  ([Graph review](graph-review.md)), the fp16 file, the batch files and the hashes. A downloaded
  file that the user approved takes the place of the raw export
  ([Source of a family](environment.md#source-of-a-family)).
- **No preprocessing in the graph or in the exporter.** Export the model from its input tensor to
  its raw outputs. The package of skellytracker does the preprocessing and the decode from the
  sidecar ([The ONNX host](sidecars.md#the-onnx-host)). A step of the upstream pipeline that the
  graph does is a row of the intake
  ([Mapping hints](../../model-sidecars/model-addition-workflow/mapping-hints.md#mapping-hints-for-phase-1)).
- **A decode step in the graph.** This is the one exception to the rule before. A step of the
  upstream decode can be in the graph when the sidecar spec has no field for it and the user
  approved it. Two such steps are known: a constant that divides the depth, and the decode of
  boxes and keypoints from a list of anchors
  ([Considered and deliberately not added](../../model-sidecars/changelog.md#considered-and-deliberately-not-added)).
  The step is a graph change of the [graph review](graph-review.md), with its decision entry and
  its row of the intake. Compare the output of the changed graph with the decode of the
  upstream on real inputs. Each constant of the step is a value with a negative control of the
  chain run
  ([A chain reference](../../model-sidecars/model-addition-workflow/parity.md#a-chain-reference)).
- **Opset.** Export at the newest opset that leaves no node on the CPU EP on `cuda` and on
  `trt-rtx`, for each fp32 file and each fp16 file. Start at the newest opset that your export tool
  and the ONNX Runtime of skellytracker both support. When a node is on the CPU EP, try the older
  opsets before you change the graph. When each opset leaves a node, record it as a finding of the
  graph review. Write each opset that you tried and its count in the intake
  ([Opset and GPU placement](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement)).
- **Batches.** Export each size and each precision at the verification batches 1, 2, 3 and 6, with
  the same commit and the same settings. Only the batch changes. b6 is for the check only: you never
  publish it
  ([Workflow phase 1](../../model-sidecars/model-addition-workflow/phase-1-intake.md#phase-1-can-the-current-spec-describe-the-model),
  step 1b). Add the `dynamic` export if you plan to publish it.
- **Published files.**
  [Publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)
  gives the batch form that you publish: b3 is the goal, b1 and `dynamic` are the fallbacks. Do not
  choose the form before the batch-conversion check gives its verdict.
- **fp16.** Use the precision export of the upstream library when it has one. Use a converter of
  your own only when the method of the library is too old for the current toolchain (for example the
  `mmdeploy` route of OpenMMLab), or when the library has no such method
  ([ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)).
  Record the method, its tool, its version and its settings. The first test run used
  onnxconverter-common 1.16.0, `convert_float_to_float16(keep_io_types=True)`, and then removed
  `value_info` from the graph. The sidecar gives the I/O dtype of each precision in `input.dtype`
  and `outputs[].dtype`.
- **A defect of a conversion.** A converted file that ONNX Runtime refuses, or that fails a batch
  conversion, is a finding of the [graph review](graph-review.md). Fix it first in the source graph,
  for example with a constant buffer in place of a calculated constant. Do not repair the converted
  file. A step that the converter needs in each run, for example the removal of `value_info`, is a
  setting of the chain, with its decision entry.
- **Batch conversion.** The profile `static-batch-v1` changes only the int64 shape vectors of a b3
  file. These fail it: a float constant with the batch size in its shape (for example from
  `zeros_like`, `ones_like` or `full_like` of a batch tensor: use a scalar), and `value_info` with
  shape vectors (the fp16 converter of the first test run writes it).
- **One class of a multi-class head.** When the family is one class of a multi-class head, for
  example `person` of an 80-class YOLOX head, the user decides the score rule of that class. Give
  the options in the graph review.
- **Names.** Name each file `{model_id}-{size}_b{batch}_{precision}.onnx`, or
  `{model_id}-{size}_{precision}.onnx` for `dynamic`
  ([File extension and naming](../../model-sidecars/format/file-layout.md#file-extension-and-naming)).
  Put each published file in the folder of its sidecar under the export root
  ([Path](../../model-sidecars/model-addition-workflow/sidecar-files.md#path)).
- **Determinism.** Export each file two times, from a clean scratch folder, and compare the
  SHA-256. They must be equal. If they differ, find the cause (for example a time stamp, a random
  value or a file path in the graph) and remove it. If you cannot remove it, record it in a decision
  entry and tell the user. The sidecar holds the SHA-256 of each artifact, so a new export gives a
  new sidecar.
- **Export-only runs.** An export run reads no dataset and writes no report. Write the files of a
  trial run in a scratch folder (for example `temp/`), not in the export root.

## Lineage

Record these values for each ONNX file, in a file that your writer code reads and that git tracks,
for example a JSON file beside the sidecar:

| Value | Example |
|---|---|
| Family, size, precision, batch | `yolox-person`, `m`, `fp32`, `3` |
| Upstream library, version and commit | the 40-character SHA and the tag |
| Config path and checkpoint URL, with the SHA-256 of the checkpoint | from the metafile |
| Export tool and its version, the opset, the IR version | as the file holds them |
| Each graph change, with its decision entry | the entry ID of your log |
| The fp16 conversion, with its tool, version and settings | only for `fp16` |
| The SHA-256 and the size in bytes of the file | from the bytes on disk |
| `published` | `null` until the verdict of the batch-conversion check of phase 2b. Phase 2b sets `true` or `false` from the bullet on batch artifacts at the end of [Publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing) |

- The fields file of a bundle takes its `external` list from this record
  ([Manifest](../../model-sidecars/model-addition-workflow/hand-over.md#manifest)). Its paths start
  at the skellytracker root, for example `../../<Exporter>/exports/<file>.onnx`.
- The commit of the exporter that made the files goes in `source_commit` of the fields file.
- The lineage record is not evidence by itself. The committed code that made the file is the
  evidence.

## Done when

- Each size and precision has the verification batches 1, 2, 3 and 6, unless a fallback form or
  `no_static_reason` applies.
- Two exports of each file gave the same SHA-256.
- Each ONNX file has its lineage record, and the record names each graph change by its entry.
- No ONNX file is in git or in a payload.
