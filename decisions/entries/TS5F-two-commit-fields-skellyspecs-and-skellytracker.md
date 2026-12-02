# TS5F — Two commit fields: skellyspecs and skellytracker

**Status:** accepted, 2026-12-02 (user).

## Decision

1. An exporter writes two commits, in two fields:
   - "skellyspecs commit of the spec text": the commit of the `skellyspecs` checkout that it read.
   - "skellytracker commit of the package": the commit of the skellytracker checkout whose package
     and tools it ran. The value is `none` when it ran no skellytracker tool.
2. The header of [`model-intake.md`](../../model-sidecars/templates/model-intake.md) and of
   [`change-proposal.md`](../../model-sidecars/templates/change-proposal.md) has the two fields.
   The field "skellytracker folder that you read" becomes "skellyspecs folder that you read".
   [The commit of the spec text](../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-commit-of-the-spec-text)
   names them.
3. The final report, the end gate, the graph review template and the block for the exporter
   `AGENTS.md` of the exporter guide get the same two fields, with the same names.
4. No manifest key changes. `spec_commit` of a manifest is the `skellyspecs` commit, and
   `source_commit` is the exporter commit. No tool reads a header field.
5. The field "skellytracker commit" of `report.json` of the batch conversion check keeps its
   name: it is the commit of the package that ran the check.

## Reason

The spec text is in this repository, and the package is in skellytracker
([ADR-71ZK](71ZK-step-split-between-skellyspecs-and-skellytracker.md)). One field with the name
"skellytracker commit" then held the `skellyspecs` commit. A reader of an intake could not tell
which package checked the sidecar. The user decided the two fields before the first test run of
the guide, the rebuild of OpenMMLab-Exporter.

## Evidence

`tools/intake_bundle.py` checks the manifest keys `source_commit` and `spec_commit` only. A search
of `tools/` on 2026-12-02 found no read of a header field with a commit.

## Open work

[open-work.md](../open-work.md)
