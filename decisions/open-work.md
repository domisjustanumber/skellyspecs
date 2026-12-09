# Open work

This file holds the open work of the [decision log](README.md). Read the items that apply to your
task. Delete an item when its work is done. The PR that closes an item records the result.

- **The move to skellyspecs** ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md)).
  - The full-SHA links to the skellytracker root log, after that log is on the skellytracker
    default branch. On 2026-12-09 the log is only on a fork branch (head
    `6f9e924d0e6b2eb7d89d6cabea49cdcc7eaeed18`). The branch `main` of the fork and of
    freemocap/skellytracker has no `decisions/`. The user decided to wait for the merge. Then a
    script adds the links, pinned to the merged commit. A decided entry keeps its plain text.
  - skellytracker reads this repository at its pinned commit. Give skellytracker each of these
    changes with a new commit to pin:
    - a renamed heading or file of `model-sidecars/`, `tracker-pipelines/` or `exporter-guide/`
      (it links to them with relative links, and its link check reads each heading);
    - a renamed module of `tools/`, or a renamed helper of `tools/tests/` (its tests import them);
    - a second YAML file under `model-sidecars/examples/` that is not a sidecar.
  - The exporter guide ([ADR-NRH7](entries/NRH7-import-of-the-exporter-guide.md)): the pages of the
    guide, of the model addition workflow and of the skills give the paths of the spec folders, the
    guide and the skills in the checkout `../freemocap/skellyspecs`. The checkout steps and the
    tool command lines name the two checkouts
    ([ADR-71ZK](entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)). The two
    templates have the two commit fields of [ADR-TS5F](entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md).
    The final report, the end gate and the graph review template of the guide have them too. The
    block for the exporter `AGENTS.md` has only the `skellyspecs` commit
    ([ADR-D628](../exporter-guide/decisions/entries/D628-the-block-records-only-the-skellyspecs-commit.md)).
  - Two waivers of the first test run of the guide wait for the skellytracker 2.0.0 pre-release:
    the gate on the reference files `parity/`, and the fp16 runs on the GPU EPs
    ([ADR-MHY1](entries/MHY1-the-exporter-guide-leaves-draft.md)).
- **The standard parity image set** ([ADR-Z6JT](entries/Z6JT-standard-parity-image-set.md)).
  - A set of frames that freemocap records replaces the COCO images.
