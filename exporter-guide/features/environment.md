# Environment and source

Read this page in phase 1, step 7, and in phase 2, step 1. It gives the environments of an exporter
and the rules for the upstream library: what phase 1 installs, what phase 2 adds, and how you pin
the source of each family.

## Rules

- Each environment runs Python 3.13.18: the exporter environment, the export environment, a
  container and a CI job. No tool keeps a path for an older Python
  (skellytracker ADR-0GHT item 1).
- When a library does not run on Python 3.13, use another library or another route. Do not keep an
  older Python for it
  (skellytracker ADR-0GHT item 2).
  **Stop** and ask the user when you find no route.
- Each dependency has an exact pin (`==`)
  (skellytracker ADR-N6E8 item 1).
- The dependency on skellytracker and the ONNX Runtime rules are in
  [Run the skellytracker tools](../sidecars/README.md#run-the-skellytracker-tools).
- `batch` of `tools/intake_gate.py` runs in the environment of the skellytracker checkout.
  `pack --dry-run` and `fill` run in the environment of the `skellyspecs` checkout, with its
  group `specs`. They do not run in your environment ([Commands](sidecars.md#commands)).

## Environments

| Environment | Holds | Phase |
|---|---|---|
| Exporter environment | Python 3.13.18, skellytracker (with its ONNX Runtime 1.30.0), the kit tools, the sidecar writer, the tests. | 1 |
| Export environment | Python 3.13.18, the upstream library and its framework (for example torch), the export code of the adapters, the upstream inference of the parity run. | 2 |
| EP packs | The plugin EP packs `cuda` and `trt-rtx` of skellytracker, installed with `skellytracker-eps install cuda` and `skellytracker-eps install trt-rtx`. Only on a system with an NVIDIA GPU. | 2, for the fp16 GPU placement check |
| The checkout environment | The `.venv` of `../freemocap/skellytracker`. The user syncs it. You never change it. | 2, for `batch` and `pack --dry-run` |

- The export environment can be the exporter environment, when the versions agree. When the upstream
  library needs other versions of a shared package (for example `onnx` or `numpy`), use a second
  environment with its own `pyproject.toml` and `uv.lock`. Record the choice in your decision log.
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

- Each environment runs Python 3.13.18, and each dependency has an exact pin.
- The exporter has no `onnxruntime*` dependency.
- Each family has a decision entry for its source.
- A strict load of each checkpoint passed.
