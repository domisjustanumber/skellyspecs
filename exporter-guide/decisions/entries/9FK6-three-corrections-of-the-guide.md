# 9FK6 — Three corrections of the exporter guide

**Status:** proposed, 2026-12-25 (skellyspecs session; findings of three exporter sessions).

## Decision

1. **`CERTIFY_REPO` stays.** [Kit values](../../scaffold/kit-values.md#skipped-units) no longer
   tells an exporter to delete the value `CERTIFY_REPO` of `kit.toml`. Its value is `skellyspecs`.
2. **ONNX Runtime in a second export environment.** The rule against an `onnxruntime*` dependency
   applies to the exporter environment: the environment that runs skellytracker, the parity
   comparisons and each check. A second export environment, with its own `pyproject.toml` and
   `uv.lock`, can hold each package that the upstream exporter needs, also `onnxruntime`. It makes
   only the ONNX files and the upstream reference values
   ([Environments](../../features/environment.md#environments)).
3. **The fit set of a score map.** [OpenMMLab](../../libraries/openmmlab.md) names the labelled
   set of the fit as the fit procedure does: a dataset of the landmark schema of the model, or a
   mapped dataset. It no longer names only `COCO_WholeBody`.

## Reason

1. The kit block `file-formats` of `AGENTS.md` uses `CERTIFY_REPO`, and an exporter keeps that
   block: it is in no group of the skipped units.
2. The upstream exporter of Ultralytics needs `onnxruntime` to make an ONNX file. The guide did
   not say whether its rule covers a second environment. The reason for the rule is that each
   check and each comparison runs on the ONNX Runtime of skellytracker. A package of an
   environment that runs no check does not change that. The user accepted this for
   Ultralytics-Exporter.
3. The fit procedure of the sidecar spec applies to each landmark schema
   ([ADR-741C](../../../model-sidecars/decisions/entries/741C-score-map-fit-generic-set.md),
   `proposed`). The guide still named one schema.

## Consequences

- An exporter that deleted `CERTIFY_REPO` puts the line back before its next `pull`.
- Item 2 changes no rule of the container of
  [ADR-07DC](07DC-export-environment-and-chain-from-the-first-test-run.md).

## Before acceptance

- The user must accept or refuse the three items.
- Item 3 follows ADR-741C. If the user refuses that entry, item 3 goes back.
