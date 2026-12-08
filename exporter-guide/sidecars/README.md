# Sidecar exporter guide

This guide gives the rules that exporters follow when they write sidecars. An exporter is a repo
that makes ONNX files and writes their sidecars.

This folder is the sidecar part of the [exporter guide](../README.md). The guide is not complete:
phase 3 is not written. The rules in this folder are complete, and they apply now.

The [sidecar spec](../../model-sidecars/README.md) is normative for the meaning of a sidecar. The
[model addition workflow](../../model-sidecars/model-addition-workflow/README.md) is normative for the
process: it tells how to apply the spec to a new model, and how to request a spec change. That
workflow is the same for each contributor. It also holds the rules for the sidecar files, the
validation and the publishing. This guide is normative for the rules that it adds for exporters: the
block for the exporter `AGENTS.md` and the checkout steps. It does not change the meaning of the
spec. If this guide and the spec do not agree, the spec is correct.

## How to use this guide

- skellytracker sessions do not change exporter repos. They can read them. The exporters will be
  overhauled soon, and each overhaul adopts this guide. (Decided by the user on 2026-10-22.)
- Only skellytracker sessions write the skellytracker repo. The only exception: an exporter agent
  writes the new version folders of its own bundles in `intakes/` of the checkout
  ([Hand-over bundles](../../model-sidecars/model-addition-workflow/hand-over.md);
  skellytracker ADR-ZXD7). There is no spec freeze.
