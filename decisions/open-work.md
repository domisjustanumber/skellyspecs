# Open work

This file holds the open work of the [decision log](README.md). Read the items that apply to your
task. Delete an item when its work is done. The PR that closes an item records the result.

- **The move to skellyspecs** ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md)).
  - The user renames the GitHub repository and the local folder to `skellyspecs` after the first
    push of the move.
  - When the first proposal record lands in `tracker-pipelines/proposals/`, the link check must
    skip it, as it skips the records of `model-sidecars/proposals/`.
  - The full-SHA links to the skellytracker root log, after that log is on the skellytracker
    default branch.
  - skellytracker pins the import commit of this repository. It then runs its trace entry
    point with `matrix --check` on `model-sidecars/TRACEABILITY.md`. The file was not made
    again here.
  - The exporter guide ([ADR-NRH7](entries/NRH7-import-of-the-exporter-guide.md)): the pages of the
    guide and of the model addition workflow give each path in the skellytracker checkout
    (`../freemocap/skellytracker/...`). The checkout steps of
    `exporter-guide/sidecars/where-to-read.md` check only that checkout. Change these texts
    with the step split of the item below.
  - The guide stays a draft until an exporter rebuild passes with it. The first test run is the
    rebuild of OpenMMLab-Exporter.
  - One made-up sample parity file for `model-sidecars/examples/parity/`
    ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md) item 8).
  - The four moved skills and the workflow files still give steps "in skellytracker" and name
    tools that stay there (`tools/run_checks.py`, `tools/sidecar_trace_package.py`,
    `tools/intake_gate.py`, `tools/check_ste_tokens.py`). Decide with the skellytracker
    session which repository does each step, then change the text.
  - CI does not run the tests of the spec tools: the doc checks install only the group `dev`.
- **The kit** ([ADR-P8EE](entries/P8EE-two-way-kit-sync.md)).
  - The kit commit `f6e8e414` is not on a remote of freemocap/project yet. Push it there before
    the first push of this repository that holds `kit.toml`.
  - Three changes of kit text wait for the kit: the key `entry_limit` of
    `tools/check_decision_log.py`, the example term of `tools/tests/test_private_data.py`, and
    `DOC_PATHS` in one test of `tools/tests/test_links.py`.
    They need a PR to freemocap/project. Its commit subject cites `(skellyspecs ADR-P8EE)`. Then
    run `uv run python tools/kit_sync.py pull`. The kit template `bootstrap/kit.toml` also needs
    the comment line of the new key.
