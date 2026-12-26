"""Golden folder G19 (recording-files/SPEC.md Appendix A): H.264 camera files.

`take` is a finished take of three cameras with 40 frames each and no audio (decision J3Y3). Each frame
shows its position as a mark (`marked_luma`):

- camera 0: all-intra H.264, as a camera sends it, with no signalled colour range. Rows 0, 5, 6 and 39
  are `missing` and hold the placeholder that needs no encoder;
- camera 1: H.264 with a key frame every 15 frames, from an encoder. Row 20 is `missing`, and its
  placeholder is a black picture that the encoder made. It is not a key frame;
- camera 2: JPEG.
"""

from __future__ import annotations

import io
import re
from fractions import Fraction
from pathlib import Path

from goldgen import capture_cases, h264

TAKE = {
    "rec": "g19_synthetic_take",
    "take_uuid": "00000000000040008000000000000019",
    "take_start_host_ns": 1_000_000_000_000,
    "take_start_utc_ns": 946_684_800_000_000_000,  # 2000-01-01T00:00:00Z
    "utc_offset_min": 0,
    "clock": "windows_qpc",
    "clock_hz": 10_000_000,
}
FRAMES, WIDTH, HEIGHT, RATE = 40, 64, 48, Fraction(30)
KEY = 256  # SFF-912
MISSING = [{0, 5, 6, FRAMES - 1}, {20}, set()]
LATTICES = [(33_483_200, 33_333_400_000), (33_133_500, 33_333_333_333), (33_250_000, 33_333_300_000)]
BLACK = bytes(WIDTH * HEIGHT)
FULL, JPEG_MATRIX, UNKNOWN_MATRIX = 2, 5, 2


def marked_luma(position: int) -> bytes:
    """8 vertical bars of 8 pixels. Bar k is bright (200) when bit k of the position is 1, else grey (60)."""
    return b"".join(bytes([200 if position >> bar & 1 else 60]) * 8 for bar in range(8)) * HEIGHT


def marked_jpeg(position: int) -> bytes:
    from PIL import Image

    buffer = io.BytesIO()
    Image.frombytes("L", (WIDTH, HEIGHT), marked_luma(position)).convert("RGB").save(buffer, "JPEG", quality=90)
    return buffer.getvalue()


def camera_stream() -> dict:
    """Camera 0: the frames of an all-intra camera, and one placeholder for each `missing` row."""
    options = {"profile": "high", "crf": "18", "x264-params": "keyint=1:bframes=0:repeat-headers=1"}
    sent = h264.encode([marked_luma(p) for p in range(FRAMES)], WIDTH, HEIGHT, options)
    sent = [[unit for unit in frame if h264.kind(unit) != h264.SEI] for frame in sent]  # a camera has no text of x264
    black = h264.placeholder(sent[0][0], 0)
    frames = [black if p in MISSING[0] else frame for p, frame in enumerate(sent)]
    private = h264.codec_private([sent[1], black])
    return {"frames": frames, "video": h264.mux(frames, private, RATE, colour_range=FULL, matrix=UNKNOWN_MATRIX)}


def encoded_stream() -> dict:
    """Camera 1: the frames of an encoder, with a black picture for the `missing` row."""
    settings = {"crf": "23", "preset": "medium", "keyint": "15", "bframes": "0", "scenecut": "0"}
    options = {k: settings[k] for k in ("crf", "preset")}
    options["x264-params"] = ":".join(f"{k}={settings[k]}" for k in ("keyint", "bframes", "scenecut"))
    pictures = [BLACK if p in MISSING[1] else marked_luma(p) for p in range(FRAMES)]
    frames = h264.encode(pictures, WIDTH, HEIGHT, options, full_range=True, matrix=JPEG_MATRIX)
    text = next(unit for unit in frames[0] if h264.kind(unit) == h264.SEI)
    build = re.search(rb"x264 - core (\d+)", text).group(1).decode()
    return {
        "frames": frames,
        "video": h264.mux(frames, h264.codec_private(frames), RATE, colour_range=FULL, matrix=JPEG_MATRIX),
        "encoder": " ".join([f"libx264 {build}", *(f"{k}={v}" for k, v in settings.items())]),
    }


def cameras() -> list[dict]:
    made = []
    for index, stream in enumerate((camera_stream(), encoded_stream(), None)):
        camera = capture_cases.camera(
            index, [(1000, 500, 2000)[index] + p for p in range(FRAMES)], [(0, FRAMES - 1, *LATTICES[index])], sample_ns=index == 0
        )
        flags = {p: capture_cases.MISSING * (p in MISSING[index]) for p in range(FRAMES)}
        if stream is None:
            camera["jpegs"] = [marked_jpeg(p) for p in range(FRAMES)]
        else:
            flags = {p: flags[p] | KEY * h264.is_key(frame) for p, frame in enumerate(stream["frames"])}
            camera["blocks"] = [h264.payload(frame) for frame in stream["frames"]]
            camera["video"] = stream["video"]
            camera["header"] = {"video_codec": "h264"} | {k: stream[k] for k in ("encoder",) if k in stream}
        camera["flags"] = flags
        made.append(camera)
    made[0]["requested"]["capture_format"] = "H264"
    return made


def build(out: Path) -> None:
    files, facts = capture_cases.finished_take(TAKE, cameras(), None)
    capture_cases.write_files(out / "take", files)
    capture_cases.write_results(out, "take", facts)
