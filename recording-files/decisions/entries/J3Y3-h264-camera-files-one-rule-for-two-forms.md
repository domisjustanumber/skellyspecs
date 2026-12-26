# J3Y3 — H.264 camera files: one rule for the all-intra form and the 15-frame form

**Status:** absorbed into [`SPEC.md#section-6-continued-h264-camera-files`](../../SPEC.md#section-6-continued-h264-camera-files), [`conformance.md#h264-camera-files-section-6-continued`](../../conformance.md#h264-camera-files-section-6-continued), 2026-12-25 (commit on dom/sidecars-pipelines-jpegs; was accepted, 2026-12-25 (user: items 1 to 4 and 7, and gate 1 for the text of all items; user: gate 2, the text and items 13 to 15; agent: items 5, 6 and 8 to 12)).

## Decision

The user decided:

1. The format has three forms of camera file, each in Matroska: JPEG from a camera, all-intra H.264 as a
   camera sends it, and H.264 with a key frame at least every 15 frames.
2. An H.264 camera file has no B-frame. One rule covers the two H.264 forms
   (skellycam ADR-9DM8, items 3, 4 and 6).
3. A capture writer stores an all-intra stream as it is. A frame that does not decode alone gives a
   `missing` row, and the camera continues.
4. The work starts now. The user decides later which version of the format holds it.

The agent chose these details:

5. **Storage.** The Matroska form of H.264 with length-prefixed NAL units (SFF-909, SFF-910).
6. **Colour range.** The element `Range` of the track holds it, so the writer changes no byte of a stream
   that does not signal it.
7. **The block of a `missing` row is a black frame**, as in a JPEG camera file (SFF-913). The user decided
   this on 2026-12-25. The details are of the agent: the placeholder of a capture is a key frame, made one
   time before the first row. Its sequence parameter set is that of the camera with another ID.
   `CodecPrivate` also holds its parameter sets.
8. **The flag `key` is bit 8.** Bits 5 and 6 are in use, and G10 uses bit 7 as an unknown bit.
9. **Two header keys**, `video_codec` and `encoder`. A JPEG sidecar does not change.
10. **Capture is all-intra only** (SFF-911). The 15-frame form comes from a writer that encodes stored
    frames. A camera that sent no parameter sets before the take is `missing` for the whole take.
11. **An annotated video stays MJPEG** (SFF-916).
12. **The draft form** of SPEC.md section 2 until gate 2, with a list of the changes to other text at gate 2.

The agent chose these details for gate 2:

13. **An absent `MatrixCoefficients` has the value 2**, its Matroska default. FFmpeg writes no element for 2.
14. **The interface of the tests** ([INTERFACE_NOTES_capture.md](../../tests/conformance/INTERFACE_NOTES_capture.md)). A camera of
    `TakeWriter` gives the frames from before the take, the colour range that the writer knows, and whether
    the camera sends only key frames. `write_frame` gets `lost_data`, `repair_take` gets `fill_tail`, and
    `camera_details` gets `video_codec`.
15. **The golden folder G19** and its choices ([CAPTURE_VECTORS_CHOICES.md](../../golden/CAPTURE_VECTORS_CHOICES.md#12-g19)).

## Reason

- Item 7: with no block, a program that counts frames gets each later frame at a wrong position. OpenCV
  gave 60 as the count of a file with 57 blocks and read 57. The reader of freemocap then stops with an
  error. With a black frame, each program that was tested stays in step. The writer needs no encoder:
  the script builds the placeholder from the sequence parameter set of the camera.
- Item 10, the camera with no parameter sets: `CodecPrivate` is before the first block, and a live file
  only grows. To hold the rows back until a late frame comes would leave the sidecar empty in a crash,
  and then the whole take has 0 usable multi-camera frames (SFF-754).
- Item 8: a reader finds the key frame of each row from the sidecar alone, also in an unfinished file
  with no Cues.
- Item 9: a reader must know a lossy copy from the frames of the camera.
- Item 10: in a stream with P-frames, one lost frame makes each frame unusable until the next key frame.
  No rule for that case exists.

## Consequences

- The file has one block for each row, as a JPEG camera file has. A program that ignores the flag
  `missing` shows black and keeps the right position.
- The parameter sets change at a placeholder and after it. A decoder must accept that at a key frame.
- A capture writer needs the parameter sets of a camera before the take. A camera that joins later gives
  no picture in that take.
- A reader that knows only JPEG camera files ignores `video_codec` (SFF-709) and reads the file wrongly.
  After 2.0.0 is released, this change thus needs a new major version. Before the release, it does not.
- The reader result does not change, so no committed golden result changes.

## Evidence

Script: [j3y3_black_frames.py](../scripts/j3y3_black_frames.py). It uses 60 synthetic frames, 1280x800,
full range, FFmpeg 9.0.2, PyAV 19.0.2 and OpenCV 5.1.0.95. One run on Windows, 2026-12-25:

- **The storage of SFF-913.** The script builds the placeholder with no encoder, for a stream of x264 and
  one of NVENC. `CodecPrivate` holds the two sequence parameter sets. The placeholders are at the first,
  the last and 3 other positions, 2 of them next to each other. FFmpeg (software, D3D11VA, CUDA), PyAV and
  OpenCV read 60 pictures at the right positions. The black luma is 0 and the chroma 128. A placeholder
  has 4036 or 4048 bytes.
- **No block for 3 lost frames.** OpenCV gives the count 60 and reads 57.
- **The 15-frame form.** x264 at crf 23 codes a black picture as luma 0, as a key frame or not, between
  frames of noise.

Checks by hand on the same day, whose scripts are not kept. No item depends on them alone:

- Blender 5.3 and VLC show a black key frame of x264, with other parameter sets, at the right position.
  WebCodecs in Chromium decodes it too. With no block, Blender and VLC hold the frame before and stay in
  step.
- An all-intra stream with start codes and no colour range, stored with no encode: each NAL unit kept its
  bytes, the pictures were equal to those of the source, and PyAV gave `Range` 2 as full range.

Not tested: a stream of a real camera, Firefox, macOS and Linux, and the built placeholder in Blender, VLC
and WebCodecs.

## Alternatives rejected

- **No block for a `missing` row**, the first form of this draft. See the reason of item 7.
- **Rows that wait for the first frame of a late camera.** See the reason of item 10.
- **A copy of the frame before in the block of a `missing` row.** A program that ignores the flag then
  tracks a frame that the camera did not send.
- **A member for the codec in the reader result.** It changes each committed golden result. The detail
  function `camera_details` can give it.
- **A new requirement text in SFF-732 to SFF-759 now.** Their tests are approved and run in programs. A
  draft must not change them.

## Not covered

A capture writer for a stream with P-frames, a writer that replaces the JPEG camera files of a finished
take with H.264 files, and the `camera_key` of a camera on a network (SFF-752).
