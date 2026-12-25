# Sidecar exporter guide

This guide gives the rules that exporters follow when they write sidecars. An exporter is a repo
that makes ONNX files and writes their sidecars.

This folder is the sidecar part of the [exporter guide](../README.md). The guide is not complete:
phase 3 is not written. The rules in this folder are complete, and they apply now.

The [sidecar spec](../../model-sidecars/README.md) is normative for the meaning of a sidecar. The
[model addition workflow](../../model-sidecars/model-addition-workflow/README.md) is normative for
the process: it tells how to apply the spec to a new model, and how to request a spec change. That
workflow is the same for each contributor. It also holds the rules for the sidecar files, the
validation and the publishing. This guide is normative for the rules that it adds for exporters: the
block for the exporter `AGENTS.md` and the steps that give the two commits. It does not change the meaning of the
spec. If this guide and the spec do not agree, the spec is correct.

## How to use this guide

- skellytracker sessions do not change exporter repos. They can read them. The exporters will be
  overhauled soon, and each overhaul adopts this guide. (Decided by the user on 2026-10-22.)
- An exporter agent changes `skellyspecs` and skellytracker only with a PR from a branch or a fork of the
  user ([Submit your work](../../model-sidecars/model-addition-workflow/submit-your-work.md);
  [ADR-S0TT](../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md)).
  There is no spec freeze.
