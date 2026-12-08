# MHY1 — Phases 1 and 2 of the exporter guide leave draft

**Status:** accepted, 2026-12-08 (user: "agree to all", to the question that the guide leaves draft after the batch of the first test run).

## Decision

1. Phases 1 and 2 of the [exporter guide](../../exporter-guide/README.md) are not a draft. Phase 3
   is not written.
2. The first test run, the rebuild of OpenMMLab-Exporter, counts as the test of the guide. The
   rebuild session read old entries and old research of its repository. The rules of
   [A rebuild](../../exporter-guide/phases/phase-1-bootstrap.md#a-rebuild) now permit that use
   ([ADR-2RP9](../../exporter-guide/decisions/entries/2RP9-a-rebuild.md)).
3. Two items of the end gate are waivers of the user. They wait for the skellytracker 2.0.0
   pre-release: the gate on the reference files `parity/`, and the fp16 runs on the GPU EPs. They
   are in [open-work.md](../open-work.md).
4. The README of the repository, the root `AGENTS.md`, the `AGENTS.md` and the README of the guide,
   and the sidecar part of the guide no longer call phases 1 and 2 a draft.

## Reason

- [ADR-NRH7](NRH7-import-of-the-exporter-guide.md) kept the guide a draft until an exporter rebuild
  passed with it. The rebuild passed the end gate on 2026-12-08: `model-yolox-person` v6 and
  `model-rtmw-wholebody133` v8 of `openmmlab-exporter` are `landed`, with no finding and the verdict
  `describes`.
- The rebuild reported 26 gaps of the guide. Each gap has a change in the same batch, or an item in
  the open work: the guide entries ADR-07DC, ADR-2RP9, ADR-Z9SG and ADR-7JSR of the
  [guide log](../../exporter-guide/decisions/README.md), and the entries ADR-MJ9R and ADR-2QFX of
  the [sidecar log](../../model-sidecars/decisions/README.md).

## Evidence

- Landing commits: `skellyspecs` c6cc931 and cefb705 (the examples of v6 and v8).
- OpenMMLab-Exporter, branch `v2`, source commit 1b7069f: the parity gates pass in fp32 and fp16
  (OpenMMLab-Exporter ADR-0XHV).

## Open work

See [open-work.md](../open-work.md).
