# Repository layout and boundaries

Read this page in phase 1, step 7, and again before your first export in phase 2. It gives the
folders of an exporter repository and the rules at its boundaries. It does not describe functions.

## Folders

One repository can export more than one family. The names below are proposals. Record your names
in your decision log.

| Folder | Content |
|---|---|
| `AGENTS.md`, `CLAUDE.md`, `CITATIONS.md`, `kit.toml`, `decisions/`, `tools/`, `.agents/skills/` | From the bootstrap kit ([Phase 1: bootstrap](../phases/phase-1-bootstrap.md)) |
| `.claude/skills/` | A link to `.agents/skills/`, or a copy on Windows. `tools/link_skills.py` of the kit makes it. Git ignores it. Do not edit it. |
| `research/` | The research module of the kit, with its log `research/decisions/` ([Kit values](../scaffold/kit-values.md#questions-of-the-kit)) |
| `<package>/` | The Python package of the exporter. Its name is the `source.name` of each sidecar ([`source` and hashes](../../model-sidecars/model-addition-workflow/validation-and-publishing.md#source-and-hashes)). |
| `<package>/families/<family>/` | The adapter of one family: the export of the upstream model, the graph changes that the user approved, and the values that the writer needs |
| `<package>/export/` | The export chain that all families share: the raw export, the fp16 file, the batch files, the hashes ([Export chain](../features/export-chain.md)) |
| `<package>/sidecar/` | The sidecar writer code. It writes each sidecar and each fragment. |
| `<package>/parity/` | The parity scripts and the code that writes the reference files `parity/` |
| `decisions/scripts/` | The evidence scripts that your decision entries name. The kit `AGENTS.md` gives the rule: a script goes in `scripts/` of the log that holds its entry. |
| `tests/` | The tests of the exporter |
| `exports/` | The export root. It holds `detectors/...` in the storage layout ([Path](../../model-sidecars/model-addition-workflow/sidecar-files.md#path)). Git ignores the ONNX files. |
| A folder for the payload drafts | The working drafts of your bundles ([Payload drafts](../features/sidecars.md#payload-drafts)) |
| `plans/` | Your local notes and progress. Git ignores it. |

- The environment of the upstream library can be a second environment, for example a second
  `pyproject.toml` in its own folder, or a container with its `Dockerfile` in its own folder.
  [Environment](../features/environment.md) gives the rules.
- An exporter has no host preprocessing, no host decode and no ONNX session code of its own for a
  spec section. The ONNX host is the package of skellytracker
  ([The ONNX host](../features/sidecars.md#the-onnx-host)).

## Boundaries

- **Plain data between parts.** An adapter gives plain values to the export chain and to the writer:
  numbers, strings, lists and paths. The writer does not import the upstream library.
- **One adapter for each family difference.** Put a fact of one family in its adapter. Do not put an
  `if` on a family name in the export chain or in the writer.
- **The upstream library stays in the export environment.** Only the adapter and the parity script
  import it.
- **skellytracker.** Import only the public calls of the package that the folder rows of
  `../freemocap/skellytracker/skellytracker/AGENTS.md` name. Do not import a private module (a name
  that starts with `_`). Do not import a file of `tools/` or `specs/` of the checkout: run the
  tools as commands ([Commands](../features/sidecars.md#commands)).
- **A change of skellytracker.** You never change the checkout. From the 2.0.0 pre-release, a
  needed change of the package code is `skellytracker.patch` in a proposal bundle
  ([Patches](../../model-sidecars/model-addition-workflow/hand-over.md#patches)). Before the
  pre-release, stop and ask the user.
- **The bootstrap kit.** The kit files take changes only through the sync of the kit. Follow the kit
  procedure for a local change.

## Done when

- Each family has one adapter folder, and the export chain and the writer name no family.
- No exporter file implements a spec section on the host side.
- No exporter file imports a private module of skellytracker or a file of its `tools/`.
