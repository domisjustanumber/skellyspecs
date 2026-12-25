# Batch-conversion check

The `batch` sub-command checks if the profile `static-batch-v1` converts the batch 3 export of a
family to the batches 1, 2 and 6 ([`common.batch_conversion`](../common/batch-conversion.md);
skellytracker ADR-JAA4). Do it
in step 1b of [phase 1](phase-1-intake.md). It gives the evidence of row G6b of the intake and the
value of `batch_conversion` in the manifest ([Manifest](hand-over.md#manifest)). The tool calls the converter of the
`skellytracker` clone that runs it:
`skellytracker/core/detectors/generic/batch_conversion.py::model_batch_convert`.

## Run the tool

Run `batch` from your repo root, in the environment of your `skellytracker` clone
([Make the two clones](submit-your-work.md#make-the-two-clones)):

```sh
uv run --project <skellytracker> --no-sync python -B <skellytracker>/skellytracker/tests/repo_tools/intake_gate.py batch --fields <fields file> --out <payload folder>/batch
```

- skellytracker pins `onnxruntime` 1.30 as a base dependency. On onnxruntime 1.27 for CPU, two runs of one fp16
  file gave different outputs in one environment, and V5 failed
  (skellytracker ADR-4KW6). A later test on a new 1.27
  environment did not repeat this (skellytracker ADR-N6E8).

- Sync the clone one time: `uv sync --all-extras` in `<skellytracker>`. If the import of skellytracker
  fails, sync it again.
- The command writes no file in the folder. `--no-sync` stops uv from writing `uv.lock` and
  `.venv`. `-B` stops the `__pycache__` files.
- A relative path in the arguments starts at the current folder. An `external` path starts at the
  skellytracker root, as in the manifest.
- `batch` refuses to run in an environment that is not the `.venv` of the folder. The reason: uv
  runs a command with a wrong `--project` path in another environment, with only a warning.
- Do not set `UV_PROJECT_ENVIRONMENT`. Do not add `--active`.
- Until the 2.0.0 pre-release is published, install skellytracker in your own environment only
  from GitHub, at one full commit SHA. Then pin that release
  ([ADR-7MDK](../../decisions/entries/7MDK-exporters-read-and-install-from-github.md)).

## Inputs

- `--fields` is your fields file. `batch` reads its `external` list: each ONNX file of the family,
  with its `size`, `batch`, `precision` and `published`. The tolerance comes from `precision`.
- A family needs each size and each precision at the [verification batches](../common/batch-conversion.md#authoring-guidance). This is
  also true for a family that plans b3 only. [Publishing](validation-and-publishing.md#publishing) gives the two
  exemptions: `batch_forced` and `no_static_reason` (skellytracker ADR-JAA4;
  skellytracker ADR-ESP4). `published` follows [Publishing](validation-and-publishing.md#publishing). Add the
  `dynamic` export if you plan to publish it.
- The verification batches, input A, input B and the tolerance are in
  [Authoring guidance](../common/batch-conversion.md#authoring-guidance) of `common.batch_conversion`
  (skellytracker ADR-JAA4).
- `batch` reads input B from `<out>/inputs/<size>.npy`, one file for each size (`--inputs` gives
  another folder). Your writer code writes it. Its shape is `[6] + input.shape[1:]`. Its dtype is the
  dtype of the graph input (float32 or uint8). For an fp16 graph with a float16 input, `batch` casts
  float32 items to float16. A dim of the graph input that is not a number takes its value from
  input B.

## Steps

| Step | What `batch` does |
|---|---|
| V0 | Applicability, for the whole family. A family with only dynamic files: `not applicable` when the fields give `no_static_reason`, else the pair rule below. A family with no file: `to run` with the reason `missing-verification-batch`. A (size, precision) pair without batch 1, 2, 3 or 6: `not applicable` when the fields give `batch_forced`, else `to run` with the reason `missing-verification-batch`. A family with only b3 files also gets `to run` (skellytracker ADR-JAA4). |
| V0b | It checks that the onnx and onnxruntime of the environment can load each file: `ir_version`, each `opset_import` version and an onnxruntime CPU session. If not: `to run` with the reason `host-runtime-cannot-load`. |
| V1 | It compares the native batch 3 graph with each native batch `N` graph (`differences.json`). This is evidence only. |
| V2 | It makes the fragment `batching.batch_conversion: {profile_id: static-batch-v1}`. |
| V3 | It converts batch 3 to `N` = 1, 2 and 6 with `model_batch_convert`. It records the result `pass`, or the result `fail` with the `ValueError` text. `report.json` holds no summary of the conversion. |
| V4 | It compares each converted graph with the native graph of the same batch. This is evidence only. |
| V5 | Numeric parity on onnxruntime CPU, with input A and the first `N` items of input B: the same output names, dtypes and shapes, with the tolerance of the [Authoring guidance](../common/batch-conversion.md#authoring-guidance). A run in which each output is empty does not count. A converted file that does not run fails V5. A native file that does not run gives `to run` with the reason `host-runtime-cannot-load`. |
| V6 | The dynamic check, for each `dynamic` file. (a) It compares the `dynamic` file with each static file of the same size and precision at the batches 1, 2 and 3 that exists. A missing static file of these batches does not block V6. (b) It runs the `dynamic` file at batch 1 on three items, then at the batches 2 and 3 on the same items. Row `i` must equal the batch 1 output of item `i`. An output with no leading batch dim gets `no check`. If V6 compares no output that is not empty, the result is `to run` with the reason `no-signal`. If `batch` cannot feed the file, the result is `to run` and the reason gives the error. |

The result of V6 does not change the verdict. If V6 does not pass, do not publish the `dynamic`
export. Publish another form that [Publishing](validation-and-publishing.md#publishing) allows, or
fix the export.

## Verdicts

| Verdict | When | Row G6b | Next |
|---|---|---|---|
| `converts` | V3 and V5 pass for each size, precision and `N` | `exact` | Apply [Publishing](validation-and-publishing.md#publishing) (skellytracker ADR-ESP4). With b3, the writer code writes the fragment of `conversion.yaml`. |
| `does not convert` | V3 or V5 fails on a complete set of inputs | `gap` | Leave `batching.batch_conversion` out. Apply [Publishing](validation-and-publishing.md#publishing). Open an issue for a new profile. `differences.json` and `residual-diff.json` are its part 5 evidence. |
| `not applicable` | V0 gives `not applicable`, or you skip the check. Both need `batch_forced` or `no_static_reason`. | `out of scope` | Apply [Publishing](validation-and-publishing.md#publishing). |
| `to run` | A reason: `missing-verification-batch`, `host-runtime-cannot-load` or `no-signal` (each run of a pair is empty) | `unverified` | Write the reason in `batch_conversion_reason`. The reviewer runs the check again ([The session run](hand-over.md#the-session-run)). Apply [Publishing](validation-and-publishing.md#publishing). |

## Output

`batch` writes these files to `--out`. Put the folder in the bundle as `batch/`
([Payload](hand-over.md#payload)):

- `report.json`: the versions of Python, NumPy, onnx and onnxruntime, the skellytracker commit,
  `profile_id`, `S`, the results of V0 to V6 for each file and each `N`, and the verdict;
- `differences.json`: the V1 report of each pair;
- `conversion.yaml`: the fragment, only for `converts`;
- `residual-diff.json`: only for `does not convert`.

`batch` first removes these four files from an earlier run. `batch` does not write input B: your
writer code writes `inputs/<size>.npy` before the run.

The bundle folder `batch/` does not hold the files of input B. It holds `inputs.yaml`, with two
keys ([ADR-492R](../../decisions/entries/492R-the-bundle-holds-the-script-and-the-hashes-of-input-b.md);
[ADR-2GS8](../decisions/entries/2GS8-texts-of-three-workflow-entries-until-the-user-decides.md)):

- `script`: the script that writes the files of input B from public images. The value is the path
  of a file in `batch/`, or a repository, a full commit SHA and a path in that repository.
- `sha256`: a mapping from each file name `<size>.npy` to the SHA-256 of the bytes of that file.

The script must give the same bytes on each run. A reviewer that runs the check writes the files
with the script, compares the SHA-256 of each
file with `inputs.yaml`, and gives the folder to `batch` with `--inputs`. A different hash is not
a failure: another build of a library can give other pixels, as for an input tensor of
[the gate on the reference files](parity.md#the-gate-on-the-reference-files). The reviewer
records the difference and runs the check with the files that its own run of the script gives.