- An exporter overhaul copies the fenced block of
  [The block for the exporter `AGENTS.md`](#the-block-for-the-exporter-agentsmd) into the exporter's
  `AGENTS.md`. It copies the block without change, and fills in only the commit of the source line.
  Do not copy the [Sidecars](#sidecars) section. The block tells the agents of that exporter to read
  the Sidecars section here before each sidecar task, and to follow the model addition workflow.
- Before its overhaul, an exporter agent runs the workflow only when the user asks. Then it writes only
  the files of its bundles, unless the user permits more.
- The Sidecars section names each file by its path in the `skellyspecs` checkout or in the skellytracker checkout, in a code span. It has
  no relative Markdown links, because exporter agents open its paths from the root of the exporter
  repo. The block for the exporter `AGENTS.md` has no relative links, because relative links break
  when the block is copied to another repo. For the same reason, the change proposal template and
  the model intake template have no relative links to other files
  (skellytracker ADR-ESP4).
- These paths in the Sidecars section start at the root of the exporter repo. The exporter repos
  and the `freemocap` folder must be in the same parent folder.
- When the block changes here, the exporters copy it again. A change of the Sidecars section needs no
  copy, because the agents read the section here.
- Two skills wrap the model addition workflow for exporter agents:
  [`author-sidecar`](../../.claude/skills/author-sidecar/SKILL.md) for workflow phase 1 and the
  reference-implementation step, and
  [`propose-sidecar-change`](../../.claude/skills/propose-sidecar-change/SKILL.md) for workflow phase 2. The
  skills give the steps, the inputs, the outputs and the stop points. They link to the workflow and
  to this guide for the rules. The model addition workflow stays the full workflow.

The decisions behind this guide:

- skellytracker ADR-0013: section IDs, rule IDs, reference
  implementations and test vectors. skellytracker ADR-TA0G superseded it.
  skellytracker ADR-8DSW supersedes TA0G.
  It gives the vector cases and the reference modules.
- skellytracker ADR-0014: the spec lifecycle, the `vNEXT` rule and the
  new-model workflow. The workflow headings
  [Stages](../../model-sidecars/model-addition-workflow/README.md#stages) and
  [Publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#publishing)
  state its rules now. skellytracker ADR-FADS superseded it.
  skellytracker ADR-ZXD7 supersedes FADS.
- skellytracker ADR-0016: sidecar catalogs: `source`, reference
  hashes, roots, discovery and the capability check.
  skellytracker ADR-0QKK supersedes it. The spec text for exporters is in
  [`common.identity`](../../model-sidecars/common/identity.md#fields) (`source`),
  [`format.composition`](../../model-sidecars/format/composition.md#reference-hashes) (the reference hashes and the bytes
  of a file) and
  [`common.sizes_and_artifacts`](../../model-sidecars/common/sizes-and-artifacts.md#sizessizeonnxbatch_artifacts) (the
  artifact hashes and the placeholder). The rule for each contributor is
  [`source` and hashes](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#source-and-hashes)
  in the model addition workflow.
- skellytracker ADR-X64Y: the model addition workflow
  is in `model-sidecars/model-addition-workflow/`, with the rules for the sidecar files, the
  validation and the publishing. This guide is in the draft folder `exporter-guide/`.

The spec is split into section files under `model-sidecars/`. The only entry point is
[`model-sidecars/README.md`](../../model-sidecars/README.md). Its
[section map](../../model-sidecars/README.md#section-map) lists each section ID and its file
(skellytracker ADR-CN15). The
sections and headings that this guide uses most:
[`input.resize`](../../model-sidecars/common/input.md#inputresize), [`sizes`](../../model-sidecars/common/sizes-and-artifacts.md#sizes),
[Storage layout](../../model-sidecars/format/file-layout.md#storage-layout),
[Schema versioning](../../model-sidecars/format/versioning.md),
[Validation rules](../../model-sidecars/README.md#validation-rules) (the validation index),
[Considered and deliberately not added](../../model-sidecars/changelog.md#considered-and-deliberately-not-added) and
[Reference examples](../../model-sidecars/examples/README.md), with the provenance of each example in
[`inventory.yaml`](../../model-sidecars/inventory.yaml).
The templates are [model intake](../../model-sidecars/templates/model-intake.md) and
[change proposal](../../model-sidecars/templates/change-proposal.md).

## Run the skellytracker tools

These rules are in skellytracker ADR-JAA4 item 4 and
skellytracker ADR-6J8E item 1.

- The rule now: run the `batch` sub-command of the hand-over tool from the skellytracker checkout,
  in the skellytracker environment of the checkout
  ([Batch-conversion check](../../model-sidecars/model-addition-workflow/batch-conversion-check.md#batch-conversion-check)).
  The user syncs the checkout one time with `uv sync --all-extras`. The command writes no file in
  the checkout:

  ```sh
  uv run --project ../freemocap/skellytracker --no-sync python -B ../freemocap/skellytracker/tools/intake_gate.py batch <args>
  ```

- Each command of `tools/intake_bundle.py` and `fill` of `tools/make_vectors.py` require `--root`,
  the hand-over folder `intakes/` of the checkout
  (skellytracker ADR-0GHT item 3).
  [Commands](../features/sidecars.md#commands) lists the command lines and their homes.
- The exporter environment runs Python 3.13.18. The export environment of an upstream library can
  be a container with an older Python ([Environment](../features/environment.md#rules)).
- Until the 2.0.0 pre-release is published, the exporter takes skellytracker from the local
  checkout (a user ruling of 2026-11-23). The form is a uv path source with no version:

  ```toml
  requires-python = "==3.13.18"
  dependencies = ["skellytracker"]

  [tool.uv.sources]
  skellytracker = { path = "../freemocap/skellytracker", editable = false }
  ```

  After each `uv sync`, run `git -C ../freemocap/skellytracker status --porcelain`. It must list
  no file that the sync wrote. If it lists one, stop and ask the user. When the checkout moves to a
  new commit, run `uv sync --reinstall-package skellytracker`, and write the new commit in each new
  intake. A plain `uv sync` keeps the old build of the package
  ([ADR-8EAB](../decisions/entries/8EAB-corrections-of-the-guide-from-a-review.md) item 1).
- **One pin for a pass** ([ADR-7JSR](../decisions/entries/7JSR-one-pin-of-each-checkout-for-a-pass.md)). At the start of phase 2, record one skellytracker
  commit and one `skellyspecs` commit in your progress file and in a decision entry.
  - The `skellyspecs` commit is the `commit` of `[skellyspecs_pin]` in
    `../freemocap/skellytracker/kit.toml`. When your `skellyspecs` checkout is at another commit,
    run `git -C ../freemocap/skellyspecs diff --stat <pin> HEAD -- model-sidecars/`. It must list no
    file. Write the result in the intake. If it lists a file, stop and ask the user.
  - Then run `uv sync --reinstall-package skellytracker`.
  - Before each parity run, each run of your writer code and each `batch` run, check the two
    checkouts. `git -C <checkout> rev-parse HEAD` must give the recorded commit, and
    `git -C <checkout> status --porcelain` must list no file. If not, stop and ask the user.
  - Each record of the pass gives these two commits.
- From the 2.0.0 pre-release, each exporter adds the pre-release as a dependency with an exact pin,
  in place of the path source. It runs that release as its ONNX host
  (skellytracker ADR-6J8E item 1;
  skellytracker ADR-N6E8):

  ```toml
  requires-python = "==3.13.18"
  dependencies = ["skellytracker==<pre-release>"]
  ```

  `<pre-release>` is the version of the 2.0.0 pre-release. The pre-release is not published today.
  Each dependency of the exporter has an exact pin (`==`), with no range. Pin each package that the
  exporter shares with skellytracker to its version in the `uv.lock` of the checkout or of the
  release. skellytracker brings ONNX Runtime 1.30.0:
  `onnxruntime` on Linux and macOS, and `onnxruntime-windowsml` on Windows. Do not add
  `onnxruntime`, `onnxruntime-windowsml`, `onnxruntime-gpu` or `onnxruntime-directml` to the
  exporter. For a GPU,
  install a plugin EP pack with `skellytracker-eps install cuda` or
  `skellytracker-eps install trt-rtx`. The packs need CUDA 13 and an NVIDIA GPU of the Turing
  generation or newer.
- The exporter host code for the spec sections then retires. A section that the release does not
  implement is a gap. Its proposal holds `skellytracker.patch`
  ([Patches](../../model-sidecars/model-addition-workflow/hand-over.md#patches)).

## The block for the exporter `AGENTS.md`

Copy the text inside the fence into the exporter's `AGENTS.md`, after section 4. Replace `<commit>`
with the commit of the `skellyspecs` checkout. Make no other change. The block must have fewer
than 2,000 characters.

```markdown
## Sidecars

Source: `../freemocap/skellyspecs/exporter-guide/sidecars/README.md`, skellyspecs commit `<commit>`.
Do not change this section here. Copy it again when the source changes.

- The sidecar spec is in the checkout `../freemocap/skellyspecs`. Read it there, read-only. Do not
  change a file there or in `../freemocap/skellytracker`. The only exception: the new version
  folders of your own bundles in `intakes/` of skellytracker. Read
  `../freemocap/skellyspecs/model-sidecars/model-addition-workflow/hand-over.md`.
- Run the batch check in the checkout environment:
  `uv run --project ../freemocap/skellytracker --no-sync python -B ../freemocap/skellytracker/tools/intake_gate.py batch ...`.
  Until the 2.0.0 pre-release, take skellytracker from the checkout. Then pin the pre-release.
- To add a pipeline file or to change a node type, follow
  `../freemocap/skellyspecs/tracker-pipelines/contributions.md`.
- Before each sidecar task, read the section "Sidecars" of
  `../freemocap/skellyspecs/exporter-guide/sidecars/README.md`. Follow the workflow in
  `../freemocap/skellyspecs/model-sidecars/model-addition-workflow/README.md`.
- For workflow phase 1, use the skill
  `../freemocap/skellyspecs/.claude/skills/author-sidecar/SKILL.md`. For workflow phase 2, use
  the skill `../freemocap/skellyspecs/.claude/skills/propose-sidecar-change/SKILL.md`.
- The spec is normative. Do not change its meaning in docs or code.
- If a model property does not map exactly to the spec, do not use an approximate mapping. Write a
  change proposal and stop.
- Cite primary evidence: an upstream file and line, an upstream config key, or a read of the ONNX
  graph. Mark each secondary source `(secondary)`.
- Do not publish a sidecar to a shared or remote root before a final skellytracker release loads
  its `schema_version` ("Publishing" in
  `../freemocap/skellyspecs/model-sidecars/model-addition-workflow/validation-and-publishing.md`).
```

## Sidecars

The Sidecars section is split into these files:

- [Where to read the spec](where-to-read.md): the two checkouts and the skellytracker branch
- [Model addition workflow](../../model-sidecars/model-addition-workflow/README.md): reading the spec,
  the rules, phases 1 to 3, parity, the mapping hints and the reference implementations. It is in
  `../freemocap/skellyspecs/model-sidecars/model-addition-workflow/`.
- [Sidecar files](../../model-sidecars/model-addition-workflow/sidecar-files.md): Independence,
  Sidecar YAML, Path. It is in the model addition workflow.
- [Validation and publishing](../../model-sidecars/model-addition-workflow/validation-and-publishing.md):
  Validation, Opset and GPU placement, Publishing, `source` and hashes. It is in the model
  addition workflow.
- [Hand-over bundles](../../model-sidecars/model-addition-workflow/hand-over.md): the bundles in
  `intakes/`, the commands `pack` and `list` of `tools/intake_bundle.py`, the states and the
  responses. [Batch-conversion check](../../model-sidecars/model-addition-workflow/batch-conversion-check.md)
  gives the `batch` command. [Reference files](../../model-sidecars/model-addition-workflow/parity.md#reference-files)
  gives the `parity/` folder of a `model` bundle and the gate on it. They are in the model addition
  workflow.
- [Sidecars, bundles and reference files](../features/sidecars.md): the ONNX host of an exporter,
  the safety check before a tool runs on bundle content, the command lines and the reference files.

The [known open items for the exporter overhaul](known-open-items.md) are not a part of the Sidecars section.
