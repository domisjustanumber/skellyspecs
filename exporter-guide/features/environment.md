# Environment and source

Read this page in phase 1, step 7, and in phase 2, step 1. It gives the environments of an exporter
and the rules for the upstream library: what phase 1 installs, what phase 2 adds, and how you pin
the source of each family.

## Rules

- The exporter environment and each CI job run Python 3.13.18
  (skellytracker ADR-0GHT item 1).
- The export environment runs Python 3.13.18 when the upstream library runs on it. When it does not,
  and no other library or route works, the export environment can be an isolated container with an
  older Python. **Stop** and ask the user before you use one. The container must obey these rules
  ([ADR-07DC](../decisions/entries/07DC-export-environment-and-chain-from-the-first-test-run.md),
  which replaces skellytracker ADR-0GHT items 1 and 2 for the export environment):
  - A tracked `Dockerfile` makes it. The base image has a pin by its digest. Each package has a pin
    with `==`.
  - It makes only the ONNX files and the upstream reference values. Each check runs in the
    exporter environment: the graph read, the comparisons, the batch check and the hashes.
  - A decision entry records it, with each version.
- Each dependency has an exact pin (`==`)
  (skellytracker ADR-N6E8 item 1).
- The dependency on skellytracker and the ONNX Runtime rules are in
  [Run the skellytracker tools](../sidecars/README.md#run-the-skellytracker-tools).
- `batch` of `skellytracker/tests/repo_tools/intake_gate.py` runs in the environment of your clone `<skellytracker>`.
  `pack --dry-run` and `fill` run in the environment of your clone `<skellyspecs>`, with its group `specs`. They do not run in your environment ([Commands](sidecars.md#commands)).

## Environments

| Environment | Holds | Phase |
|---|---|---|
| Exporter environment | Python 3.13.18, skellytracker (with its ONNX Runtime 1.30.0), the kit tools, the sidecar writer, the tests. | 1 |
| Export environment | Python 3.13.18, or the container of [Rules](#rules); the upstream library and its framework (for example torch), the export code of the adapters, the upstream inference of the parity run. | 2 |
| EP packs | The plugin EP packs `cuda` and `trt-rtx` of skellytracker, installed with `skellytracker-eps install cuda` and `skellytracker-eps install trt-rtx`. Only on a system with an NVIDIA GPU. | 2, for the fp16 GPU placement check |
| The environments of the two clones | The `.venv` of each clone ([Make the two clones](../../model-sidecars/model-addition-workflow/submit-your-work.md#make-the-two-clones)). | 2, for `batch`, `fill`, `pack --dry-run` and the PRs |

- The export environment can be the exporter environment, when the versions agree. When the upstream
  library needs other versions of a shared package (for example `onnx` or `numpy`), use a second
  environment with its own `pyproject.toml` and `uv.lock`. Record the choice in your decision log.
- An export environment must not run an ONNX file for a value of a check, a comparison, a report
  or a bundle. The exporter environment runs skellytracker, the parity comparisons and each check,
  and the rule against an `onnxruntime*` dependency
  ([Run the skellytracker tools](../sidecars/README.md#run-the-skellytracker-tools)) applies to it.
  A second export environment can hold each package that the upstream exporter needs, also
  `onnxruntime`. It makes only the ONNX files and the upstream reference values
  ([ADR-9FK6](../decisions/entries/9FK6-onnxruntime-in-a-second-export-environment.md)).
- The ONNX file of the export environment must load in the ONNX Runtime of skellytracker. The
  `batch` check refuses a file that its onnx and onnxruntime cannot load (V0b of
  [Batch-conversion check](../../model-sidecars/model-addition-workflow/batch-conversion-check.md#steps)).
- Phase 2 installs no dataset and no scorer, except the images of the parity run and the labelled
  validation set of a score-map fit.

## Source of a family

1. Find the upstream repository and the package of the library. Pin the version. Give the full
   40-character SHA of the upstream commit with its tag
   ([Sources](../../model-sidecars/model-addition-workflow/rules.md#sources)).
2. Take each (config, checkpoint) pair from the upstream metafile or model index of the library.
   Record the config path, the checkpoint URL and the SHA-256 of the checkpoint file.
3. Load each checkpoint with the upstream API, with a strict load: each key of the checkpoint must
   match a parameter of the model. **Stop** when a key is missing or unexpected.
4. Name the upstream call that gives the reference output of a known image. Parity uses it
   ([Parity](../../model-sidecars/model-addition-workflow/parity.md#parity)). **Stop** and ask the
   user when the upstream library cannot run its own inference.
5. A published upstream ONNX file can be the raw export of a family only when the user approves it.
   Record its URL and its SHA-256. The download and the hash check are then the first steps of the
   export chain.
6. Record the source of each family as a decision entry: the library, the version, the commit, each
   (config, checkpoint) pair and the export route.

## Done when

- The exporter environment runs Python 3.13.18. The export environment runs it too, or it is a
  container of [Rules](#rules). Each dependency has an exact pin.
- The exporter environment has no `onnxruntime*` dependency.
- No value of a check, a comparison, a report or a bundle comes from an ONNX file that an export
  environment ran.
- Each family has a decision entry for its source.
- A strict load of each checkpoint passed.
