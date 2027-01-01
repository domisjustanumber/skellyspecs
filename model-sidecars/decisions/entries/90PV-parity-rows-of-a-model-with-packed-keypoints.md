# 90PV — Workflow change: the parity rows of a model with packed keypoints

**Status:** superseded by [5RHF](5RHF-parity-rows-of-a-model-with-class-logits.md), 2027-01-01 (user; PR: pending). It was accepted on 2026-12-25 (user: the parity files of a one-stage pose model store only the 100 rows with the highest score, and the limit of 512 KiB stays; a session chose the rule for a tie).

## Decision

The text is in [Array files](../../model-addition-workflow/parity.md#array-files).

1. For a model with both roles and packed keypoints, `<image key>__raw_rows` holds only the 100
   rows with the highest score, also when the output has 300 rows or fewer. With 100 rows or
   fewer, it holds each row.
2. Rows with the same score go in the order of their index, the lower index first. This applies
   to each choice of the 100 rows with the highest score.
3. Each other model keeps its rule: 100 rows and 200 other rows, or each row of an output with
   300 rows or fewer.
4. The limit of 512 KiB of an array file stays
   ([ADR-5NVK](5NVK-parity-array-file-limit-512-kib.md)).
5. No tool of `tools/` changes: `tools/parity_check.py` does not count the rows.

## Reason

- An output with packed keypoints is wide. With each row of an output of 300 rows and 57
  columns, the raw array of 19 images is above the limit (Evidence).
- The rows after the first 100 have a score that is far below a threshold in use. They add
  size and show nothing of the decode.
- Item 2: without it, a reviewer cannot compute the same rows again.

## Evidence

Secondary, from a message of an Ultralytics-Exporter session of 2026-12-25, not committed
there: for a one-stage pose family with 300 rows of 57 columns and 19 images, the raw array
with each row is 1154 to 1160 KiB for fp32 and 699 to 708 KiB for fp16. With 100 rows it is 389
to 390 KiB and 241 to 244 KiB, before the final arrays. No image has more than 13 rows above
the threshold 0.25, and row 101 has a score of 0.0007 or less.

## Consequences

- This entry and [ADR-5DVQ](5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)
  change the format of the parity file. `parity_format` is 2 for the two changes
  ([ADR-5F2Q](../../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md)).
- An exporter with an open bundle of such a model writes its array files again.

## Alternatives rejected

- A limit of about 1.3 MiB for an array file: the bundle goes in a pull request.
- A rule by the number of columns: the role and the packed keypoints are in the sidecar, and a
  number of columns is a new threshold.
