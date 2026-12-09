# 4WBW — Annotated videos are MJPEG in MKV, each with its own video timing sidecar

**Status:** absorbed into
[`recording-files/SPEC.md#182-annotated-videos`](../../SPEC.md#182-annotated-videos),
[`recording-files/SPEC.md#23-the-reader-result`](../../SPEC.md#23-the-reader-result),
2026-12-09 (commit to main; was accepted, 2026-12-09).

## Decision

This entry changes the container rules of
[ADR-QS7B](QS7B-blender-outputs-and-exports.md) item 5 for annotated videos. The names, the run
folders, the drawing (SFF-851) and the reader rule (SFF-853) stay.

1. **Container.** An annotated video is a camera file in the form of section 6: one `V_MJPEG` track
   and one JPEG in each block, with the container timestamps of SFF-736. Its name ends in `.mkv`
   in place of `.mp4`. The writer encodes each JPEG, and each frame shows the drawing.
2. **One block for each camera block.** Block k of the annotated video is position k of the camera
   file, at the stored size and in the stored orientation. When the run did not process position k,
   block k holds the JPEG bytes of the camera block, unchanged. A `missing` row keeps its placeholder,
   or keeps no block when the camera file has none.
3. **One quality.** Each JPEG that the writer encodes is a baseline JPEG with Tables K.1 and K.2 of
   ITU-T T.81, scaled by the IJG rule for quality 90. This is the quality of the skellycam JPEG
   encoder.
4. **Own sidecar.** Each annotated video has its own video timing sidecar beside it,
   `<rec>.<camera_label>.annotated.csv` (with `.run-<N>` for run N). Its header, rows and footer are
   a copy of the camera sidecar. These fields change: `format_version`, `format_prerelease` and
   `writer`, which are those of the writer of the annotated video; `byte_offset` and `byte_size`,
   which give the block in the annotated video; and `crc32`.
5. **Each camera.** A run that writes annotated videos writes one video and one sidecar for each
   camera of the take.
6. **Partial files.** The writer writes `.<file name>.partial.mkv` and `.<file name>.partial.csv`,
   then renames the sidecar first and the video second.
7. **Manifest and readers.** `cameras` of the manifest names only the camera files and their
   sidecars. Each annotated video and each annotated sidecar is a `files` item with the role
   `annotated_video`, the owner `freemocap` and its SHA-256 (SFF-723). An annotated sidecar is not
   a timing sidecar of the take. A reader does not count it as a camera of the take. A reader does
   not use `cameras` to find the annotated videos of a run.
8. **No derivation comment.** The container comment `skellycam.video_derivation:` is not written.
   The name, the copied `camera_key` and the copied rows tie the annotated video to its camera file.

## Reason

- The user decided that annotated recordings use the new format, JPEG frames in MKV, so that the
  shared player of skellycam opens them in the same way as a take (user, 2026-12-09, through the
  freemocap session).
- The user chose the stored frame size and one fixed quality value in the spec for both writers
  (user, 2026-12-09, direct answer). The same size puts frame k of both files on the same pixels.
  One value keeps the files alike.
- The shared player reads each frame by the byte fields of its own sidecar row, and it checks the
  block at that offset. An annotated video has other JPEG sizes, so the camera sidecar cannot serve.
  The writer knows the offsets, so its own sidecar is cheap. A walk of the MKV to find the blocks
  costs open and seek time.
- A copy of the camera bytes for a position that the run did not process keeps the 1:1 position
  rule and adds no new kind of block.
- `cameras` stays the list of the device group, so old readers stay correct, and a reader never
  takes an annotated sidecar for a camera.

## Evidence

- skellycam `cv2_jpeg` and `QUALITY = 90` in `skellycam/core/camera/capture/encoder.py` at
  skellycam 33162c1eb5ad24916075983f4eea903d173610a9 (local, not pushed on 2026-12-09): live capture
  encodes raw frames with `cv2.imencode` at quality 90.
- The shared player, read by the skellycam session in `skellycam-ui/src/player/reader/` (`take.ts`,
  `sidecar.ts`, `manifest.ts`, `matroska.ts`) at skellycam c7b3cd9bd: it opens only the pairs in
  `synchronized_videos/`, pairs a sidecar with an MKV by file name, reads a frame by `byte_offset`
  and `byte_size`, and keeps only the pairs that `cameras[].timing` names.
- The freemocap annotation writer, read by the freemocap session at freemocap 5da37f5a (not run):
  `AnnotationVideoOutput` and `PyavVideoWriter` write H.264 in MP4. `write_camera_annotation` writes
  one frame for each source frame, at the decoded size. It has no frame range and no stride.

## Alternatives rejected

- **No sidecar, a reader takes the time from the camera sidecar.** The player reads by the byte
  fields of the row, so it would walk the MKV. That costs open and seek time.
- **The quantization tables of each source frame.** It gives the quality of each camera, but a
  writer needs a JPEG encoder that takes given tables. The user chose one fixed value.
- **The choice of the writer.** Files of two writers would differ.
- **A derivation comment in a Matroska tag.** The name and the copied sidecar give the same link.

## Open work

[open-work.md](../open-work.md)
