# Open work

This file holds the open work of the [decision log](README.md). Read the items that apply to your
task. Delete an item when its work is done. The PR that closes an item records the result.

- **The move to skellyspecs** ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md)).
  - The full-SHA links to the skellytracker root log, after that log is on the skellytracker
    default branch.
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
    The final report, the end gate, the graph review template and the block of the guide still
    have the one field "skellytracker commit". The session of the guide changes them.
  - The guide stays a draft until an exporter rebuild passes with it. The first test run is the
    rebuild of OpenMMLab-Exporter.
  - The step split ([ADR-71ZK](entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)):
    the commands, the checkouts and the session steps of the skills and the workflow agree with
    it. This work stays:
    - Tell skellytracker when the text is final. It then deletes or shortens its copies of the
      four skills.
- **The standard parity image set** ([ADR-Z6JT](entries/Z6JT-standard-parity-image-set.md)).
  - `verify` of `tools/intake_bundle.py` does not check a `parity.yaml` against
    `model-sidecars/model-addition-workflow/parity-images.yaml` yet: a dataset image must be in
    the list with its `id` and `sha256`, and each image of `from` of a made image must be in the
    list. The check needs a test.
  - A set of frames that freemocap records replaces the COCO images.
