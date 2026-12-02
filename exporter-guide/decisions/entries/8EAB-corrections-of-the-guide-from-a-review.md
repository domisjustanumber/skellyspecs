# 8EAB — Corrections of the exporter guide from a review

**Status:** accepted, 2026-12-02 (user: approved the corrections of the review, and "module log now").

## Decision

1. **Reinstall after the checkout moves.** When the skellytracker checkout moves to a new commit,
   the exporter runs `uv sync --reinstall-package skellytracker`
   ([Run the skellytracker tools](../../sidecars/README.md#run-the-skellytracker-tools)).
2. **The graph review reads each exported batch.** It reads the verification batches, and `dynamic`
   when it is exported ([Rules](../../features/graph-review.md#rules)). It does not name "the batch
   form that you plan to publish": the batch-conversion check of the next phase chooses that form.
3. **The EP packs come in phase 2a.** Step 1 of [Phase 2: export](../../phases/phase-2-export.md#steps)
   installs them. The graph review has the fp16 placement finding, and it comes before the sidecar
   phase, which installed them before.
4. **"Workflow phase".** A link to a phase of the model addition workflow has the text "workflow
   phase N". "Phase N" with no other word is a phase of the guide.
5. **Ignore lines.** The lines `/temp/` and `/data/` of
   [`gitignore-additions.txt`](../../scaffold/gitignore-additions.txt) apply only at the root of the
   exporter.
6. **Owner texts.** A session of `skellyspecs` removes a closed item of
   [known open items](../../sidecars/known-open-items.md). The kit values name `skellyspecs` as the
   place of the spec, the workflow and the guide. The line about `specs/exporter-guide/` is removed
   from the README of the guide.
7. **Module log.** This entry is the first entry that only the guide needs. It adds the module log
   `exporter-guide/decisions/`
   ([ADR-NRH7](../../../decisions/entries/NRH7-import-of-the-exporter-guide.md) item 3).

## Reason

- Item 1: a plain `uv sync` keeps the old build of a path source that is not editable. The parity
  run then uses old package code, and the intake records the new commit.
- Items 2 and 3: a step of phase 2a must not need a result or an install of phase 2b.
- Item 4: the guide and the workflow both have a "phase 1" and a "phase 2". Step 5 of workflow
  phase 1 is not step 5 of guide phase 1.
- Item 5: `data/` with no leading slash also ignores a folder `data/` in the package, for example a
  folder of test data. Its files are then not committed, and no tool reports it.

## Evidence

- Script: [`8eab_uv_path_source.sh`](../scripts/8eab_uv_path_source.sh), with uv 0.13.7 on Windows
  and a package with the build backend `flit_core`, as skellytracker has it. It installs the
  package as a path source with `editable = false`, changes a value in the package and commits.
  - After `uv sync`: the environment has the old value.
  - After `uv sync --reinstall-package`: the environment has the new value.
  - `git status --porcelain --ignored` of the package folder lists no file after each sync.

## Alternatives rejected

- **`--ignored` in the check after `uv sync`.** The sync wrote no file, also no ignored file. A
  real checkout always has ignored files, so the check then always lists files.
- **`pack` in the environment of the checkout.** The command line of the guide is equal to its
  home in the workflow. The home changes first ([open work](../open-work.md)).
- **Delete the heading "Files, path bases and links" of `where-to-read.md`.** The user ruled that
  each heading of the imported modules stays during the path work.

## Open work

See [open-work.md](../open-work.md).
