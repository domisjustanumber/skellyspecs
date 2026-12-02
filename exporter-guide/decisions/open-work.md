# Open work

This file holds the open work of the [decision log](README.md) of the exporter guide. The root
[open-work.md](../../decisions/open-work.md) holds the work of the move: the paths in the
skellytracker checkout, the step split and the first test run.

These items come from the review of [ADR-8EAB](entries/8EAB-corrections-of-the-guide-from-a-review.md).

- **The commit of the spec text.** The source line of the block for the exporter `AGENTS.md`
  records the `skellyspecs` commit.
  [Where to read the spec](../sidecars/where-to-read.md#where-to-read-the-spec) checks the two
  checkouts, and the commit of the spec text is the `skellyspecs` commit
  ([ADR-71ZK](../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)).
  The final report, the end gate and the intake header still have a field with the name
  "skellytracker commit". Decide the names of these fields, and how an exporter pins a
  `skellyspecs` commit. The block has 1,950 of its 2,000 characters.
- **The environment of `pack`.** `pack --dry-run` runs in the environment of the `skellyspecs`
  checkout. `pack`
  runs with the `python` of the exporter. The command lines are equal to their home
  ([Pack a version](../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)).
  Change the home first.
- **Repeated text.** Python 3.13.18 is in 11 files of the guide. The reported facts of OpenMMLab
  are in both pages of `libraries/`. The list "The decisions behind this guide" of
  [`sidecars/README.md`](../sidecars/README.md#how-to-use-this-guide) gives superseded entries.
  Remove the repeats in the pass that changes the paths.
