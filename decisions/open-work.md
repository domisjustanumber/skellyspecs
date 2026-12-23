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
- **The bundle tool `tools/intake_bundle.py`** (taken from the open work of skellytracker on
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
  - skellytracker: its own entry, its PR template with the place of each file of a model PR, a CI filter that
    starts the checks for a PR to its working branch, a `permissions` block and SHA pins in each workflow.
  - The user sets the approval of each fork run to all outside contributors in the two repositories, and
    makes the labels `direction-ok` and `blocked`.
  - Later stages: CI checks the files of a model PR, then CI runs the model. The decision whether CI can run
    an ONNX file of a contributor is open.
  - After the first model PR is merged, remove `list`, `verify`, `record` and the real `pack` from
    `tools/intake_bundle.py`. `pack --dry-run` stays.
- **skellytracker after [ADR-7MDK](entries/7MDK-exporters-read-and-install-from-github.md)**. Its
  `AGENTS.md` still gives the command lines and the rule for the checkout `../freemocap/skellytracker`.
  Its entry ADR-G682 item 3 gives the path source. skellytracker changes them in its own task, and it
  moves its pin of this repository.
- **The standard parity image set** ([ADR-Z6JT](entries/Z6JT-standard-parity-image-set.md)).
  - A set of frames that freemocap records replaces the COCO images.
- **File format versions** ([ADR-YA05](entries/YA05-skellyspecs-owns-each-file-format-version.md)).
  The code repositories change in their own tasks:
  - skellytracker: the sidecar loader and the pipeline loader accept the versions of `formats.toml`
    (not CalVer). The exporters export the reference examples again with `"2.0.0-alpha.1"`, and the
    pipelines get the new `sidecar_sha256` values. The skellytracker log records that ADR-YA05
    replaces skellytracker ADR-6GE2 for the spec versions.
  - freemocap: the writers of the recording files write one SemVer `format_version` and no
    `format_prerelease`. The inner integer versions go. freemocap adds `[tool.skellyspecs]` and the
    release-set check.
  - skellycam: the writer of the recording files, as freemocap. It writes no old MKV metadata
    `"version": "2.0"`.
  - The Blender addon: its reader of the recording files.
  - skellycertify: `report-format.md` becomes a pointer to `certify-reports/`, its log cites the
    moved entries as `skellyspecs ADR-<ID>`, it pins skellyspecs, and the relay accepts a pre-release
    `X.Y.Z-alpha.N` of a known major
    ([ADR-6V2R](entries/6V2R-certify-report-format-in-skellyspecs.md)).
  - The Blender addon and skellyforge: the formats with no spec yet write `1.0.0-alpha.1` as
    text in their version field ([ADR-3P3G](entries/3P3G-formats-with-no-spec-yet.md)).
    skellyforge also reads the Parquet descriptor by `format_version`, not by `schema_version`.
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
