# 5NVK — The limit of a parity array file is 512 KiB

**Status:** accepted, 2026-12-08 (user).

## Decision

1. A parity array file `parity/<size>.<precision>.npz` must be 512 KiB or smaller. The old limit
   was 256 KiB.
2. `PARITY_LIMIT` of `tools/intake_bundle.py` is `512 * 1024`.
3. The limit of a vector file stays 256 KiB.

The text is in [Reference files](../../model-addition-workflow/parity.md#reference-files).

## Reason

- [Reference files](../../model-addition-workflow/parity.md#reference-files) fixes the arrays,
  the dtypes, the writer and the image set of an array file. The contributor cannot make a file
  smaller. The SimCC outputs of `rtmw-wholebody133` `l-384` have 576 and 768 bins, so its two
  files are more than 256 KiB.
- 512 KiB leaves room for a larger size of a model.

## Evidence

- A workflow finding of OpenMMLab-Exporter for bundle v9 of `rtmw-wholebody133`, reported by
  skellytracker, at skellyspecs `c0d858e`: the standard parity image set with 53 persons, seed 0.
  File sizes, with the limit 262 144 bytes: `m.fp32` 260 611, `l-256.fp16` 259 887, `l-384.fp32`
  265 803, `l-384.fp16` 265 846. Each parity gate passes. This repository did not measure the files.

## Consequences

- skellytracker copies each parity folder to its test fixtures. A file there can now be 512 KiB.

## Alternatives rejected

- **384 KiB.** A later size above 384 px can hit the limit again.
- **Keep 256 KiB, and leave the `l-384` files out of `parity/`.** The model gate then does not
  check the size `l-384`.
- **Fewer persons in a large file.** The image set is the same for each exporter
  ([ADR-Z6JT](../../../decisions/entries/Z6JT-standard-parity-image-set.md)).
