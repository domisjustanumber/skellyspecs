# Acceptance

Use this page at the end of each phase. It is an index of the "Done when" items of the guide, by
phase. It states no rule: each row links the page that holds the item. Copy the table of a phase
into your progress file, and mark each row with the commit or the decision entry that shows it.

## Phase 1: bootstrap

| Item | Page |
|---|---|
| Gate 1 is true, the commit is on your branch, nothing is pushed | [Phase 1: bootstrap](../phases/phase-1-bootstrap.md#done-when) |
| Each kit question has an answer of the user, each placeholder has a value | [Kit values](../scaffold/kit-values.md#done-when) |
| `AGENTS.md` has the project rules and the block, and the log check passes | [Agent files and decision log](../features/agent-files-and-decision-log.md#done-when) |
| In the exporter environment: Python 3.13.18, exact pins, no `onnxruntime*` dependency | [Environment and source](../features/environment.md#done-when) |
| The folders and their boundaries | [Repository layout](repository-layout.md#done-when) |

## Phase 2: export

| Item | Page |
|---|---|
| The source of each family, the strict load, the graph decisions, the final files | [Phase 2: export](../phases/phase-2-export.md#done-when) |
| The verification batches, the determinism, the lineage record | [Export chain](../features/export-chain.md#done-when) |
| A review and a decision entry for each graph change | [Graph review](../features/graph-review.md#done-when) |
| OpenMMLab only: the trial record and the test run | [OpenMMLab test run](../libraries/openmmlab-test-run.md#done-when) |

## Phase 2: sidecar and hand-over

| Item | Page |
|---|---|
| The end gate and the final report | [Phase 2: sidecar and hand-over](../phases/phase-2-sidecar-and-hand-over.md#done-when) |
| The ONNX host, the reference files, no image and no ONNX file in a payload | [Sidecars, bundles and reference files](../features/sidecars.md#done-when) |
| The report has its parts and the state of each issue and PR | [Final report](final-report.md#done-when) |

The workflow and the skills have their own checks, for example the validation checklist and the
"Before you stop" list of a proposal. Do them as the skills say. This page does not list them.
