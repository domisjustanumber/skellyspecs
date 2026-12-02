# Open work

This file holds the open work of the [decision log](README.md). Read the items that apply to your
task. Delete an item when its work is done. The PR that closes an item records the result.

- **The move to skellyspecs** ([ADR-YYP7](entries/YYP7-skellyspecs-one-repository-for-the-specs.md)).
  - The user renames the GitHub repository and the local folder to `skellyspecs` after the first
    push of the move.
  - The import of `tracker-pipelines/` and `model-sidecars/` with four skills, from one pushed
    skellytracker commit after its LF commit, with an import entry and its link script. Then the
    port of the four skills.
  - When the first proposal record lands in `tracker-pipelines/proposals/`, the link check must
    skip it, as it skips the records of `model-sidecars/proposals/`.
  - The full-SHA links to the skellytracker root log, after that log is on the skellytracker
    default branch.
- **The kit** ([ADR-P8EE](entries/P8EE-two-way-kit-sync.md)).
  - The kit commit `f6e8e414` is not on a remote of freemocap/project yet. Push it there before
    the first push of this repository that holds `kit.toml`.
  - Three changes of kit text wait for the kit: the key `entry_limit` of
    `tools/check_decision_log.py`, the example term of `tools/tests/test_private_data.py`, and
    `DOC_PATHS` in one test of `tools/tests/test_links.py`.
    They need a PR to freemocap/project. Its commit subject cites `(skellyspecs ADR-P8EE)`. Then
    run `uv run python tools/kit_sync.py pull`. The kit template `bootstrap/kit.toml` also needs
    the comment line of the new key.
