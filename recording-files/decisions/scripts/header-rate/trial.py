"""The trial of the measured rate in the head of a camera file: write it into a copy, then compare the copy with the file.

    python trial.py <folder for the results> <camera file> ...            the rate of the sidecar next to the file
    python trial.py <folder for the results> <camera file>@<rate> ...     a rate that you give

It needs `ffmpeg` and `ffprobe` on the PATH, and OpenCV. With BLENDER set to the program file of Blender, it also
loads each result in Blender. It is a trial, not a writer: it trusts its input.
"""

import csv
import json
import os
import subprocess
import sys
import zlib
from fractions import Fraction
from pathlib import Path

import cv2

SEGMENT, INFO, TRACKS, ENTRY, CLUSTER = (
    0x18538067,
    0x1549A966,
    0x1654AE6B,
    0xAE,
    0x1F43B675,
)
VOID, CRC, SCALE, PERIOD, DURATION = 0xEC, 0xBF, 0x2AD7B1, 0x23E383, 0x4489
BLENDER = """
import bpy, json, sys
path = sys.argv[-1]
clip, image = bpy.data.movieclips.load(path), bpy.data.images.load(path)
print("RESULT", json.dumps([clip.frame_duration, clip.fps, image.frame_duration]))
"""


def walk(data, at, end):
    """(identifier, start, start of the content, end) of each element, up to the first Cluster."""
    while at < end:
        a = 9 - data[at].bit_length()
        b = 9 - data[at + a].bit_length()
        kind, size = (
            int.from_bytes(data[at : at + a], "big"),
            int.from_bytes(data[at + a : at + a + b], "big") & ((1 << 7 * b) - 1),
        )
        if kind == CLUSTER:
            return
        yield kind, at, at + a + b, at + a + b + size
        at += a + b + size


