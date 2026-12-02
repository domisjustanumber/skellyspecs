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
    guide and the skills in the checkout `../freemocap/skellyspecs`. The checkout steps of
    `exporter-guide/sidecars/where-to-read.md`, the headings "The branch", "The commit of the
    spec text", "Path bases" and "Links to the spec" of
    `model-sidecars/model-addition-workflow/reading-the-spec.md` and the tool command lines still
    name only skellytracker. Change these texts with the step split of the item below.
  - The guide stays a draft until an exporter rebuild passes with it. The first test run is the
    rebuild of OpenMMLab-Exporter.
  - The four moved skills and the workflow files still give steps "in skellytracker" and name
    tools that stay there (`tools/run_checks.py`, `tools/sidecar_trace_package.py`,
    `tools/intake_gate.py`, `tools/check_ste_tokens.py`). Change the text to this split: a step
    that runs the skellytracker package stays in skellytracker, with `intakes/` and the session
    steps on a bundle. A step that reads or changes only spec text, vectors, bundles or records
    is a step of this repository. A landing has two commits: first the spec commit here, then
    the pin and the package commit in skellytracker. Tell skellytracker when the text is final.