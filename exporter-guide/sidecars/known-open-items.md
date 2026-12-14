# Known open items for the exporter overhaul

Read this file in step 4 of [Phase 1: bootstrap](../phases/phase-1-bootstrap.md), when you set the
scope of your exporter. Each item below is true on 2026-11-23. When an item closes, a session of
`skellyspecs` removes it.

## Items that an existing exporter owes

Each item names a reference implementation or a reference example that an existing exporter owes.
The code that the items name is on the old branches of these exporters. A rebuild on a new empty
branch does not read that code. From the 2.0.0 pre-release, the exporter host code retires, and the
items that name a reference implementation end
(skellytracker ADR-6J8E item 1).
The items that name a reference example stay.

| Exporter | Item |
|---|---|
| OpenMMLab-Exporter | Its old code implements these sections on its host side: the `letterbox` resize and the normalization (`onnx_runtime/preprocess.py`: `letterbox`, `make_normalizer`), `selection: nms` with the letterbox unprojection and the box clamp (`onnx_runtime/decode_nms.py`: `NmsDecoder`), and the `fit` resize (`notes/decisions/scripts/rtmo_sidecar_probe.py`: `fit_resize`, the parity probe of OpenMMLab-Exporter 0020). The `letterbox` resize, the normalization and `selection: nms` now have reference modules in `model-sidecars/reference/` (`pre_resize_letterbox.py`, `pre_normalize.py`, `post_object_selection_nms.py`). Only the `fit` resize has no reference implementation. Until the 2.0.0 pre-release, the [reference-implementation step](../../model-sidecars/model-addition-workflow/reference-implementations.md#reference-implementations) for it stays open. |
| Roboflow-Exporter | Its old code implements `selection: top_k` on its host side (`onnx_runtime/convert_rf_detr_coco.py`: `_select_topk_multiclass`), and the `stretch` resize (`onnx_runtime/preprocess.py`: `preprocess_to_nchw`). No reference implementation exists for these sections. Until the 2.0.0 pre-release, the reference-implementation step stays open for each. |
| Roboflow-Exporter | The spec has no RF-DETR example. The `stretch`, `top_k` and `class_logits` rules have no example. The overhauled Roboflow-Exporter provides that example through the procedure "How to provide or replace an example" in [Reference examples](../../model-sidecars/model-addition-workflow/reference-examples.md#how-to-provide-or-replace-an-example). |
| Ultralytics-Exporter | It writes `schema_version` `v2024.09.1019` (`yolo_sidecar.py`: `SCHEMA_VERSION`). The spec has no YOLO26 [reference example](../../model-sidecars/examples/README.md): a user ruling removed them and gives them no rebuild (skellytracker ADR-YS4C). |

## Open items of this guide

Each item below is a fact that a rebuilt exporter meets today. The page in the last column tells
what to do.

| Item | What to do |
|---|---|
| The skellytracker 2.0.0 pre-release is not published (stage 1.11 of the implementation plan is not started). | Install the package from GitHub at one commit ([Run the skellytracker tools](README.md#run-the-skellytracker-tools)). The rules with the marker "From the 2.0.0 pre-release" do not apply yet. |
| The workflow text `reading-the-spec.md` ("Path bases") says that an exporter repo has `notes/decisions/`. A rebuilt exporter has the decision log of the bootstrap kit, in `decisions/`. | Write the repo name with each entry ID, as "Path bases" says. The folder name does not change the citation form. |
| The hand-over commands `list`, `fill`, `pack` and `batch` need a local folder of `skellyspecs` and of skellytracker, and `pack` writes in `intakes/` of skellytracker. An intake with GitHub issues and PRs will replace them ([open work](../../decisions/open-work.md)). | **Stop** before your first hand-over command. Ask the user for the folders `<skellyspecs>` and `<skellytracker>`, or whether the GitHub intake is ready. |
| The bootstrap kit is on the branch `dom/agents-and-adr-kit` of domisjustanumber/project. freemocap/project does not have it, and it has no release tag. So `tools/kit_sync.py pull` with its default `url`, or with no commit, stops. | Set `url` in `[sync]` of `kit.toml`. Ask the user for the kit commit, and give it in each pull. Record the commit in your decision log ([Phase 1: bootstrap](../phases/phase-1-bootstrap.md)). |
| The skill `author-sidecar` names no `parity/` output in its table "Outputs". | Write `parity/` as [Reference files](../features/sidecars.md#reference-files) says. |
| No tool runs the gate on the reference files (`parity/`). | The skellytracker session runs the gate on a developer system. Write the files as [Reference files](../features/sidecars.md#reference-files) says. |
| No route exports the OpenMMLab models on Python 3.13. The first test run used a container with the old stack ([ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md)). | Do the trial of the [OpenMMLab test run](../libraries/openmmlab-test-run.md) first. |
