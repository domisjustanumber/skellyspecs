# 9FK6 — ONNX Runtime in a second export environment

**Status:** proposed, 2026-12-25 (skellyspecs session; finding of an exporter session).

## Decision

1. The rule against an `onnxruntime*` dependency applies to the exporter environment: the
   environment that runs skellytracker, the parity comparisons and each check.
2. A second export environment, with its own `pyproject.toml` and `uv.lock`, can hold each package
   that the upstream exporter needs, also `onnxruntime`. It makes only the ONNX files and the
   upstream reference values.
3. An export environment must not run an ONNX file for a value of a check, a comparison, a report
   or a bundle ([Environments](../../features/environment.md#environments)).
4. Each copy of the rule in the guide names the exporter environment: the project rules of the
   scaffold, "Run the skellytracker tools", "Role and limits", phase 1 and the acceptance table.

## Reason

- The upstream exporter of Ultralytics needs `onnxruntime` to make an ONNX file. The guide did
  not say whether its rule covers a second environment.
- The reason for the rule is that each check and each comparison runs on the ONNX Runtime of
  skellytracker. A package of an environment that runs no check does not change that. Item 3
  keeps that reason as a rule: a permission with no limit lets a second ONNX Runtime give a value.
- The user accepted the second environment for Ultralytics-Exporter.

## Consequences

- No rule changes for the container of
  [ADR-07DC](07DC-export-environment-and-chain-from-the-first-test-run.md).
- An upstream exporter can run its ONNX file in the export environment as a step of the export.
  No value of that run goes into a check, a comparison, a report or a bundle.

## Before acceptance

- The user must accept or refuse the change.
