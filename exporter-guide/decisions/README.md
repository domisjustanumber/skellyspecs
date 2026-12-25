# Decision log of the exporter guide

This log records the decisions that apply only to the exporter guide (`exporter-guide/`). It is the
log of the exporter guide module
([ADR-NRH7](../../decisions/entries/NRH7-import-of-the-exporter-guide.md) item 3). The
[Rules](../../decisions/README.md#rules) of the root log apply to this log. To write an entry, use
the root [template.md](../../decisions/template.md). Read this file and
[open-work.md](open-work.md) before you change the guide. Read an entry of
[historical.md](historical.md) only to find the reason for a decision.

## Index

### Active

These entries are `accepted`.

| # | Decision | Status |
|---|----------|--------|
| [FY1A](entries/FY1A-track-uv-lock-and-check-ci-after-each-push.md) | An exporter tracks `uv.lock`; after each push, the agent checks the CI runs of the commit, and a failed run is a stop | accepted |
| [07DC](entries/07DC-export-environment-and-chain-from-the-first-test-run.md) | Export container under rules; native precision export first; conversion defects fixed in the source; batch conversion in the graph review; `published: null` | accepted |
| [2RP9](entries/2RP9-a-rebuild.md) | A rebuild: `target_branch`, the old log, shipped and pinned sizes, the version, what carries over, exporter choices, tracked trial scripts | accepted |
| [Z9SG](entries/Z9SG-phase-1-and-the-kit-from-the-first-test-run.md) | Phase 1: kit commit before the kit questions, `git archive`, IDs with `--no-project`, the push answer, the kit `research/` module | accepted |
| [D628](entries/D628-the-block-records-only-the-skellyspecs-commit.md) | The block for the exporter `AGENTS.md` records only the `skellyspecs` commit; the records of a run give the two commits of TS5F | accepted |
| [8EAB](entries/8EAB-corrections-of-the-guide-from-a-review.md) | Reinstall skellytracker after the checkout moves; the graph review reads each exported batch; EP packs in phase 2a; "workflow phase"; root-only ignore lines | accepted |
| [K7FR](entries/K7FR-the-guide-uses-the-layout-of-kit-1-0-0.md) | The guide uses the layout of kit 1.0.0 (`repo-kit/`, `.agents/skills/`); an exporter skips four groups of kit units | accepted |

### Proposed

These entries wait for a decision of the user. Section is `none`.

| # | Decision | Section | Status |
|---|----------|---------|--------|
| [9FK6](entries/9FK6-onnxruntime-in-a-second-export-environment.md) | `onnxruntime` can be in a second export environment, which must not run an ONNX file for a value of a check | `none` | proposed |
| [FR38](entries/FR38-certify-repo-stays-in-an-exporter.md) | An exporter keeps the value `CERTIFY_REPO` of `kit.toml` | `none` | proposed |
| [P8R6](entries/P8R6-generic-fit-set-in-the-openmmlab-page.md) | The OpenMMLab page names the generic fit set of a score map | `none` | proposed |

The entries that are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,
`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done` are in [historical.md](historical.md).
The entries that are `evidence` are in [evidence.md](evidence.md).

## Open work

The open work of the exporter guide is in [open-work.md](open-work.md).
