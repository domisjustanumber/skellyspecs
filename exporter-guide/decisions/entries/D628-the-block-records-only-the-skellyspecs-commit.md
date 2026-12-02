# D628 — The block for the exporter `AGENTS.md` records only the skellyspecs commit

**Status:** accepted, 2026-12-02 (user: agreed to the two fields in the records of a run, and to the one commit in the block).

## Decision

1. The source line of
   [The block for the exporter `AGENTS.md`](../../sidecars/README.md#the-block-for-the-exporter-agentsmd)
   records one commit: the `skellyspecs` commit of the block text. It has no field for the
   skellytracker commit.
2. This replaces one part of item 3 of
   [ADR-TS5F](../../../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md): "and the
   block for the exporter `AGENTS.md`". Each other rule of that entry stays.
3. The final report, the entry of the end gate, the progress file and the graph review template of
   the guide give the two commits, with the names of that entry.

## Reason

- The source line tells which version of the block text the exporter copied. The block text is
  only in `skellyspecs`.
- The skellytracker commit changes each time the checkout moves. With that commit in the block,
  the exporter must change its `AGENTS.md` each time, and the block text did not change.
- The block has 1,950 of its 2,000 characters.
- A record of a run used one version of the spec text and one version of the package. It gives
  both.
