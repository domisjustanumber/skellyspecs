# FY1A — Track `uv.lock`, and check CI after each push

**Status:** accepted, 2026-12-08 (user: yes to the guide text of gap 27 of the first test run).

## Decision

1. An exporter tracks `uv.lock` ([Steps](../../phases/phase-1-bootstrap.md#steps), step 7).
2. After each push, the agent checks the CI runs of the pushed commit and waits until each run ends.
   A failed run is a stop point ([Stop points](../../guide/role-and-limits.md#stop-points)).
3. Gate 1 stays a local gate. Phase 1 pushes nothing.

## Reason

- The guide requires skellytracker as a path source until the 2.0.0 pre-release. The kit CI step
  `uv sync --only-group dev` then fails on the runner, which has no `../freemocap/skellytracker`:
  "Failed to generate package metadata for skellytracker". Each doc-checks run of the
  OpenMMLab-Exporter rebuild failed from its first push (2026-12-03) to 2026-12-08. Local runs
  passed, and no step of the guide checked CI.
- The kit fix (kit commit 2b1119b, branch `dom/agents-and-adr-kit`) syncs with `--frozen`. A sync
  with `--frozen` needs a tracked `uv.lock`.

## Evidence

- OpenMMLab-Exporter ADR-VV49 (branch `v2`): the kit change and the failed runs.

## Alternatives rejected

- **A green CI run in Gate 1.** Phase 1 pushes nothing, so Gate 1 has no CI run.
