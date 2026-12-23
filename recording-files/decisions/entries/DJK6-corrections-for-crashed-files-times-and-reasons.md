# DJK6 — Corrections for crashed files, times and reasons

**Status:** absorbed into [`SPEC.md#section-12-continued-a-media-file-with-no-block-or-fragment`](../../SPEC.md#section-12-continued-a-media-file-with-no-block-or-fragment), [`SPEC.md#12-writing-crashed-files-and-repair`](../../SPEC.md#12-writing-crashed-files-and-repair), [`SPEC.md#11-clocks-the-fit-and-reader-timing`](../../SPEC.md#11-clocks-the-fit-and-reader-timing), [`SPEC.md#7-csv-timing-sidecars-common-rules`](../../SPEC.md#7-csv-timing-sidecars-common-rules), [`SPEC.md#9-audio-file`](../../SPEC.md#9-audio-file), [`SPEC.md#20-opening-a-folder`](../../SPEC.md#20-opening-a-folder), [`SPEC.md#23-the-reader-result`](../../SPEC.md#23-the-reader-result), [`SPEC.md#4-the-take-folder-layout-and-names`](../../SPEC.md#4-the-take-folder-layout-and-names), 2026-12-23 (on `main`; was accepted, 2026-12-23 (user: approved the changes of the review of 2026-12-23)).

## Decision

The user approved the change of each point. The mark "choice" shows a detail that the review left open.

1. A media file with no complete block or fragment has an "end of the header". `torn_bytes` counts from
   it, and a repair cuts there. With no complete header, the offset is 0, also for a file of 0 bytes.
   The repaired sidecar has the `# repair` line and the `# end` line (SFF-910).
2. A sidecar in which no row has a time gets no fit line. This applies also to a normal end with 0 rows
   (SFF-775).
3. A finished sidecar with a row with a wrong CRC is `damaged`. The read stops at that row, and the
   reader does not use the fit lines (SFF-747).
4. A repair changes no pair whose sidecar ends with an `# end` line (choice, SFF-794). A cut of a
   finished file at one wrong row would delete the good rows after it.
5. Version 2.0.0 has no repair that adds placeholder blocks to a short file. This entry replaces item 4
   of [ADR-5B03](5B03-choices-for-the-format-changes-f1-to-f10.md), item 6 of
   [ADR-76NN](76NN-details-for-the-format-changes-f1-to-f10.md) and the sentence on a later repair in
   item 2 of [ADR-6AT7](6AT7-format-changes-f1-to-f10-missing-frames-and-short-files.md). The rule was a
   part of SFF-793, SFF-794, SFF-795 and SFF-797. These IDs stay, so no ID is withdrawn.
6. A writer appends to a live file only until the normal end of the file (SFF-787).
7. A writer tries a rename again for 10 s when another program holds the file open. Then it deletes the
   `.tmp` file and reports an error (SFF-786). skellycam does this today.
8. The audio file differs in three points from the text of the Opus mapping: no edit list, no `roll`
   group, and the pre-skip of the encoder (SFF-760).
9. A source frame number that is lower than the one before shows a restart of the counter, and starts a
   new fit segment (SFF-776). An equal number is a repeat. A larger number is the next frame or a gap.
10. The reader computes no audio fit when the last `first_sample` is not greater than the first one
    (SFF-784). The samples that an audio file holds are never less than 0 (SFF-785).
11. An audio repair removes each byte after the last complete fragment, also zeros (SFF-796).
12. `COM¹`, `COM²`, `COM³`, `LPT¹`, `LPT²` and `LPT³` are reserved names too (SFF-715).
13. The reason codes have one order for a file with two or more faults (SFF-887). The order follows the
    checks that skellycam makes on a header, and puts `bad_metadata` before `bad_time` (choice).
14. The CRC of the example row in section 7 is `c4935ff2`.
15. The change needs no new pre-release number. It is an internal draft change (SFF-710).

## Reason

- Points 1 to 3: a crash in the first second of a take, or one wrong bit, gave a case with no result in
  the spec. Two readers could give different results.
- Point 5: no program has this repair, and no test checks it.
- Point 9: without a new segment, the fitted time goes back when the counter starts again. The player
  time must not decrease (SFF-782).
- Point 13: the reader result is compared byte for byte, so two readers must give the same reason.

## Consequences

- No committed golden file changes. The new tests use copies that they change.
- skellycam must read `bad_metadata` of each row before it reports `bad_time`.
- A general player can play the 312 pre-skip samples (6.5 ms) of an audio file.

## Evidence

- The CRC-32 of `0,1000,1203311,1180002,0,4127,61234` is `c4935ff2` (`zlib.crc32` of Python 3.13).
- The committed result of G18 `no_block` agrees with points 1 and 2.
- The new tests passed against a small stand-in for a program, and failed when a point was removed from
  it. The stand-in is not kept. No program ran them.

## Alternatives rejected

- **Use the fit lines of a damaged sidecar.** They hold positions after the last row that the reader
  uses, so the reader would need a second rule for a part of a segment.
- **Report the first fault in file order.** A reader must then check each row before it can report a
  header fault, or the header fault always wins. One list is shorter.

## Open work

SFT-783 to SFT-785 and the new parts of SFT-726, SFT-729 and SFT-730 wait for the gate 2 look of the
user: [open-work.md](../open-work.md).
