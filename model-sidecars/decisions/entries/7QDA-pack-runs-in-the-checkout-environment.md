# 7QDA — `pack` runs in the environment of the `skellyspecs` checkout

**Status:** accepted, 2026-12-08 (user).

## Decision

1. A contributor runs `pack` of `tools/intake_bundle.py` with
   `uv run --project ../freemocap/skellyspecs --group specs --no-sync`, as `pack --dry-run`.
2. The command line is in
   [Pack a version](../../model-addition-workflow/hand-over.md#pack-a-version). The exporter
   guide copies it.

## Reason

- `pack --dry-run` runs `verify`, so it already needs the environment of the checkout. The real
  `pack` ran with the Python of the exporter. One step of the hand-over then needed two
  environments.
- The first test run of the exporter guide recorded the difference as an open item of
  [exporter-guide/decisions/open-work.md](../../../exporter-guide/decisions/open-work.md).

## Alternatives rejected

- **Keep two environments.** `pack` uses only the standard library, so the Python of the
  exporter can run it. But the contributor needs the checkout environment for the dry run in any
  case.
