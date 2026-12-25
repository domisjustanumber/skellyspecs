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
    - a renamed module of `tools/`, or a renamed helper of `tools/tests/`. Only the exporter tools
      `intake_gate.py` and `sidecar_trace_package.py` of skellytracker and their three test files import them.
      Change these files to commands of the tools ([ADR-GWF3](entries/GWF3-one-conformance-process-for-each-implementer.md));
    - a second YAML file under `model-sidecars/examples/` that is not a sidecar.
  - The exporter guide ([ADR-NRH7](entries/NRH7-import-of-the-exporter-guide.md)): the pages of the
    guide, of the model addition workflow and of the skills give the paths of the spec folders, the
    guide and the skills on GitHub ([ADR-7MDK](entries/7MDK-exporters-read-and-install-from-github.md)). The two
    templates have the two commit fields of [ADR-TS5F](entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md).
    The final report, the end gate and the graph review template of the guide have them too. The
    block for the exporter `AGENTS.md` has only the `skellyspecs` commit
    ([ADR-D628](../exporter-guide/decisions/entries/D628-the-block-records-only-the-skellyspecs-commit.md)).
  - Two waivers of the first test run of the guide wait for the skellytracker 2.0.0 pre-release:
    the gate on the reference files `parity/`, and the fp16 runs on the GPU EPs
    ([ADR-MHY1](entries/MHY1-the-exporter-guide-leaves-draft.md)).
- **The bundle tools `tools/intake_bundle.py` and `tools/old_bundles.py`** (taken from the open work of skellytracker on
  2026-12-09, because the tool is in this repository).
  - Drift and vector-hash noise. The drift finding needs a section fingerprint: the section body
    without its front matter and without the text under "Implementer guidance" and "Authoring
    guidance". The changelog fingerprint does not do this, because it hashes only the heading lines
    and the `V-` rule lines. `fill` of `tools/make_vectors.py` also needs a `vectors_sha256` of the
    parsed cases without `verified_against` and `unverified`, which it prints and writes. An
    excused drift finding still blocks the session run of `batch` (skellytracker ADR-FM0B,
    skellytracker ADR-8DSW, skellytracker ADR-AD33 item 4).
  - Vector runs of a bundle that follows a proposal. `verify` accepts a vector run only on a landed
    vector file (`_payload_problems`). So a `model` bundle cannot record a run on the vectors of a
    proposal that is not landed, and it records `no vectors`. Example: version 6 of
    `model-rtmw-wholebody133` for `post.keypoint.score_map`
    ([ADR-F067](../model-sidecars/decisions/entries/F067-simcc-score-map.md)).
- **The intake with GitHub issues and PRs** ([ADR-S0TT](entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md)).
  - skellytracker: a `permissions` block and SHA pins in each workflow.
  - Later stages: CI checks the files of a model PR, then CI runs the model. Until the skellytracker 2.0.0
    pre-release, CI runs no ONNX file of a contributor, and the maintainer runs each model by hand (user, 2026-12-23).
    Decide again after some model PRs.
  - At the release of 2.0.0, make the format checks required on GitHub in each repository, with no bypass for
    an administrator (user, 2026-12-23). Until then, sessions push to `main` of `skellyspecs` directly.
  - After the first model PR is merged, delete `tools/old_bundles.py` and `tools/tests/test_old_bundles.py`.
    The gate of skellytracker must first stop its use of that file. `pack --dry-run` of
    `tools/intake_bundle.py` stays.
- **skellytracker after [ADR-7MDK](entries/7MDK-exporters-read-and-install-from-github.md)**. Its
  `AGENTS.md` still gives the command lines and the rule for the checkout `../freemocap/skellytracker`.
  Its entry ADR-G682 item 3 gives the path source. skellytracker changes them in its own task, and it
  moves its pin of this repository.
- **The standard parity image set** ([ADR-Z6JT](entries/Z6JT-standard-parity-image-set.md)).
  - A set of frames that freemocap records replaces the COCO images.
- **File format versions** ([ADR-YA05](entries/YA05-skellyspecs-owns-each-file-format-version.md)).
  The code repositories change in their own tasks:
  - skellytracker: the branch `dom/sidecars-pipelines` has the sidecar version `"2.0.0-alpha.1"`.
    The branch that takes the changes of `dom/more-models` writes and reads the sidecar version
    `"2.0.0-alpha.2"` and the pipeline version `"2.0.0-alpha.3"`, with its two package sidecars
    and their `sidecar_sha256` values
    ([ADR-18SZ](entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).
  - Points of ADR-18SZ that wait for the user. The user ruled its items 1 and 5.
    - The `schema_version` edit of the seven example pipeline files
      ([ADR-2T62](entries/2T62-a-host-reads-no-older-pre-release-whose-rules-changed.md) item 7):
      the same kind of edit as the one of the two example sidecars, to confirm.
    - Items 2 to 4: which values a program release wrote (confirmed only for skellytracker), one
      increase for all changes of a branch, and no later increase on the same branch.
    - `parity_format` of `parity.yaml` stays 1, though
      [ADR-5DVQ](../model-sidecars/decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)
      changed the type of `raw_limit` and added arrays and keys of `final_limit`, and
      [ADR-90PV](../model-sidecars/decisions/entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md)
      changed the rows of one kind of model. The user ruled that each deviation gets a new
      version number. No text says when this number increases, and `formats.toml` does not hold
      this format. The options: the value 2 for the two changes of this branch, with the edit
      of `parity.md`, `tools/parity_check.py`, `tools/make_parity_sample.py` and the example
      `parity.yaml`; or an entry of `formats.toml` with a SemVer value.
  - The Blender addon and skellyforge: the formats with no spec yet write `1.0.0-alpha.1` as
    text in their version field ([ADR-3P3G](entries/3P3G-formats-with-no-spec-yet.md)).
- **The specs of the planned formats** ([ADR-3P3G](entries/3P3G-formats-with-no-spec-yet.md)):
  the skelly asset, the package catalog and the build identity of the addon, the tensor manifest
  and the STL object definition. Each spec is a task of its own.
- **Kit 1.0.0** ([ADR-T2EZ](entries/T2EZ-kit-1-0-0-skills-in-agents-skills-and-the-skipped-units.md)).
  - The block `tests` of `AGENTS.md` says that a test harness blocks each network request. The tests
    of this repository have no such harness.
  - The texts name skills of skellytracker in `.claude/skills/`. Change each path to
    `.agents/skills/` when skellytracker moves its skills on its pushed branch.
  - skellytracker links to the skills of this repository in `../skellyspecs/.claude/skills/`. It
    changes these links to `.agents/skills/` in the commit that moves its pin past ADR-T2EZ.