- An exporter overhaul copies the fenced block of
  [The block for the exporter `AGENTS.md`](#the-block-for-the-exporter-agentsmd) into the exporter's
  `AGENTS.md`. It copies the block without change, and fills in only the commit of the source line.
  Do not copy the [Sidecars](#sidecars) section. The block tells the agents of that exporter to read
  the Sidecars section here before each sidecar task, and to follow the model addition workflow.
- Before its overhaul, an exporter agent runs the workflow only when the user asks. Then it writes
  only the payload and the PRs, unless the user permits more.
- Exporter agents read these pages on GitHub, where the relative links resolve. The block for the
  exporter `AGENTS.md` has no relative links, because relative links break when the block is copied
  to another repo. For the same reason, the change proposal template and the model intake template have no relative links to
  other files (skellytracker ADR-ESP4).
- When the block changes here, the exporters copy it again. A change of the Sidecars section needs
  no copy, because the agents read the section here.
- Two skills wrap the model addition workflow for exporter agents:
  [`author-sidecar`](../../.agents/skills/author-sidecar/SKILL.md) for workflow phase 1 and the
  reference-implementation step, and
  [`propose-sidecar-change`](../../.agents/skills/propose-sidecar-change/SKILL.md) for workflow
  phase 2. The skills give the steps, the inputs, the outputs and the stop points. They link to the
  workflow and to this guide for the rules. The model addition workflow stays the full workflow.

The spec is split into section files under `model-sidecars/`. The only entry point is
[`model-sidecars/README.md`](../../model-sidecars/README.md). Its
[section map](../../model-sidecars/README.md#section-map) lists each section ID and its file
(skellytracker ADR-CN15). The sections and headings that this guide uses most:
[`input.resize`](../../model-sidecars/common/input.md#inputresize),
[`sizes`](../../model-sidecars/common/sizes-and-artifacts.md#sizes),
[Storage layout](../../model-sidecars/format/file-layout.md#storage-layout),
[Schema versioning](../../model-sidecars/format/versioning.md),
[Validation rules](../../model-sidecars/README.md#validation-rules) (the validation index),
[Considered and deliberately not added](../../model-sidecars/changelog.md#considered-and-deliberately-not-added)
and [Reference examples](../../model-sidecars/examples/README.md), with the provenance of each
example in [`inventory.yaml`](../../model-sidecars/inventory.yaml). The templates are
[model intake](../../model-sidecars/templates/model-intake.md) and
[change proposal](../../model-sidecars/templates/change-proposal.md).

## Run the skellytracker tools

These rules are in skellytracker ADR-JAA4 item 4 and
skellytracker ADR-6J8E item 1.

- The rule now: run the `batch` sub-command of `intake_gate.py` from your clone `<skellytracker>`, in the
  environment of that clone
  ([Batch-conversion check](../../model-sidecars/model-addition-workflow/batch-conversion-check.md#batch-conversion-check)).
  [Make the two clones](../../model-sidecars/model-addition-workflow/submit-your-work.md#make-the-two-clones) gives
  the sync. The command writes no file in the clone:

  ```sh
  uv run --project <skellytracker> --no-sync python -B <skellytracker>/skellytracker/tests/repo_tools/intake_gate.py batch <args>
  ```

- `pack --dry-run` of `tools/intake_bundle.py` and `fill` of `tools/make_vectors.py` require `--root`,
  the path `intakes/` in your skellytracker clone
  (skellytracker ADR-0GHT item 3).
  [Commands](../features/sidecars.md#commands) lists the command lines and their homes.
- [Environment](../features/environment.md#rules) gives the Python of each environment.
- Until the 2.0.0 pre-release is published, the exporter takes skellytracker from its GitHub
  repository, at one full commit SHA
  ([ADR-7MDK](../../decisions/entries/7MDK-exporters-read-and-install-from-github.md)). The form
  is a uv git source with no version:

  ```toml
  requires-python = "==3.13.18"
  dependencies = ["skellytracker"]

  [tool.uv.sources]
  skellytracker = { git = "https://github.com/domisjustanumber/skellytracker", rev = "<skellytracker commit>" }
  ```

  Do not give a branch name in `rev`. To take a new commit, change `rev`, run `uv sync`, and write the
  new commit in each new intake.
- **One pin for a pass.** At the start of
  phase 2, record one skellytracker commit and one `skellyspecs` commit in your progress file and in
  a decision entry.
  - The `skellyspecs` commit is the `commit` of `[tool.skellyspecs]` in
    `pyproject.toml` of skellytracker at the skellytracker commit
    ([Where to read the spec](where-to-read.md#where-to-read-the-spec)). Before you read another
    commit, open `https://github.com/domisjustanumber/skellyspecs/compare/<pin>...<commit>`. The
    comparison must list no file of `model-sidecars/`. Write the result in the intake. If it lists
    one, stop and ask the user.
  - The `rev` of the dependency is the skellytracker commit. Run `uv sync`.
  - Do not change `rev` during the pass. Before each parity run and each run of your writer code,
    `uv.lock` must give the recorded commit. Before each `batch` run, the HEAD of `<skellytracker>`
    must be the recorded commit, with no uncommitted file. If not, stop and ask the user.
  - Each record of the pass gives these two commits.
- From the 2.0.0 pre-release, each exporter adds the pre-release as a dependency with an exact pin,
  in place of the git source. It runs that release as its ONNX host
  (skellytracker ADR-6J8E item 1;
  skellytracker ADR-N6E8):

  ```toml
  requires-python = "==3.13.18"
  dependencies = ["skellytracker==<pre-release>"]
  ```

  `<pre-release>` is the version of the 2.0.0 pre-release. The pre-release is not published today.
  Each dependency of the exporter has an exact pin (`==`), with no range. Pin each package that the
  exporter shares with skellytracker to its version in the `uv.lock` of the pinned commit or of the
  release. skellytracker brings ONNX Runtime 1.30.0:
  `onnxruntime` on Linux and macOS, and `onnxruntime-windowsml` on Windows. Do not add
  `onnxruntime`, `onnxruntime-windowsml`, `onnxruntime-gpu` or `onnxruntime-directml` to the
  exporter environment. [Environment](../features/environment.md#environments) gives the rule for
  a second export environment. For a GPU,
  install a plugin EP pack with `skellytracker-eps install cuda` or
  `skellytracker-eps install trt-rtx`. The packs need CUDA 13 and an NVIDIA GPU of the Turing
  generation or newer.
- The exporter host code for the spec sections then retires. A section that the release does not
  implement is a gap. Its code is a PR to skellytracker
  ([Patches](../../model-sidecars/model-addition-workflow/hand-over.md#patches)).

## The block for the exporter `AGENTS.md`

Copy the text inside the fence into the exporter's `AGENTS.md`, after section 4. Replace `<commit>`
with the `skellyspecs` commit that you read. Make no other change. The block must have fewer
than 2,000 characters.

```markdown
## Sidecars

Source: `exporter-guide/sidecars/README.md` of
https://github.com/domisjustanumber/skellyspecs/tree/<commit>
Do not change this section here. Copy it again when the source changes.

- Each path below starts at the root of that repository. Read the files on GitHub at one commit, as
  `exporter-guide/sidecars/where-to-read.md` says.
- Until the skellytracker 2.0.0 pre-release, install skellytracker from GitHub at a full commit SHA.
  Then pin the pre-release.
- Only the local checks and the PRs need a clone of it and of skellytracker. Follow
  `model-sidecars/model-addition-workflow/submit-your-work.md`. Each issue, push, PR and upload needs
  the word of the user.
- To add a pipeline file or to change a node type, follow `tracker-pipelines/contributions.md`.
- Before each sidecar task, read the section "Sidecars" of `exporter-guide/sidecars/README.md`.
  Follow the workflow in `model-sidecars/model-addition-workflow/README.md`.
- For workflow phase 1, use the skill `.agents/skills/author-sidecar/SKILL.md`. For workflow
  phase 2, use the skill `.agents/skills/propose-sidecar-change/SKILL.md`.
- The spec is normative. Do not change its meaning in docs or code.
- If a model property does not map exactly to the spec, do not use an approximate mapping. Open
  an issue and write a change proposal.
- Cite primary evidence: an upstream file and line, an upstream config key, or a read of the ONNX
  graph. Mark each secondary source `(secondary)`.
- Do not publish a sidecar to a shared or remote root before a final skellytracker release loads
  its `schema_version` ("Publishing" in
  `model-sidecars/model-addition-workflow/validation-and-publishing.md`).
```

## Sidecars

The Sidecars section is split into these files:

- [Where to read the spec](where-to-read.md): the two GitHub repositories and the two commits
- [Model addition workflow](../../model-sidecars/model-addition-workflow/README.md): reading the
  spec, the rules, phases 1 to 3, parity, the mapping hints and the reference implementations.
- [Sidecar files](../../model-sidecars/model-addition-workflow/sidecar-files.md): Independence,
  Sidecar YAML, Path. It is in the model addition workflow.
- [Validation and publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md):
  Validation, Opset and GPU placement, Publishing, `source` and hashes. It is in the model addition
  workflow.
- [Submit your work](../../model-sidecars/model-addition-workflow/submit-your-work.md): the two clones, the issue,
  the local checks, the spec PR and the model PR.
- [Hand-over bundles](../../model-sidecars/model-addition-workflow/hand-over.md): the payload, the fields
  file, the command `pack --dry-run` of `tools/intake_bundle.py`, and the review of a PR.
  [Batch-conversion check](../../model-sidecars/model-addition-workflow/batch-conversion-check.md)
  gives the `batch` command.
  [Reference files](../../model-sidecars/model-addition-workflow/parity.md#reference-files) gives
  the `parity/` folder of a `model` bundle and the gate on it. They are in the model addition
  workflow.
- [Sidecars, bundles and reference files](../features/sidecars.md): the ONNX host of an exporter,
  the safety check before a tool runs on a payload, the command lines and the reference files.

The [known open items for the exporter overhaul](known-open-items.md) are not a part of the Sidecars
section.
