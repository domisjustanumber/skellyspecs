# GAZ1 — A repaired camera file gets its index

**Status:** absorbed into
[`SPEC.md#12-writing-crashed-files-and-repair`](../../SPEC.md#12-writing-crashed-files-and-repair),
[`conformance.md#writing-crashed-files-and-repair-section-12`](../../conformance.md#writing-crashed-files-and-repair-section-12), 2026-12-28 (local commit; was accepted, 2026-12-28 (user: a repair must make a file that is as good as one with a normal end; the details are the choice of the agent)).

## Decision

This entry changes item 3 of [ADR-B6WH](B6WH-repair-equal-pair-cut-and-no-normal-end.md) for camera files. Its other
items stay, and its rule for audio files stays: a repair writes no `mfra` box.

1. A repair ends a camera file as its writer ends it at a normal end: Cues, the size of the Segment, the
   SeekHead and the Duration. SFF-917 gives the steps.
2. The repair changes only these bytes before its cut: the size of the Segment, the room for the SeekHead,
   the room for the Duration, the size of the last Cluster when the cut is inside it, and each CRC-32 that covers
   one of them. No block moves, so each `byte_offset` of the sidecar stays correct.
3. A reader accepts a repaired camera file with a normal end and with no normal end.
4. The version of the format does not change here, as in [ADR-MZ9S](MZ9S-the-first-table-value-of-an-annotated-jpeg-can-be-8.md) item 2.

## Reason

- Without the index, another program must read the whole file to find a frame, and it shows no length.
- The old reason was that these writes change bytes before the cut. They change only bytes that the writer
  left free for this purpose, and the size and the checksum of one Cluster.
- A repair that stops in the middle does no harm: a new repair cuts at the same block and writes the same bytes.

## Consequences

- The repair tests of the suite and the folder G06 still have the old rule. They change after gate 1.
- A program that pins an older commit keeps the old rule until it moves its pin.

## Evidence

One run on 2026-12-28 of [`trial.py`](../scripts/repair-index/trial.py) with FFmpeg 9.0.2:
`python trial.py <results> <camera file>:<blocks to keep> ...`. For each file, the script checks that the
frames are the same, that no block moved, that a seek works, that FFmpeg gives no warning, that each CRC-32 of a
Cluster and of Info is correct, and that a second repair gives the same bytes. Each file passed.

| Input | Blocks kept |
|---|---|
| 3 files with the bytes that a killed skellymedia writer leaves: JPEG, all-intra H.264, 15-frame H.264 | 25 of 25 |
| 1 file of the PyAV recorder of skellycam, copied before its normal end | 39 of 39 |
| The 3 camera files of G05 `audio_torn_fragment` | 9 of 20, 15 of 15 and 17 of 17; 2 cuts are inside a Cluster |
| The 3 camera files of G19 | 22 of 40; each cut is inside a Cluster |

The first 4 files were made for the run and are not kept.

## Alternatives rejected

- **No index (the old rule).** The repaired file stays worse than a normal one for its whole life.
- **A copy of the file with a new container.** It moves each block, so each row of the sidecar must change too.
- **No index when the cut is inside a Cluster.** Two kinds of repaired files, to save the change of one size and one checksum.

## Open work

See [open-work.md](../open-work.md).
