"""The evidence of ADR-J3Y3: H.264 camera files with a black frame, or no block, for each lost frame.

Run: uv run --no-project --with av==19.0.2 --with opencv-contrib-python==5.1.0.95 python j3y3_black_frames.py <empty folder>
It needs the program `ffmpeg` on PATH. Each video is synthetic: frame k has one grey value that gives k.
"""
import itertools
import subprocess
import sys
from pathlib import Path

import av
import cv2
import numpy as np

WIDTH, HEIGHT, COUNT, LOST = 1280, 800, 60, {0, 20, 21, 40, 59}
RAW = ["-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{WIDTH}x{HEIGHT}", "-r", "30", "-i", "-"]
FULL = ["-vf", "scale=in_range=full:out_range=full", "-pix_fmt", "yuv420p"]
CAMERAS = {
    "x264": ["-c:v", "libx264", "-profile:v", "high", "-x264-params", "keyint=1:bframes=0:repeat-headers=1"],
    "nvenc": ["-c:v", "h264_nvenc", "-g", "0", "-bf", "0", "-profile:v", "high", "-bsf:v", "dump_extra"],
}


def ffmpeg(*arguments, data=None):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, arguments)], input=data, capture_output=True)


def ue(value):
    bits = f"{value + 1:b}"
    return "0" * (len(bits) - 1) + bits


