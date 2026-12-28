# Graph review template

Use this template in phase 2, step 3 ([Graph review](../features/graph-review.md)). Copy the part
under the line into `plans/graph-review-<family>.md` of your repo. Fill in one section for each
family. Replace each `<...>`. Write `none` in an empty cell.

---

```markdown
# Graph review: <family>

Exporter commit: <40 hex> · Date: <YYYY-MM-DD>
skellyspecs commit of the spec text: <40 hex> · skellytracker commit of the package: <40 hex>
Upstream: <library> <version>, commit <40 hex>
Export tool: <tool> <version>, opset <n>, IR version <n>

## Files read

| File | Size | Precision | Batch | SHA-256 | Command |
|---|---|---|---|---|---|
| <file name> | <size> | <fp32/fp16> | <1/2/3/6/dynamic> | <64 hex> | <command that read the graph> |

## Graph facts

| Fact | Value | Evidence (node or tensor names) |
|---|---|---|
| Input name, dtype, layout, dims | <...> | <...> |
| Outputs: name, dtype, shape | <...> | <...> |
| I/O dtype of fp16 | <...> | <...> |
| Preprocessing inside the graph | <none, or the nodes> | <...> |
| NMS or TopK tail, with thresholds and caps | <none, or the values> | <...> |
| Opset, the newest opset that the tool and ONNX Runtime support, and each opset tried with its nodes on the CPU EP | <...> | <...> |
| Nodes on the CPU EP, for each precision, GPU EP and batch form | <count and op types, or `to run`> | <...> |

## Findings

| ID | Finding | Evidence | Options | Effect of each option | Recommendation |
|---|---|---|---|---|---|
| F1 | <...> | <command, node names> | <no change; ...> | <measured value, or `to run`> | <option and reason> |

## Decisions of the user

| ID | Decision | Date | Decision entry |
|---|---|---|---|
| F1 | <option> | <YYYY-MM-DD> | <ID> |
```
