# 3YWS — The measured rate is in the head of a camera file

**Status:** absorbed into [`SPEC.md#6-camera-files`](../../SPEC.md#6-camera-files), [`SPEC.md#section-6-continued-h264-camera-files`](../../SPEC.md#section-6-continued-h264-camera-files), [`SPEC.md#12-writing-crashed-files-and-repair`](../../SPEC.md#12-writing-crashed-files-and-repair), [`conformance.md#the-measured-rate-of-a-camera-file-section-6-continued`](../../conformance.md#the-measured-rate-of-a-camera-file-section-6-continued), 2026-12-28 (local commit; was accepted, 2026-12-28 (user: write the real rate of each camera into its file, keep the sidecar, gate 1 for the text, and gate 2 for the tests and the golden folders; the details are the choice of the agent)).

## Decision

This entry changes item 2 of [ADR-6RSB](6RSB-camera-files-mjpeg-mkv-and-csv-timing.md) and item 2 of
[ADR-94YQ](94YQ-golden-g1-review-decisions.md). Their other items stay.

1. At the normal end of a camera file, its writer replaces the nominal rate in the head with the rate that it
   measured for that camera. Each camera has its own rate. The two values are the TimestampScale and the
   `DefaultDuration`. SFF-918 gives the formula.
2. The frames stay at equal distances. No measured time of a frame goes into the container. No block moves and
   no block changes.
3. The sidecar stays. A reader of this format takes each time from the sidecar and none from the camera file. It
   accepts a file with the nominal values, so each file of today stays valid.
4. A repair writes the two values too, because a repaired file must be as good as one with a normal end
   ([ADR-GAZ1](GAZ1-a-repaired-camera-file-gets-its-index.md)). A file that a program completed (SFF-894) keeps the nominal values.
5. The version of the format does not change here, as in [ADR-GAZ1](GAZ1-a-repaired-camera-file-gets-its-index.md) item 4.
   The user decides later which version holds this change.

## Reason

- A camera that is set to 30 frames per second can give 29.4. With the nominal rate in the head, another media
  player then shows the file too fast, and its length is wrong.
- The measured rate is known only at the end. The TimestampScale changes the time of each block with one number in
  the head, so no block must be written again.
- The rate goes from the first time to the last time. So the length of the file is the real length, and the last
  frame has its real time.
- The head cannot replace the sidecar. The sidecar has the real time of each frame, the time between the
  cameras, the `missing` rows and the checksums, and it gives the place of each frame when a file has no index.

## Consequences

- The tests of SFT-711, SFT-733, SFT-742 and SFT-782 and the golden folders have the nominal values. They change after gate 1.
- The recorder of skellycam and the writer of skellymedia change after gate 2, each with its pin.
- The rate of a take of 1 or 2 seconds is not exact (see the table).

## Evidence

One run on 2026-12-28 of [`trial.py`](../scripts/header-rate/trial.py) with FFmpeg 9.0.2, OpenCV 5.1.0 and Blender 5.3:
`python trial.py <results> <camera file>[@<rate>] ...`. The script writes the two values into a copy of the file. For
each copy it checks that the packets are the same, that 13 or 14 jumps of OpenCV give the same frame as in the file, and that a
seek of FFmpeg gives no warning. Each copy passed, and OpenCV and Blender counted each frame.

| Input | Rate in the copy | Length in the copy |
|---|---|---|
| 1,800 made frames, nominal 30, JPEG and H.264 | 29.38, given | 61.266 s, in place of 60 s |
| 1,800 made frames, nominal 30, JPEG | 25.76, given | 69.876 s |
| 1,200 made frames, nominal 60, JPEG | 59.4, given; the `DefaultDuration` needs one more byte | 20.202 s |
| 9 files of 3 real webcams, 3 takes of 28 to 159 s, nominal 30 | 29.994 to 30.036 | within 1 ms of the measured length |
| The 2 camera files of G01 and the 3 of G19 | 29.664 to 29.998 | within 1 ms of the measured length |

The reader of skellymedia gave the same result for G19 and for the copy of G19 with the new files.
The made files and the real takes are not kept in this repository.

The largest error of the rate of a short part of the 9 real files, at up to 13 places of each file:

| Length of the part | First and last time (this decision) | Least-squares line |
|---|---|---|
| 1 s | 4.1% | 4.1% |
| 5 s | 0.8% | 1.0% |
| 10 s | 0.5% | 0.4% |
| 30 s | 0.2% | 0.1% |

## Alternatives rejected

- **The measured time of each frame in its block.** OpenCV and Blender count the frames from the times, and then
  count wrong ([ADR-6RSB](6RSB-camera-files-mjpeg-mkv-and-csv-timing.md) item 2).
- **A measurement before the recording.** It needs 10 to 30 seconds for a good rate, and the user must wait.
- **One rate for all cameras of a take.** The lockstep keeps the rates close, but a file then has the rate of
  another camera.
- **Only the `DefaultDuration`.** The length then does not agree with the rate, and a program that computes the number of frames from
  the two gets a wrong number.
- **A least-squares line through all times.** It is not better in general (see the table), and the last frame then does not have its real time.
- **No sidecar.** See Reason.

## Open work

See [open-work.md](../open-work.md).
