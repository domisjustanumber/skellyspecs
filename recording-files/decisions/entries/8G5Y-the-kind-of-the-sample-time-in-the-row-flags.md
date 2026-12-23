# 8G5Y — The kind of the sample time in the row flags

**Status:** absorbed into [`SPEC.md#section-8-continued-the-kind-of-the-sample-time`](../../SPEC.md#section-8-continued-the-kind-of-the-sample-time), 2026-12-23 (on `main`; was accepted, 2026-12-23
(user: gate 1 of SFF-907 and SFF-908, and gate 2 of SFT-780 and SFT-781)).

## Decision

1. Bit 5 (32) `camera_time` and bit 6 (64) `driver_time` of the `flags` of a video row give the kind
   of its `sample_ns`. A time with neither bit has an unknown kind (SFF-907).
2. A reader refuses no file because of these bits. It compares only times of the same known kind
   (SFF-908).
3. The change needs no new pre-release number. It is an internal draft change (SFF-710), and a reader
   ignores the bits that it does not know (SFF-709).

## Reason

- On Linux, skellycam can get the time of a frame from the clock of the camera or from the capture
  driver. The two times are not the time of the same event, so their difference is not the time
  between two frames. A file cannot say today which one it holds.
- SFF-755 says that `sample_ns` always comes from the capture driver. That is not true for a camera
  time.

## Consequences

- Each file from before this change has times of unknown kind.
- An annotated sidecar needs no new rule: its rows are a copy of the camera rows (SFF-896).

## Alternatives rejected

- **One value in the header or in the `# end` line.** The kind can change during a take, and a file
  that a crash stopped has no `# end` line.
- **A new column.** The two bits hold the same information in the column that each reader has.
- **A summary kind for each file, for example `mixed`.** No reader needs it, and a program can compute
  it from the rows. It would also change the reader result and each golden result.

## Open work

[open-work.md](../open-work.md)
