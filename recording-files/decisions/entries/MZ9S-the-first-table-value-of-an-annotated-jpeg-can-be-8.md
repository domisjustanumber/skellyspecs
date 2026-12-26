# MZ9S — The first value of each quantization table of an annotated JPEG can be 8

**Status:** absorbed into [`SPEC.md#182-annotated-videos`](../../SPEC.md#182-annotated-videos),
[`conformance.md#blender-outputs-annotated-videos-exports-and-logs-section-18`](../../conformance.md#blender-outputs-annotated-videos-exports-and-logs-section-18), 2026-12-26 (local commit; was accepted, 2026-12-26 (user)).

## Decision

This entry changes item 3 of [ADR-4WBW](4WBW-annotated-videos-in-mjpeg-mkv.md). Its other items stay.

1. The first value of each quantization table of a JPEG that the writer of an annotated video encodes
   is 3 or 8. The other 63 values stay those of the IJG rule for quality 90.
2. The version of the format does not change here. The user decides later which version holds this
   change and the H.264 camera files ([ADR-J3Y3](J3Y3-h264-camera-files-one-rule-for-two-forms.md) item 4).

## Reason

- The user wants FFmpeg to do all encoding. The encoder `mjpeg` of FFmpeg takes the other 63 values from
  its caller, and always writes 8 as the first one. With the old rule, OpenCV had to stay for these files only.
- Each JPEG holds its own tables, so no reader needs a change.

## Evidence

One made picture of 1920x1080 with noise, one run, FFmpeg 9.0.2, OpenCV 5.1.0. The script is
`decisions/scripts/jpeg-tables/compare.py` of skellymedia (skellymedia ADR-C4FY, local on 2026-12-26).

| Encoder | First value | Size | PSNR |
|---|---|---|---|
| OpenCV, quality 90 | 3 | 441 kB | 33.32 dB |
| FFmpeg `mjpeg` with the tables of quality 90 | 8 | 362 kB | 33.30 dB |

## Alternatives rejected

- **OpenCV for the annotated videos only.** It is a second encoder for one kind of file.
- **Any table.** Files of two writers could then differ much in quality.

## Open work

None.