def nal(header, bits):
    """The NAL unit of a bit string: the stop bit, the padding and the emulation prevention bytes."""
    bits += "1"
    bits += "0" * (-len(bits) % 8)
    out = bytearray([header])
    zeros = 0
    for byte in int(bits, 2).to_bytes(len(bits) // 8, "big"):
        if zeros >= 2 and byte <= 3:
            out.append(3)
            zeros = 0
        out.append(byte)
        zeros = zeros + 1 if byte == 0 else 0
    return bytes(out)


class Bits:
    def __init__(self, unit):
        payload = unit[1:].replace(b"\0\0\3", b"\0\0")
        self.text, self.at = "".join(f"{byte:08b}" for byte in payload), 0

    def u(self, count):
        self.at += count
        return int(self.text[self.at - count:self.at], 2)

    def ue(self):
        zeros = self.text.index("1", self.at) - self.at
        self.at += zeros
        return self.u(zeros + 1) - 1


def placeholder(sps, black, new_id=1):
    """[SPS, PPS, IDR slice] of a black picture, with no encoder. The SPS is that of the camera with another ID."""
    bits = Bits(sps)
    profile = bits.u(8)
    bits.u(16)
    id_start = bits.at
    bits.ue()
    id_end = bits.at
    if profile in (100, 110, 122, 244):
        assert bits.ue() == 1  # 4:2:0
        assert (bits.ue(), bits.ue(), bits.u(1), bits.u(1)) == (0, 0, 0, 0)  # 8-bit, no scaling matrix
    frame_num_bits = bits.ue() + 4
    order_type = bits.ue()
    assert order_type in (0, 2)
    order_bits = bits.ue() + 4 if order_type == 0 else 0
    bits.ue()
    bits.u(1)
    macroblocks = (bits.ue() + 1) * (bits.ue() + 1)
    assert bits.u(1) == 1  # progressive
    body = bits.text[:bits.text.rindex("1")]
    own_sps = nal(sps[0], body[:id_start] + ue(new_id) + body[id_end:])
    # CAVLC, first QP 28, the slice controls the deblocking filter
    own_pps = nal(0x68, ue(new_id) + ue(new_id) + "00" + ue(0) * 3 + "000" + ue(3) + ue(0) * 2 + "100")
    header = ue(0) + ue(7) + ue(new_id) + "0" * frame_num_bits + ue(0) + "0" * order_bits + "00" + ue(0) + ue(1)
    # Each macroblock: Intra 16x16 with DC prediction. At QP 28 one DC level is one step of each sample, so the level
    # of the first macroblock moves the first prediction (128) to black. Each other macroblock has no coefficient.
    level = f"{2 * (128 - black) - 3 - 30:012b}"
    first = ue(3) + "11" + "000101" + "0" * 15 + "1" + level + "1"
    return [own_sps, own_pps, nal(0x65, header + first + (ue(3) + "111") * (macroblocks - 1))]


def units(stream):
    starts, at = [], 0
    while (at := stream.find(b"\0\0\1", at)) >= 0:
        starts.append(at)
        at += 3
    return [stream[a + 3:b].rstrip(b"\0") for a, b in itertools.pairwise([*starts, len(stream)])]


def frames(stream):
    out, current = [], []
    for unit in units(stream):
        kind = unit[0] & 31
        if kind in (6, 9):
            continue
        if kind == 7 and any(item[0] & 31 == 5 for item in current):
            out.append(current)
            current = []
        current.append(unit)
    return [*out, current]


def right(levels):
    """True when there is one picture for each row, black in each lost row, and frame k in each other row k."""
    return len(levels) == COUNT and all(
        level <= 2 if k in LOST else abs(level - (20 + 3 * k)) <= 3 for k, level in enumerate(levels))


def check(path):
    for name, option in {"software": [], "D3D11VA": ["-hwaccel", "d3d11va"], "CUDA": ["-hwaccel", "cuda"]}.items():
        run = subprocess.run(["ffmpeg", "-v", "error", *option, "-i", str(path), "-vf", "scale=in_range=full:out_range=full",
                              "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=False)
        pictures = np.frombuffer(run.stdout, np.uint8).reshape(-1, HEIGHT, WIDTH)
        print(f"  FFmpeg {name}: right {right([p.mean() for p in pictures])}, errors {len(run.stderr)}")
    for threads in ("SLICE", "AUTO"):
        with av.open(str(path)) as container:
            container.streams.video[0].thread_type = threads
            planes = [frame.to_ndarray() for frame in container.decode(video=0)]
        black = planes[20]
        print(f"  PyAV {threads}: right {right([p[:HEIGHT].mean() for p in planes])}, "
              f"black luma {black[:HEIGHT].min()} to {black[:HEIGHT].max()}, chroma {black[HEIGHT:].min()} to {black[HEIGHT:].max()}")
    capture = cv2.VideoCapture(str(path), cv2.CAP_FFMPEG)
    levels = []
    while (read := capture.read())[0]:
        levels.append(read[1].mean())
    print(f"  OpenCV: count {int(capture.get(cv2.CAP_PROP_FRAME_COUNT))}, read {len(levels)}, right {right(levels)}")


def main(folder):
    grey = b"".join(np.full((HEIGHT, WIDTH), 20 + 3 * k, np.uint8).tobytes() for k in range(COUNT))
    for name, options in CAMERAS.items():
        run = ffmpeg(*RAW, *FULL, *options, "-f", "h264", folder / "camera.h264", data=grey)
        if run.returncode:
            print(name, "is not available")
            continue
        camera = frames((folder / "camera.h264").read_bytes())
        sps, pps = (next(u for u in camera[1] if u[0] & 31 == kind) for kind in (7, 8))
        black = placeholder(sps, 0)
        print(f"{name}: the placeholder has {sum(map(len, black))} bytes")
        rows = [black if k in LOST else camera[k] for k in range(COUNT)]
        rows[0] = [sps, black[0], pps, black[1], black[2]]  # FFmpeg takes CodecPrivate from the first frame
        (folder / "take.h264").write_bytes(b"".join(b"\0\0\0\1" + unit for row in rows for unit in row))
        ffmpeg("-framerate", "30", "-i", folder / "take.h264", "-c", "copy", folder / f"{name}.mkv")
        with av.open(str(folder / f"{name}.mkv")) as container:
            print("  sequence parameter sets in CodecPrivate:", container.streams.video[0].codec_context.extradata[5] & 31)
        check(folder / f"{name}.mkv")
        if name == "x264":
            ffmpeg("-framerate", "30", "-i", folder / "camera.h264", "-c", "copy", "-bsf:v",
                   "noise=drop=eq(n\\,20)+eq(n\\,21)+eq(n\\,40)", folder / "no_block.mkv")
            print("no block for 3 lost frames:")
            check(folder / "no_block.mkv")
    noise = b"".join(bytes(WIDTH * HEIGHT) if k in LOST else
                     np.random.default_rng(k).integers(60, 200, (HEIGHT, WIDTH), np.uint8).tobytes() for k in range(COUNT))
    ffmpeg(*RAW, *FULL, "-c:v", "libx264", "-crf", "23", "-x264-params", "keyint=15:bframes=0:scenecut=0",
           folder / "gop15.mkv", data=noise)
    with av.open(str(folder / "gop15.mkv")) as container:
        coded = [(frame.key_frame, int(frame.to_ndarray()[:HEIGHT].max())) for frame in container.decode(video=0)]
    print("15-frame form, (key frame, highest luma) of each black row:", [coded[k] for k in sorted(LOST)])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
