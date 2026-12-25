# FR38 — `CERTIFY_REPO` stays in an exporter

**Status:** proposed, 2026-12-25 (skellyspecs session; finding of an exporter session).

## Decision

[Kit values](../../scaffold/kit-values.md#skipped-units) no longer tells an exporter to delete the
value `CERTIFY_REPO` of `kit.toml`. Its value is `skellyspecs`.

## Reason

The kit block `file-formats` of `AGENTS.md` uses `CERTIFY_REPO`, and an exporter keeps that block:
it is in no group of the skipped units.

## Consequences

- An exporter that deleted `CERTIFY_REPO` puts the line back before its next `pull`.

## Before acceptance

- The user must accept or refuse the change.
