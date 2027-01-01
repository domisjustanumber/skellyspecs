# 5RHF — Workflow change: the parity rows of a model with a `class_logits` output

**Status:** absorbed into [`parity.md#array-files`](../../model-addition-workflow/parity.md#array-files), [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: "Q175,176,177 yes", to three questions, one of them for this change; PR: pending). The user confirmed item 1. A session wrote item 2. To confirm: item 2.

## Decision

The text is in [Array files](../../model-addition-workflow/parity.md#array-files).

1. For an `object_detector` model with a `class_logits` output, `<image key>__raw_rows` holds only
   the 100 rows with the highest score, also when the output has 300 rows or fewer. With 100 rows or
   fewer, it holds each row.
2. The score of a row is its highest class score: the largest value of all class columns, after the
   activation of the sidecar.
3. These rules of [ADR-90PV](90PV-parity-rows-of-a-model-with-packed-keypoints.md) stay, under the
   same heading: a model with both roles and packed keypoints also holds only these 100 rows; rows
   with the same score go in the order of their index, the lower index first; and each other model
   holds 100 rows and 200 other rows, or each row of an output with 300 rows or fewer.
4. The limit of 512 KiB of an array file stays
   ([ADR-5NVK](5NVK-parity-array-file-limit-512-kib.md)).

## Reason

- The question, 2027-01-01: "Can models like RF-DETR store just their 100 best detections in the test
  results file?" The answer: "Q175,176,177 yes".
- An output with a column for each class is wide. With each of its 300 rows, the file is above the
  limit of 512 KiB.
- For RF-DETR, the rows that are cut have a score far below `min_score`. They show nothing of its decode.
- Item 2: a row has many class scores. Without it, two people can choose other rows.

## Consequences

- This entry supersedes ADR-90PV. Its rules stay (item 3).
- `parity_format` stays 2: no program release read the value 2
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)
  item 4). An exporter with an open bundle of such a model writes its array files again.
- The raw check no longer sees a fault that changes only the cut rows, for example a low row that
  the package raises. The check of the final rows still finds it when the row comes above
  `min_score`.
- `tools/parity_check.py` does not count the rows. No tool changes.

## Evidence

Secondary, from a message of 2027-01-01, with no script committed here: the 8 files of RF-DETR (4
sizes, fp32 and fp16), 13 images of the standard set and the flat image, the raw arrays `dets` and
`labels`, compressed.

| Rows | fp32, KiB | fp16, KiB |
|---|---|---|
| 300 | 1331 to 1338 | 721 to 728 |
| The best 100 | 450 to 451 | 254 to 255 |

The highest score of a row that is cut is 0.136 or less, and `min_score` is 0.5. These sizes do not
have the final arrays.

## Alternatives rejected

- A larger limit for an array file: the bundle goes in a pull request.
- The same rule for each model: the other 200 rows are useful where they fit.
