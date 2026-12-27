# 492R — Workflow change: the bundle holds the script and the hashes of input B

**Status:** superseded by [2GS8](../../model-sidecars/decisions/entries/2GS8-texts-of-three-workflow-entries-until-the-user-decides.md), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: the bundle holds the script and a hash of each file, and not the files; a session chose the keys of `inputs.yaml` and items 3 and 4). On 2026-12-26 the user accepted these parts, with the last sentence of item 4 as ADR-2GS8 changes it (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry and ADR-2GS8; PR: pending).

## Decision

The text is in [Output](../../model-sidecars/model-addition-workflow/batch-conversion-check.md#output).

1. The bundle folder `batch/` does not hold the files `inputs/<size>.npy` of input B.
2. It holds `inputs.yaml` with two keys. `script` is the script that writes the files from public
   images: a path in `batch/`, or a repository, a full commit SHA and a path. `sha256` maps each
   file name `<size>.npy` to the SHA-256 of its bytes.
3. The script must give the same bytes on each run.
4. A reviewer that runs the check writes the files with the script, compares each hash, and gives
   the folder to `batch` with `--inputs`. When a hash is different, the reviewer requests changes.
5. The host tool does not change: `batch` reads `<out>/inputs/<size>.npy`, or the folder of
   `--inputs`. `tools/intake_bundle.py` does not change: it does not read the folder `batch/`.
6. The row of input B of `templates/model-intake.md` names `batch/inputs.yaml`.

## Reason

- Input B of one size holds 6 preprocessed images. For a float32 input of 640 by 640 pixels, one
  file has about 29 MB. A bundle goes in a pull request.
- The files are copies of images. A script and public images give the same evidence, and a hash
  shows that the reviewer has the bytes of the author.

## Consequences

- Each exporter writes `batch/inputs.yaml` and keeps its script in the bundle or in a commit.
- A bundle that is open and holds `batch/inputs/` removes the folder and adds `inputs.yaml`.
- Session choice, not asked: item 4 lets the reviewer request changes when a hash is different.

## Alternatives rejected

- The files in the bundle: the size, and copies of images in a repository.
- A script with no hash: the reviewer cannot tell a different input from a different result.

_Edited 2026-12-25 (this branch): link repair._
