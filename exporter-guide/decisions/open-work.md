# Open work

This file holds the open work of the [decision log](README.md) of the exporter guide. The root
[open-work.md](../../decisions/open-work.md) holds the work of the move: the paths in the
skellytracker checkout, the step split and the first test run.

These items come from the review of [ADR-8EAB](entries/8EAB-corrections-of-the-guide-from-a-review.md).

- **The commit of the spec text.** The source line of the block for the exporter `AGENTS.md`
  records the `skellyspecs` commit. The final report, the end gate, the intake header and
  [Where to read the spec](../sidecars/where-to-read.md#where-to-read-the-spec) record and check
  only the skellytracker commit and branch. Decide how an exporter pins a `skellyspecs` commit,
  with the step split of the root open work. The block has 1,950 of its 2,000 characters.
- **Two copies of three tools.** `tools/intake_bundle.py`, `tools/make_vectors.py` and
  `tools/sidecar_refs.py` are in skellytracker and in `skellyspecs`. The copies differ in their
  spec paths. [Commands](../features/sidecars.md#commands) runs the skellytracker copies. Name one
  copy for each command, with the step split of the root open work.
- **The environment of `pack`.** `pack --dry-run` runs in the environment of the checkout. `pack`
  runs with the `python` of the exporter. The command lines are equal to their home
  ([Pack a version](../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version)).
  Change the home first.
- **Repeated text.** Python 3.13.18 is in 11 files of the guide. The reported facts of OpenMMLab
  are in both pages of `libraries/`. The list "The decisions behind this guide" of
  [`sidecars/README.md`](../sidecars/README.md#how-to-use-this-guide) gives superseded entries.
  Remove the repeats in the pass that changes the paths.
