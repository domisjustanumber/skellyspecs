# ZDT1 — Spec change: the host chooses the precision of an `onnx_model` node with no `precision`

**Status:** absorbed into [`onnx_model.md#fields`](../../nodes/onnx_model.md#fields), [`timing.md#fields`](../../timing.md#fields), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: item 1; a session chose items 2 to 5). On 2026-12-26 the user accepted items 2 to 5 (user: "Otherwise yes to R1-6", to the question "R1 - How we check that an fp16 file is good enough. You set the limits. The sessions chose how the comparison is counted, and two further rules: an fp16 file fails if it gives unusable numbers for any input that works in fp32, and only results on CUDA, TensorRT and Core ML can fail a file. DirectML results are only recorded, because they depend too much on the graphics card. Do you accept that?"; the question lists items 2 to 5 of this entry; PR: pending).

## Decision

- Section: `node.onnx_model`, the param `precision`
  ([Fields](../../nodes/onnx_model.md#fields)).

1. The user answered "66, yes." to this question: "Should DirectML use fp32 by default? It lets
   YOLO26 start and gave correct results on the RTX 3070, but it's slower and doesn't fix Intel.
   The YOLO26 files stay as they are." Thus a host can take `fp32` for a node with no
   `precision` on a GPU EP.
2. To confirm: when `precision` is empty, the host chooses. The node uses `fp32` on the CPU EP,
   and when the size has no `fp16` artifact. On a GPU EP it uses `fp16`. The exception is an EP
   or a GPU where the host knows a fault of `fp16`: there it uses `fp32`. The spec names no EP
   and no GPU.
3. To confirm: a file that needs one precision gives `precision`. The host then uses that
   precision, also where it knows a fault.
4. To confirm: the version of the pipeline files stays `2.0.0-alpha.3`.
5. To confirm: `precision` of a node item of the timing header
   ([Timing](../../timing.md#fields)) is the precision of the artifact that the node used, also
   when the host chose it. skellytracker writes this value.

## Reason

- The text said `fp16` on each GPU EP. One host already uses `fp32` on one family of GPUs with
  one EP (skellytracker ADR-3KHA), and item 1 adds a second EP. A rule that lists each case in
  the spec needs a spec change for each new fault of a driver.
- Item 3: the param `precision` is the way of a file to fix the artifact. A host that changes a
  given precision makes two runs of one file different with no sign in the file.
- Item 4: the rule changes the meaning of a file of the released state, so it needs a new
  version
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 1). The branch already increased the pipeline files from `2.0.0-alpha.2` to
  `2.0.0-alpha.3` for its changes, and no program release wrote `2.0.0-alpha.3` (items 3 and 4
  of that entry). The pipeline spec has no version of a node type.

## Consequences

- The same file can run with `fp16` on one computer and with `fp32` on another. The
  `pipeline_sha256` is the same.
- A host records which faults it knows. The spec does not check that list.
- A file with `precision: fp16` on an EP with a known fault can fail to start. The file asked
  for it.

## Alternatives rejected

- A list of the EPs and the GPUs in the spec: each new fault needs a spec change.
- `fp32` as the default on each EP: it is slower on each GPU that has no fault.
- A third value of `precision` for "the host chooses": the empty param already has this
  meaning.

## Open work

- The user confirms items 2 to 5
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
