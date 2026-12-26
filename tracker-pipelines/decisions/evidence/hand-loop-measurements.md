# Measurements of the hand pipelines on one recording

These numbers are evidence for
[ADR-W7YW](../entries/W7YW-the-tracked-hand-pipeline-is-form-a.md) and
[ADR-2JKJ](../entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md).

- Source: secondary. A Qualcomm-Exporter session reported them on 2026-12-25 (its entries GHE4,
  6NR1 and V9X8). The skellyspecs session did not read that repository, and git does not track
  the scripts here. No number here decides a rule of the spec.
- Data: one recording with 3 views of 1,108 frames each and one main person, and 800 images of
  COCO val2017 with 8 frames each. The values with ` / ` are for the three views.
- The recording has no labels. A count does not show which hands are correct.
- Each table comes from one run. No spread is known. skellytracker did not run, and no MediaPipe
  run exists: the 2020 graph here is a port of its source by that session.
- A break is the end of a track before the end of the recording. The jitter is the median
  distance of the wrist between two frames of one track, in pixels.

## The pipeline text against the 2020 graph

The run used the three reference modules of skellyspecs at 0efe4d9, with glue between the nodes
that the exporter session wrote from the text. It had the weighted merge and the replicate
border.

| | 3 views | val2017 |
|---|---|---|
| Frames with other boxes, other hands or another detector decision, without the zero rectangle | 0 of 3,324 | 0 of 6,400 |
| Longest list after the union | 3 | 3 |
| Frames with a hand of size 0, with the zero rectangle | 36 / 25 / 40 | 415 of 6,400 |
| Frames with other real hands, with the zero rectangle | 7 / 19 / 8 | 97 of 6,400 |

The zero rectangle changes the real hands because a hand of size 0 in the list can stop the
detector. The 2020 graph sets the option for it at
[`multi_hand_detection_cpu.pbtxt:172`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/multi_hand_detection_cpu.pbtxt#L172).

## Tracked against untracked

| | Hard NMS, constant border | Weighted merge, replicate border |
|---|---|---|
| Tracked, frames with more than 2 hands | 19 / 26 / 36 | 47 / 30 / 32 |
| Untracked with the union, frames with more than 2 hands | 98 / 56 / 12 | 105 / 56 / 12 |
| Untracked without the union, frames with more than 2 hands | 254 / 67 / 47 | 255 / 67 / 46 |
| Tracked, jitter | 2.33 / 3.38 / 2.69 | 2.46 / 3.29 / 2.77 |
| Untracked, jitter | 3.70 / 4.33 / 4.46 | 3.55 / 4.29 / 3.83 |

With the hard NMS and the constant border:

- The detector of the tracked pipeline runs on 42 / 41 / 41 % of the frames.
- The limit 3 of the tracked union against the limit 2: 19 / 26 / 36 frames with 3 hands against
  none, and 626 / 624 / 623 frames with 2 hands against 616 / 636 / 627.
- The third row of the tracked union holds a box in 74 / 64 / 74 of the 1,108 frames.
- Untracked with the union against without: 528 / 595 / 627 frames with 2 hands against
  443 / 600 / 616. Frames with 0 hands: 153 / 58 / 118 against 132 / 58 / 113. Hands of the
  first view: 1682 against 1974.
- A tracked loop with `keep: first` and 4 rows, as the current hand graph of MediaPipe has it,
  but with no removal of duplicates: 365 / 290 / 257 frames with more than 2 hands.
- The zero rectangle on val2017 (2 hands): 432 of 6,400 frames have such a hand, and in 173
  frames the detector is off while one is in the list. Its 21 points are all at (0, 0).

## Which palm stays in the untracked pipeline

One run with the weighted merge and the replicate border. The limit is 4, and two ROI boxes
overlap when their IoU is above 0.5. The palms are one list in descending score.

| | No union | Union, the lower score stays (`keep: last`) | Union, the higher score stays |
|---|---|---|---|
| Frames with more than 2 hands | 255 / 67 / 46 | 105 / 56 / 12 | 105 / 56 / 16 |
| Hands | 1982 / 1784 / 1714 | 1705 / 1757 / 1651 | 1724 / 1756 / 1652 |
| Breaks | 198 / 95 / 81 | 162 / 89 / 73 | 134 / 89 / 69 |
| Jitter | 4.76 / 5.41 / 4.68 | 5.20 / 5.52 / 4.76 | 4.69 / 5.44 / 4.66 |
| Jitter, 95 % | 29.5 / 30.5 / 22.8 | 33.1 / 35.4 / 28.2 | 22.3 / 31.6 / 22.9 |

- The column "the higher score stays" removes a candidate when it overlaps a candidate that
  stays. The other reading, a candidate goes when it overlaps an earlier candidate, also one
  that went, gives other boxes in 15 / 0 / 1 frames.
