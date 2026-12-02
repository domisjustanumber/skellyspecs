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
  - No test checks the rule that no tool and no test imports a package of another repository.
    skellytracker had such a test for the tools that moved here. It also kept a reviewed list of
    each dynamic import: `load_reference` of `tools/make_vectors.py`, `_load_normalizer` of
    `tools/sidecar_trace.py` and `reference_problems` of `tools/intake_bundle.py`. Add the test.
  - The exporter guide ([ADR-NRH7](entries/NRH7-import-of-the-exporter-guide.md)): the pages of the
    guide, of the model addition workflow and of the skills give the paths of the spec folders, the
    guide and the skills in the checkout `../freemocap/skellyspecs`. The checkout steps and the
    tool command lines name the two checkouts
    ([ADR-71ZK](entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)). The header
    fields of the templates, the final report and the end gate of the guide still have the name
    "skellytracker commit" (the open work of the guide log).
  - The guide stays a draft until an exporter rebuild passes with it. The first test run is the
    rebuild of OpenMMLab-Exporter.
  - The step split ([ADR-71ZK](entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)):
    the commands, the checkouts and the session steps of the skills and the workflow agree with
    it. This work stays:
    - The procedures of the skills `change-sidecar-spec` and `change-pipeline-spec` are not yet
      examined step by step. Each step that copies a file into the package, or that names the
      implementation plan, is a step of skellytracker.
    - The meaning of the state `landed` in
      `model-sidecars/model-addition-workflow/hand-over.md` still names the working branch of
      skellytracker. The user decides it.
    - Tell skellytracker when the text is final. It then deletes or shortens its copies of the
      four skills.