def element(kind, content, length=0):
    length = length or next(n for n in range(1, 9) if len(content) < (1 << 7 * n) - 1)
    return (
        kind.to_bytes((kind.bit_length() + 7) // 8, "big")
        + (len(content) | 1 << 7 * length).to_bytes(length, "big")
        + content
    )


def number(kind, value):
    return element(kind, value.to_bytes((value.bit_length() + 7) // 8, "big"))


def master(data, part, change):
    """The element again with `change` applied to its children, in the same number of bytes. A Void takes the difference."""
    _, start, content, end = part
    children = [
        (k, change(k, bytes(data[s:e]), (k, s, c, e)))
        for k, s, c, e in walk(data, content, end)
        if k != CRC
    ]
    checksum = data[content] == CRC
    room = end - content - (6 if checksum else 0)
    left = room - sum(len(b) for k, b in children if k != VOID)
    assert left == 0 or left >= 2, "no room"
    body = b"".join(b for k, b in children if k != VOID)
    body += (
        b""
        if not left
        else element(VOID, bytes(left - 2))
        if left < 128
        else element(VOID, bytes(left - 9), 8)
    )
    if checksum:
        body = element(CRC, zlib.crc32(body).to_bytes(4, "little")) + body
    return bytes(data[start:content]) + body


def head_with(data, rate, nominal):
    """The bytes of the head with the two values of the measured rate."""

    def period(kind, old, _):
        return number(PERIOD, int(10**9 / rate)) if kind == PERIOD else old

    segment = next(p for p in walk(data, 0, len(data)) if p[0] == SEGMENT)
    out = bytearray(data)
    for part in walk(data, segment[2], len(data)):
        if part[0] == INFO:
            out[part[1] : part[3]] = master(
                data,
                part,
                lambda k, b, _: (
                    number(SCALE, round(10**6 * nominal / rate)) if k == SCALE else b
                ),
            )
        if part[0] == TRACKS:
            out[part[1] : part[3]] = master(
                data, part, lambda k, b, p: master(data, p, period) if k == ENTRY else b
            )
    assert len(out) == len(data)
    return bytes(out)


def times(sidecar):
    rows = csv.DictReader(
        line for line in sidecar.read_text().splitlines() if not line.startswith("#")
    )
    return [
        (int(row["frame"]), int(row["arrival_ns"])) for row in rows if row["arrival_ns"]
    ]


def measured(points):
    (first, start), (last, end) = points[0], points[-1]
    return Fraction((last - first) * 10**9, end - start)


def line(points):
    """The rate of the least-squares line through all times."""
    n, x, y = len(points), sum(k for k, _ in points), sum(t for _, t in points)
    return Fraction(
        10**9 * (n * sum(k * k for k, _ in points) - x * x),
        n * sum(k * t for k, t in points) - x * y,
    )


def short_takes(points):
    """The largest error, in %, of the rate of a part of 1, 2, 5, 10 and 30 s, at 12 places of the file: from the first and last time, and the line."""
    whole, errors = measured(points), {}
    for seconds in (1, 2, 5, 10, 30):
        size = round(seconds * whole)
        parts = [
            points[a : a + size]
            for a in range(0, len(points) - size, max(1, (len(points) - size) // 12))
        ]
        if parts:
            errors[seconds] = [
                round(max(abs(float(way(p) / whole) - 1) * 100 for p in parts), 3)
                for way in (measured, line)
            ]
    return errors


def run(*command):
    done = subprocess.run(
        [str(c) for c in command], capture_output=True, text=True, check=True
    )
    return done.stdout, done.stderr.strip()


def facts(path):
    text, _ = run(
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=avg_frame_rate,nb_read_packets:format=duration",
        "-count_packets",
        "-of",
        "json",
        path,
    )
    found = json.loads(text)
    return (
        int(found["streams"][0]["nb_read_packets"]),
        float(Fraction(found["streams"][0]["avg_frame_rate"])),
        float(found["format"]["duration"]),
    )


def main():
    results, blender = Path(sys.argv[1]), os.environ.get("BLENDER")
    for index, argument in enumerate(sys.argv[2:]):
        name, _, given = argument.partition("@")
        name = Path(name)
        nominal = Fraction(
            cv2.VideoCapture(str(name)).get(cv2.CAP_PROP_FPS)
        ).limit_denominator(1001)
        rate = Fraction(given) if given else measured(times(name.with_suffix(".csv")))
        path = results / f"{index}.mkv"
        with open(name, "rb") as source, open(path, "wb") as target:
            head = source.read(4000)
            target.write(head_with(head, rate, nominal))
            while part := source.read(1 << 24):
                target.write(part)
        packets = [
            run("ffmpeg", "-v", "warning", "-i", p, "-c", "copy", "-f", "md5", "-")
            for p in (name, path)
        ]
        assert packets[0][0] == packets[1][0] and not packets[1][1], packets
        count, shown, duration = facts(path)
        old, new = cv2.VideoCapture(str(name)), cv2.VideoCapture(str(path))
        jumps = [*range(1, count, max(1, count // 12)), count - 1]
        for place in jumps:
            pictures = []
            for video in (old, new):
                video.set(cv2.CAP_PROP_POS_FRAMES, place)
                pictures.append(video.read()[1])
            assert (pictures[0] == pictures[1]).all(), f"another frame at {place}"
        _, warning = run(
            "ffmpeg",
            "-v",
            "warning",
            "-ss",
            duration / 2,
            "-i",
            path,
            "-frames:v",
            "5",
            "-fps_mode",
            "passthrough",
            "-f",
            "framemd5",
            "-",
        )
        assert not warning, warning
        seen = [int(new.get(cv2.CAP_PROP_FRAME_COUNT))]
        if blender:
            text, _ = run(
                blender, "-b", "--factory-startup", "--python-expr", BLENDER, "--", path
            )
            seen += json.loads(
                next(line for line in text.splitlines() if line.startswith("RESULT"))[
                    7:
                ]
            )
        print(f"{argument[-28:]}: {count} frames, nominal {float(nominal):.3f}, measured {float(rate):.4f}, FFmpeg shows {shown:.4f}, "
              f"length {duration:.3f} s (measured {float(count / rate):.3f} s), {len(jumps)} equal jumps, OpenCV and Blender {seen}")  # fmt: skip
        if not given:
            print(
                "   largest error of a short take, %, {seconds: [first and last time, line]}:",
                short_takes(times(name.with_suffix(".csv"))),
            )


if __name__ == "__main__":
    main()
